"""Regression tests for daily NSE collection reliability, quota accounting, and recovery."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from workers.experimental_nse.acquire import PERMISSION, initialize
from workers.nse_market import daily, engine, operational


def _plan_identity(k: str, idx: int) -> dict[str, Any]:
    return {
        "provider": "upstox",
        "provider_key": k,
        "exchange": "NSE",
        "segment": "NSE_EQ",
        "instrument_type": "EQ",
        "isin": k.split("|")[-1],
        "symbol": f"S{idx}",
        "name": f"N{idx}",
        "observed_at": "2026-12-08T10:00:00+00:00",
        "identity_evidence": "TEST_ONLY",
        "revision_sha256": "c" * 64,
    }


def _make_plan(root: Path, keys: list[str]) -> str:
    engine._checked(root / "seed.json", {"seed": True})
    plans = root / "plans"
    plans.mkdir(exist_ok=True)
    plan_id = "b" * 64
    identities = [
        {"key": k, "isin": k.split("|")[-1], "symbol": f"SYM{idx}", "name": f"Co {idx}"}
        for idx, k in enumerate(keys)
    ]
    path = plans / f"{plan_id}.json"
    engine._checked(path, {"plan_id": plan_id, "identities": identities})
    engine._pointer(root, "plan-latest.json", path)
    return plan_id


def _fake_instrument(key: str, idx: int) -> Any:
    return SimpleNamespace(
        provider="upstox",
        provider_key=key,
        isin=key.split("|")[-1],
        symbol=f"SYM{idx}",
        name=f"Co {idx}",
        exchange="NSE",
        segment="NSE_EQ",
        instrument_type="EQ",
    )


def _make_config(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, keys: list[str] | None = None
) -> operational.Config:
    root = tmp_path / "TEST_ONLY_private_market"
    initialize(root)
    keys = keys or ["NSE_EQ|INE001A01011", "NSE_EQ|INE002A01012"]
    plan_id = _make_plan(root, keys)
    cfg = operational.Config(
        root=root,
        provider_root=tmp_path / "TEST_ONLY_provider",
        v2_root=tmp_path / "TEST_ONLY_v2",
        expected_plan_id=plan_id,
        expected_securities=len(keys),
        run_user="TEST_ONLY_OPERATOR",
    )
    monkeypatch.setattr(
        operational,
        "readiness",
        lambda unused: {"running_user_matches": True, "protected_credential_available": True},
    )
    monkeypatch.setattr(
        operational,
        "_refresh_identities",
        lambda c, m, clk: ({k: _fake_instrument(k, i) for i, k in enumerate(keys)}, {"eligible": len(keys)}),
    )
    return cfg


def _set_clock(monkeypatch: pytest.MonkeyPatch, now: datetime) -> None:
    clk = {
        "session_date": str(now.date()),
        "lower_at": now.isoformat(),
        "upper_at": (now + timedelta(seconds=1)).isoformat(),
    }
    monkeypatch.setattr(operational, "guard", lambda: clk)
    monkeypatch.setattr(daily, "guard", lambda: clk)


def test_interrupted_batch_preserves_daily_attempt_and_resumes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cfg = _make_config(tmp_path, monkeypatch)
    _set_clock(monkeypatch, datetime(2026, 12, 8, 10, 0, tzinfo=UTC))

    def _boom(*args: Any, **kwargs: Any) -> dict[str, Any]:
        raise ValueError("SIMULATED_INTERRUPTION")

    monkeypatch.setattr(daily, "run", _boom)
    res1 = operational.run(cfg, session=date(2026, 12, 7), collect=True)
    assert res1["state"] == "FAILED"
    assert res1["error_code"] == "SIMULATED_INTERRUPTION"
    started_files = list((cfg.root / "operational" / "runs").glob("*.started.json"))
    assert len(started_files) == 1

    # Resume after 61-minute cooldown on same quota_day succeeds without erasing attempt 1
    _set_clock(monkeypatch, datetime(2026, 12, 8, 11, 2, tzinfo=UTC))
    monkeypatch.setattr(
        daily,
        "run",
        lambda *args, **kwargs: {"state": "CAPTURED", "api_calls": 250},
    )
    res2 = operational.run(cfg, session=date(2026, 12, 7), collect=True)
    assert res2["state"] == "CAPTURED"
    assert len(list((cfg.root / "operational" / "runs").glob("*.started.json"))) == 2


def test_quota_exhaustion_blocks_fourth_run_without_bypass(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cfg = _make_config(tmp_path, monkeypatch)
    monkeypatch.setattr(
        daily,
        "run",
        lambda *args, **kwargs: {"state": "CAPTURED", "api_calls": 500},
    )
    for hour in (8, 10, 12):
        _set_clock(monkeypatch, datetime(2026, 12, 8, hour, 0, tzinfo=UTC))
        res = operational.run(cfg, session=date(2026, 12, 7), collect=True)
        assert res["state"] == "CAPTURED"

    _set_clock(monkeypatch, datetime(2026, 12, 8, 14, 0, tzinfo=UTC))
    res4 = operational.run(cfg, session=date(2026, 12, 7), collect=True)
    assert res4["state"] == "FAILED"
    assert res4["error_code"] == "EXPANDED_DAILY_ATTEMPT_LIMIT"
    assert len(list((cfg.root / "operational" / "runs").glob("*.started.json"))) == 3


def test_duplicate_prevention_excludes_observed_and_quarantined(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = tmp_path / "TEST_ONLY_private_market"
    initialize(root)
    keys = ["NSE_EQ|INE001A01011", "NSE_EQ|INE002A01012", "NSE_EQ|INE003A01013"]
    _make_plan(root, keys)
    _set_clock(monkeypatch, datetime(2026, 12, 8, 10, 0, tzinfo=UTC))
    monkeypatch.setattr(
        engine,
        "snapshot",
        lambda r: {"rows": [{"key": "NSE_EQ|INE001A01011", "session": "2026-12-07", "close": "100.0"}]},
    )
    monkeypatch.setattr(
        engine,
        "_pointed",
        lambda r, name: {
            "plan_id": "b" * 64,
            "identities": [_plan_identity(k, i) for i, k in enumerate(keys)],
        },
    )
    overrides = {k: _fake_instrument(k, i) for i, k in enumerate(keys[:2])}
    res = daily.run(
        root,
        tmp_path / "provider",
        tmp_path / "v2",
        session=date(2026, 12, 7),
        permission_reference=PERMISSION,
        collect=False,
        identity_overrides=overrides,
    )
    assert res["state"] == "DRY_RUN"
    assert res["configured_securities"] == 3
    assert res["current_identity_eligible_securities"] == 2
    assert res["identity_exclusions_pending_review"] == ["NSE_EQ|INE003A01013"]
    assert res["already_observed"] == 1
    assert res["pending_securities"] == 1


def test_recovery_replay_uses_zero_api_calls_when_complete(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = tmp_path / "TEST_ONLY_private_market"
    initialize(root)
    keys = ["NSE_EQ|INE001A01011"]
    _make_plan(root, keys)
    _set_clock(monkeypatch, datetime(2026, 12, 8, 10, 0, tzinfo=UTC))
    monkeypatch.setattr(
        engine,
        "snapshot",
        lambda r: {"rows": [{"key": keys[0], "session": "2026-12-07", "close": "100.0"}]},
    )
    monkeypatch.setattr(
        engine,
        "_pointed",
        lambda r, name: {
            "plan_id": "b" * 64,
            "identities": [_plan_identity(keys[0], 0)],
        },
    )
    monkeypatch.setattr(
        daily,
        "_recover_scoring",
        lambda *args, **kwargs: {"new_forecasts": 0, "state": "RECOVERED"},
    )
    monkeypatch.setattr(daily, "reconcile", lambda *args, **kwargs: {"pending": 0})
    monkeypatch.setattr(daily, "_publish_market", lambda *args, **kwargs: {"state": "UNCHANGED"})
    res = daily.run(
        root,
        tmp_path / "provider",
        tmp_path / "v2",
        session=date(2026, 12, 7),
        permission_reference=PERMISSION,
        collect=True,
    )
    assert res["state"] == "REPLAY"
    assert res["api_calls"] == 0


def test_incomplete_session_not_marked_complete_before_market_close(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = tmp_path / "TEST_ONLY_private_market"
    initialize(root)
    keys = ["NSE_EQ|INE001A01011"]
    _make_plan(root, keys)
    _set_clock(monkeypatch, datetime(2026, 12, 8, 9, 30, tzinfo=UTC))
    monkeypatch.setattr(engine, "snapshot", lambda r: {"rows": []})
    monkeypatch.setattr(
        engine,
        "_pointed",
        lambda r, name: {
            "plan_id": "b" * 64,
            "identities": [_plan_identity(keys[0], 0)],
        },
    )
    monkeypatch.setattr(
        daily,
        "_timing",
        lambda r, s, m: {"session": str(s), "close_at": "2026-12-08T10:00:00+00:00"},
    )
    res = daily.run(
        root,
        tmp_path / "provider",
        tmp_path / "v2",
        session=date(2026, 12, 8),
        permission_reference=PERMISSION,
        collect=True,
    )
    assert res["state"] == "SESSION_NOT_COMPLETED"
    assert res["api_calls"] == 0
