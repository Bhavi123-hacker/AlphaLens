"""Regression tests for failure-path provider request accounting and sqlite reconciliation."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from zoneinfo import ZoneInfo

import pytest
from workers.experimental_nse.acquire import initialize
from workers.nse_market import daily, engine, operational

IST = ZoneInfo("Asia/Kolkata")


def _setup_cfg(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> operational.Config:
    root = tmp_path / "TEST_ONLY_private_market"
    initialize(root)
    provider_root = tmp_path / "TEST_ONLY_provider"
    engine.ProviderStore(provider_root).initialize()
    plans = root / "plans"
    plans.mkdir(exist_ok=True)
    plan_id = "e" * 64
    key = "NSE_EQ|INE001A01011"
    path = plans / f"{plan_id}.json"
    engine._checked(
        path,
        {
            "plan_id": plan_id,
            "identities": [
                {
                    "provider": "upstox",
                    "provider_key": key,
                    "exchange": "NSE",
                    "segment": "NSE_EQ",
                    "instrument_type": "EQ",
                    "isin": "INE001A01011",
                    "symbol": "S0",
                    "name": "N0",
                    "observed_at": "2026-12-08T10:00:00+00:00",
                    "identity_evidence": "TEST_ONLY",
                    "revision_sha256": "c" * 64,
                }
            ],
        },
    )
    engine._pointer(root, "plan-latest.json", path)
    cfg = operational.Config(
        root=root,
        provider_root=provider_root,
        v2_root=tmp_path / "TEST_ONLY_v2",
        expected_plan_id=plan_id,
        expected_securities=1,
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
        lambda c, m, clk: (
            {
                key: SimpleNamespace(
                    provider="upstox",
                    provider_key=key,
                    isin="INE001A01011",
                    symbol="S0",
                    name="N0",
                    exchange="NSE",
                    segment="NSE_EQ",
                    instrument_type="EQ",
                )
            },
            {"eligible": 1},
        ),
    )
    now = datetime(2026, 12, 9, 10, 0, tzinfo=UTC)
    monkeypatch.setattr(
        operational,
        "guard",
        lambda: {
            "session_date": str(now.astimezone(IST).date()),
            "lower_at": now.isoformat(),
            "upper_at": (now + timedelta(seconds=1)).isoformat(),
        },
    )
    return cfg


def test_failure_after_zero_provider_attempts_persists_zero_actual_and_keeps_reservation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cfg = _setup_cfg(tmp_path, monkeypatch)

    def _fail_immediately(*args: Any, **kwargs: Any) -> dict[str, Any]:
        raise ValueError("STAGE_FAILED_BEFORE_GET")

    monkeypatch.setattr(daily, "run", _fail_immediately)
    res = operational.run(cfg, session=date(2026, 12, 8), collect=True)
    assert res["state"] == "FAILED"
    assert res["source_requests_last_run"] == 0
    assert res["request_accounting"] == {
        "reserved_requests": 600,
        "actual_attempts": 0,
        "succeeded_requests": 0,
        "failed_requests": 0,
    }
    # Started reservation remains intact (never refunded)
    started = list((cfg.root / "operational" / "runs").glob("*.started.json"))
    assert len(started) == 1
    assert engine._read(started[0])["reserved_requests"] == 600


def test_failure_after_one_failed_provider_attempt_reconciles_with_sqlite(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cfg = _setup_cfg(tmp_path, monkeypatch)

    def _fail_on_first_get(*args: Any, **kwargs: Any) -> dict[str, Any]:
        meter = kwargs["meter"]
        quota_store = meter.store._quota_store("upstox")

        def _fake_get(op: Any, **kw: Any) -> Any:
            with quota_store.connection() as conn:
                conn.execute(
                    "INSERT INTO attempts(provider, request_id, attempt, reserved_at, outcome, retry_at) "
                    "VALUES ('upstox', 'req-1', 1, 1796800000.0, 'FAILED', NULL)"
                )
            raise ValueError("PROVIDER_CLOCK_OR_BACKOFF_GUARD")

        monkeypatch.setattr(meter.client, "get", _fake_get)
        meter.get("candle")
        return {"state": "CAPTURED"}

    monkeypatch.setattr(daily, "run", _fail_on_first_get)
    res = operational.run(cfg, session=date(2026, 12, 8), collect=True)
    assert res["state"] == "FAILED"
    assert res["error_code"] == "PROVIDER_CLOCK_OR_BACKOFF_GUARD"
    assert res["source_requests_last_run"] == 1
    assert res["request_accounting"] == {
        "reserved_requests": 600,
        "actual_attempts": 1,
        "succeeded_requests": 0,
        "failed_requests": 1,
    }
    # Verify reconciliation with providers.sqlite3
    quota_store = engine.ProviderStore(cfg.provider_root)._quota_store("upstox")
    with quota_store.connection() as conn:
        rows = conn.execute("SELECT outcome, COUNT(*) FROM attempts GROUP BY outcome").fetchall()
    assert dict(rows) == {"FAILED": 1}


def test_failure_after_multiple_attempts_reconciles_succeeded_and_failed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cfg = _setup_cfg(tmp_path, monkeypatch)

    def _fail_on_fourth_get(*args: Any, **kwargs: Any) -> dict[str, Any]:
        meter = kwargs["meter"]
        quota_store = meter.store._quota_store("upstox")
        idx = {"n": 0}

        def _fake_get(op: Any, **kw: Any) -> Any:
            idx["n"] += 1
            n = idx["n"]
            outcome = "SUCCEEDED" if n <= 3 else "FAILED"
            with quota_store.connection() as conn:
                conn.execute(
                    "INSERT INTO attempts(provider, request_id, attempt, reserved_at, outcome, retry_at) "
                    "VALUES (?, ?, 1, 1796800000.0, ?, NULL)",
                    ("upstox", f"req-{n}", outcome),
                )
            if n == 4:
                raise ValueError("PROVIDER_BACKOFF_ON_4TH")
            return SimpleNamespace(status=200, body=b"{}")

        monkeypatch.setattr(meter.client, "get", _fake_get)
        for _ in range(4):
            meter.get("candle")
        return {"state": "CAPTURED"}

    monkeypatch.setattr(daily, "run", _fail_on_fourth_get)
    res = operational.run(cfg, session=date(2026, 12, 8), collect=True)
    assert res["state"] == "FAILED"
    assert res["source_requests_last_run"] == 4
    assert res["request_accounting"] == {
        "reserved_requests": 600,
        "actual_attempts": 4,
        "succeeded_requests": 3,
        "failed_requests": 1,
    }
    quota_store = engine.ProviderStore(cfg.provider_root)._quota_store("upstox")
    with quota_store.connection() as conn:
        rows = conn.execute("SELECT outcome, COUNT(*) FROM attempts GROUP BY outcome").fetchall()
    assert dict(rows) == {"SUCCEEDED": 3, "FAILED": 1}


def test_preflight_rejection_preserves_zero_reservation_and_accounting(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cfg = _setup_cfg(tmp_path, monkeypatch)
    runs_dir = cfg.root / "operational" / "runs"
    runs_dir.mkdir(parents=True, exist_ok=True)
    for i in range(3):
        t = datetime(2026, 12, 9, 2 + i * 2, 0, tzinfo=UTC)
        engine._checked(
            runs_dir / f"prior{i}.started.json",
            {
                "run_id": f"prior{i}",
                "quota_day": "2026-12-09",
                "clock_lower_at": t.isoformat(),
                "clock_upper_at": (t + timedelta(seconds=1)).isoformat(),
                "reserved_requests": 600,
            },
        )
    res = operational.run(cfg, session=date(2026, 12, 8), collect=True)
    assert res["state"] == "FAILED"
    assert res["error_code"] == "EXPANDED_DAILY_ATTEMPT_LIMIT"
    assert res["source_requests_last_run"] == 0
    assert res["request_accounting"] == {
        "reserved_requests": 0,
        "actual_attempts": 0,
        "succeeded_requests": 0,
        "failed_requests": 0,
    }
    assert len(list(runs_dir.glob("*.started.json"))) == 3
