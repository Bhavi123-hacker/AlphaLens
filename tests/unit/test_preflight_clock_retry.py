"""Regression tests for bounded post-wake independent clock preflight retries."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from workers.nse_market import engine, operational
from workers.providers.daily_clock import ClockGateError


def _valid_clock() -> dict[str, Any]:
    now = datetime(2026, 12, 23, 15, 0, tzinfo=UTC)
    return {
        "state": "INDEPENDENT_DATE_BOUNDS_AGREE",
        "session_date": "2026-12-23",
        "lower_at": now.isoformat(),
        "upper_at": (now + timedelta(milliseconds=80)).isoformat(),
    }


def _clock_err(reason: str, code: str = "DAILY_INDEPENDENT_CLOCK_UNAVAILABLE") -> ClockGateError:
    return ClockGateError(
        code,
        stage="ACQUISITION",
        context={"reason": reason, "maximum_age_seconds": 30.0},
        code=code,
    )


def test_valid_clock_succeeds_without_retry(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = 0
    sleeps: list[float] = []

    def fake_guard() -> dict[str, Any]:
        nonlocal calls
        calls += 1
        return _valid_clock()

    monkeypatch.setattr(operational, "guard", fake_guard)
    monkeypatch.setattr(operational.time, "sleep", sleeps.append)

    clock, meta = operational._guard_with_bounded_retry(allow_retry=True)
    assert clock["state"] == "INDEPENDENT_DATE_BOUNDS_AGREE"
    assert calls == 1
    assert meta["attempts"] == 1
    assert meta["retry_reasons"] == []
    assert sleeps == []


@pytest.mark.parametrize(
    "transient_reason",
    [
        "NTP_PACKET_REJECTED",
        "NTP_DNS_RESOLUTION_FAILED",
        "NTP_TRANSPORT_TIMEOUT",
        "NTP_TRANSPORT_OS_ERROR",
        "NTP_PROBE_DEADLINE_EXCEEDED",
        "NTP_THREE_VALID_SAMPLES_REQUIRED",
    ],
)
def test_transient_clock_failure_recovers_within_bounded_retry(
    monkeypatch: pytest.MonkeyPatch, transient_reason: str
) -> None:
    calls = 0
    sleeps: list[float] = []
    mono = [0.0]

    def fake_guard() -> dict[str, Any]:
        nonlocal calls
        calls += 1
        if calls == 1:
            raise _clock_err(transient_reason)
        return _valid_clock()

    def fake_sleep(sec: float) -> None:
        sleeps.append(sec)
        mono[0] += sec

    monkeypatch.setattr(operational, "guard", fake_guard)
    monkeypatch.setattr(operational.time, "sleep", fake_sleep)
    monkeypatch.setattr(operational.time, "monotonic", lambda: mono[0])

    clock, meta = operational._guard_with_bounded_retry(allow_retry=True)
    assert clock["state"] == "INDEPENDENT_DATE_BOUNDS_AGREE"
    assert calls == 2
    assert meta["attempts"] == 2
    assert meta["retry_reasons"] == [transient_reason]
    assert sleeps == [operational.PREFLIGHT_CLOCK_RETRY_SLEEP_SECONDS]


@pytest.mark.parametrize(
    "non_retryable_reason",
    [
        "NTP_SOURCES_DISAGREE",
        "NTP_SOURCE_INTERVALS_DO_NOT_OVERLAP",
        "NTP_OFFSET_OR_DISTANCE_REJECTED",
        "NTP_SAMPLE_CLOCK_DISCONTINUITY",
        "CLOCK_CONTINUITY_INVALID",
    ],
)
def test_non_retryable_clock_failure_fails_immediately(
    monkeypatch: pytest.MonkeyPatch, non_retryable_reason: str
) -> None:
    calls = 0
    sleeps: list[float] = []

    def fake_guard() -> dict[str, Any]:
        nonlocal calls
        calls += 1
        raise _clock_err(non_retryable_reason)

    monkeypatch.setattr(operational, "guard", fake_guard)
    monkeypatch.setattr(operational.time, "sleep", sleeps.append)

    with pytest.raises(ClockGateError):
        operational._guard_with_bounded_retry(allow_retry=True)
    assert calls == 1
    assert sleeps == []


def test_retry_exhaustion_and_deadline_exhaustion(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = 0
    sleeps: list[float] = []
    mono = [0.0]

    def always_fail() -> dict[str, Any]:
        nonlocal calls
        calls += 1
        raise _clock_err("NTP_PACKET_REJECTED")

    def fake_sleep(sec: float) -> None:
        sleeps.append(sec)
        mono[0] += sec

    monkeypatch.setattr(operational, "guard", always_fail)
    monkeypatch.setattr(operational.time, "sleep", fake_sleep)
    monkeypatch.setattr(operational.time, "monotonic", lambda: mono[0])

    with pytest.raises(ClockGateError):
        operational._guard_with_bounded_retry(
            allow_retry=True, max_attempts=3, retry_sleep_seconds=32.0, deadline_seconds=90.0
        )
    assert calls == 3
    assert sleeps == [32.0, 32.0]

    # Tight deadline stops after 2nd attempt instead of exceeding overall budget
    calls = 0
    sleeps.clear()
    mono[0] = 0.0
    with pytest.raises(ClockGateError):
        operational._guard_with_bounded_retry(
            allow_retry=True, max_attempts=5, retry_sleep_seconds=40.0, deadline_seconds=40.0
        )
    assert calls == 2
    assert sleeps == [40.0]


def test_preflight_failure_consumes_zero_requests_or_quota(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from tests.unit.test_collection_reliability_remediation import _make_config

    cfg = _make_config(tmp_path, monkeypatch)
    monkeypatch.setattr(
        operational,
        "guard",
        lambda: (_ for _ in ()).throw(_clock_err("NTP_PACKET_REJECTED")),
    )
    monkeypatch.setattr(operational.time, "sleep", lambda _: None)

    meter_created = []
    monkeypatch.setattr(engine, "Meter", lambda *a, **kw: meter_created.append(1))

    res = operational.run(cfg, collect=True)
    assert res["state"] == "FAILED"
    assert res["error_code"] == "DAILY_INDEPENDENT_CLOCK_UNAVAILABLE"
    assert meter_created == []
    runs = cfg.root / "operational" / "runs"
    assert list(runs.glob("*.started.json")) == []
    assert len(list(runs.glob("*.done.json"))) == 1
