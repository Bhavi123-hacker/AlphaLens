"""Regression tests for midnight IST quota_day safety, crash recovery, and state accounting."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from zoneinfo import ZoneInfo

import pytest
from workers.experimental_nse.acquire import initialize
from workers.nse_market import daily, engine, operational
from workers.providers import daily_clock

IST = ZoneInfo("Asia/Kolkata")


def _setup_cfg(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> operational.Config:
    root = tmp_path / "TEST_ONLY_private_market"
    initialize(root)
    plans = root / "plans"
    plans.mkdir(exist_ok=True)
    plan_id = "d" * 64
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
        provider_root=tmp_path / "TEST_ONLY_provider",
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
    return cfg


def test_run_starting_before_midnight_ist_and_finishing_after_midnight_ist(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A run starting at 23:59:50 IST (18:29:50Z) and finishing at 00:01:00 IST (18:31:00Z)
    anchors quota_day to Asia/Kolkata start date (2026-12-07), never UTC and never double-charged.
    """
    cfg = _setup_cfg(tmp_path, monkeypatch)
    start_utc = datetime(2026, 12, 7, 18, 29, 50, tzinfo=UTC)  # 2026-12-07 23:59:50 IST
    assert start_utc.astimezone(IST).date() == date(2026, 12, 7)

    monkeypatch.setattr(
        operational,
        "guard",
        lambda: {
            "session_date": str(start_utc.astimezone(IST).date()),
            "lower_at": start_utc.isoformat(),
            "upper_at": (start_utc + timedelta(seconds=1)).isoformat(),
        },
    )
    monkeypatch.setattr(
        daily,
        "run",
        lambda *args, **kwargs: {"state": "CAPTURED", "api_calls": 12},
    )
    res = operational.run(cfg, session=date(2026, 12, 7), collect=True)
    assert res["state"] == "CAPTURED"
    assert res["source_requests_last_run"] == 12
    started_files = list((cfg.root / "operational" / "runs").glob("*.started.json"))
    assert len(started_files) == 1
    started_doc = engine._read(started_files[0])
    assert started_doc["quota_day"] == "2026-12-07"
    assert started_doc["reserved_requests"] == 600


def test_ist_midnight_straddle_in_clock_bounds_rejected_at_preflight(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """If receipt_lower_at is 23:59:59 IST and receipt_upper_at is 00:00:01 IST,
    daily_clock._checked_receipt rejects with DAILY_IST_DATE_BOUNDS_DISAGREE before reservation.
    """
    lower = datetime(2026, 12, 7, 18, 29, 59, tzinfo=UTC)  # 23:59:59 IST on Dec 7
    upper = datetime(2026, 12, 7, 18, 30, 1, tzinfo=UTC)   # 00:00:01 IST on Dec 8
    fake_cal = SimpleNamespace(
        local=lower,
        monotonic=100.0,
        lower=lower.timestamp(),
        upper=upper.timestamp(),
        samples=[],
        receipt=lambda loc, mono: {
            "receipt_lower_at": lower.isoformat(),
            "receipt_upper_at": upper.isoformat(),
        },
    )
    with pytest.raises(daily_clock.ClockGateError) as exc_info:
        daily_clock._checked_receipt(fake_cal)
    assert exc_info.value.evidence["reason"] == "DAILY_IST_DATE_BOUNDS_DISAGREE"


def test_crash_recovery_preserves_started_reservation_and_counts_against_quota(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A crashed worker leaves *.started.json without *.done.json; reservation remains counted,
    and preflight-rejected runs write no *.started.json.
    """
    cfg = _setup_cfg(tmp_path, monkeypatch)
    runs_dir = cfg.root / "operational" / "runs"
    runs_dir.mkdir(parents=True, exist_ok=True)

    # Simulate 1 crashed worker (started.json present, no done.json) at 00:00:45 IST on Dec 8
    crashed_utc = datetime(2026, 12, 7, 18, 30, 45, tzinfo=UTC)
    engine._checked(
        runs_dir / "crashed001.started.json",
        {
            "run_id": "crashed001",
            "quota_day": "2026-12-08",
            "clock_lower_at": crashed_utc.isoformat(),
            "clock_upper_at": (crashed_utc + timedelta(seconds=1)).isoformat(),
            "reserved_requests": 600,
        },
    )

    monkeypatch.setattr(
        daily,
        "run",
        lambda *args, **kwargs: {"state": "CAPTURED", "api_calls": 10},
    )
    # 2 more valid runs on Dec 8 succeed (total 3/3)
    for hour_utc in (4, 6):
        now = datetime(2026, 12, 8, hour_utc, 0, tzinfo=UTC)
        monkeypatch.setattr(
            operational,
            "guard",
            lambda n=now: {
                "session_date": str(n.astimezone(IST).date()),
                "lower_at": n.isoformat(),
                "upper_at": (n + timedelta(seconds=1)).isoformat(),
            },
        )
        res = operational.run(cfg, session=date(2026, 12, 7), collect=True)
        assert res["state"] == "CAPTURED"

    # 4th attempt is preflight-rejected and writes NO *.started.json
    now4 = datetime(2026, 12, 8, 8, 0, tzinfo=UTC)
    monkeypatch.setattr(
        operational,
        "guard",
        lambda: {
            "session_date": str(now4.astimezone(IST).date()),
            "lower_at": now4.isoformat(),
            "upper_at": (now4 + timedelta(seconds=1)).isoformat(),
        },
    )
    res4 = operational.run(cfg, session=date(2026, 12, 7), collect=True)
    assert res4["state"] == "FAILED"
    assert res4["error_code"] == "EXPANDED_DAILY_ATTEMPT_LIMIT"
    assert len(list(runs_dir.glob("*.started.json"))) == 3
    assert len(list(runs_dir.glob("*.done.json"))) == 3  # 2 CAPTURED + 1 PREFLIGHT FAILED
