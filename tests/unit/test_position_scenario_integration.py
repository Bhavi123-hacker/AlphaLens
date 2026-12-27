"""Regression tests for position-scenario integration with ensemble recommendations."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from alphalens_api.nse_market import _verified_recommendation_reference
from workers.personal import research_sizing


def _write_results(tmp_path: Path, candidates: list[dict], *, age_days: int = 1) -> Path:
    now = datetime.now(UTC)
    session_date = str(now.astimezone(ZoneInfo("Asia/Kolkata")).date() - timedelta(days=age_days))
    for c in candidates:
        c.setdefault("session", session_date)
    payload = {
        "schema": "alphalens.multi_model_evaluation.v1",
        "generated_at": (now - timedelta(minutes=5)).isoformat(),
        "as_of_session": session_date,
        "rankings": {"Horizon_5": {"top_20": candidates}},
    }
    p = tmp_path / "multi_model_execution_results.json"
    p.write_text(json.dumps(payload), encoding="utf-8")
    return p


def test_valid_recommendation_converted_to_position_scenario(tmp_path: Path) -> None:
    p = _write_results(
        tmp_path,
        [
            {
                "instrument_key": "NSE_EQ|INE0CLI01024",
                "symbol": "INE0CLI01024",
                "horizon_sessions": 5,
                "recommendation_state": "WATCH",
                "entry_reference": 250.0,
                "latest_close": 250.0,
                "stop_loss": 235.0,
                "target_1": 272.5,
                "risk_classification": "MODERATE",
            }
        ],
    )
    ref = _verified_recommendation_reference("NSE_EQ|INE0CLI01024", results_path=p)
    assert ref is not None
    assert ref["observed_price"] == "250.0"
    sizing = research_sizing.calculate(
        observed_price=Decimal(ref["observed_price"]),
        budget=Decimal("100000"),
        loss_budget=Decimal("2000"),
        assumed_stop_percent=Decimal("2.5"),
        round_trip_cost_bps=Decimal("35"),
        observation_date=datetime.fromisoformat(ref["session"]).date(),
        source=ref["source"],
        as_of=datetime.now(UTC).astimezone(ZoneInfo("Asia/Kolkata")).date(),
    )
    assert sizing["quantity_whole_units"] > 0


def test_empty_candidate_set_returns_none(tmp_path: Path) -> None:
    p = _write_results(tmp_path, [])
    assert _verified_recommendation_reference("NSE_EQ|INE0CLI01024", results_path=p) is None


def test_missing_reference_price_rejected(tmp_path: Path) -> None:
    p = _write_results(
        tmp_path,
        [
            {
                "instrument_key": "NSE_EQ|INE0CLI01024",
                "symbol": "INE0CLI01024",
                "recommendation_state": "WATCH",
                "entry_reference": None,
                "latest_close": None,
                "stop_loss": 235.0,
                "target_1": 272.5,
                "risk_classification": "MODERATE",
            }
        ],
    )
    with pytest.raises(ValueError, match="RECOMMENDATION_REFERENCE_PRICE_INVALID"):
        _verified_recommendation_reference("NSE_EQ|INE0CLI01024", results_path=p)


def test_invalid_stop_loss_rejected(tmp_path: Path) -> None:
    p = _write_results(
        tmp_path,
        [
            {
                "instrument_key": "NSE_EQ|INE0CLI01024",
                "symbol": "INE0CLI01024",
                "recommendation_state": "WATCH",
                "entry_reference": 250.0,
                "stop_loss": 260.0,
                "target_1": 272.5,
                "risk_classification": "MODERATE",
            }
        ],
    )
    with pytest.raises(ValueError, match="RECOMMENDATION_STOP_LOSS_INVALID"):
        _verified_recommendation_reference("NSE_EQ|INE0CLI01024", results_path=p)


def test_stale_recommendation_rejected(tmp_path: Path) -> None:
    p = _write_results(
        tmp_path,
        [
            {
                "instrument_key": "NSE_EQ|INE0CLI01024",
                "symbol": "INE0CLI01024",
                "recommendation_state": "WATCH",
                "entry_reference": 250.0,
                "stop_loss": 235.0,
                "target_1": 272.5,
                "risk_classification": "MODERATE",
            }
        ],
        age_days=12,
    )
    with pytest.raises(ValueError, match="STALE_SCENARIO_REFERENCE_REJECTED"):
        _verified_recommendation_reference("NSE_EQ|INE0CLI01024", results_path=p)


def test_unknown_security_returns_none(tmp_path: Path) -> None:
    p = _write_results(
        tmp_path,
        [
            {
                "instrument_key": "NSE_EQ|INE0CLI01024",
                "symbol": "INE0CLI01024",
                "recommendation_state": "WATCH",
                "entry_reference": 250.0,
                "stop_loss": 235.0,
                "target_1": 272.5,
                "risk_classification": "MODERATE",
            }
        ],
    )
    assert _verified_recommendation_reference("NSE_EQ|INE999Z99999", results_path=p) is None


def test_risk_limit_violation_rejected(tmp_path: Path) -> None:
    p = _write_results(
        tmp_path,
        [
            {
                "instrument_key": "NSE_EQ|INE0CLI01024",
                "symbol": "INE0CLI01024",
                "recommendation_state": "WATCH",
                "entry_reference": 250.0,
                "stop_loss": 235.0,
                "target_1": 272.5,
                "risk_classification": "MODERATE",
            }
        ],
    )
    ref = _verified_recommendation_reference("NSE_EQ|INE0CLI01024", results_path=p)
    assert ref is not None
    with pytest.raises(Exception):
        research_sizing.calculate(
            observed_price=Decimal(ref["observed_price"]),
            budget=Decimal("100000"),
            loss_budget=Decimal("0"),
            assumed_stop_percent=Decimal("2.5"),
            round_trip_cost_bps=Decimal("35"),
            observation_date=datetime.fromisoformat(ref["session"]).date(),
            source=ref["source"],
            as_of=datetime.now(UTC).astimezone(ZoneInfo("Asia/Kolkata")).date(),
        )


def test_multiple_candidates_selects_requested_key(tmp_path: Path) -> None:
    p = _write_results(
        tmp_path,
        [
            {
                "instrument_key": "NSE_EQ|INE0CLI01024",
                "symbol": "INE0CLI01024",
                "recommendation_state": "WATCH",
                "entry_reference": 250.0,
                "stop_loss": 235.0,
                "target_1": 272.5,
                "risk_classification": "MODERATE",
            },
            {
                "instrument_key": "NSE_EQ|INE074C01013",
                "symbol": "INE074C01013",
                "recommendation_state": "BUY CANDIDATE",
                "entry_reference": 420.0,
                "stop_loss": 398.0,
                "target_1": 453.0,
                "risk_classification": "LOW",
            },
        ],
    )
    ref = _verified_recommendation_reference("NSE_EQ|INE074C01013", results_path=p)
    assert ref is not None
    assert ref["observed_price"] == "420.0"
    assert ref["recommendation_state"] == "BUY CANDIDATE"


def test_missing_current_session_insufficient_data_rejected(tmp_path: Path) -> None:
    p = _write_results(
        tmp_path,
        [
            {
                "instrument_key": "NSE_EQ|INE0CLI01024",
                "symbol": "INE0CLI01024",
                "recommendation_state": "INSUFFICIENT DATA",
                "entry_reference": None,
                "latest_close": None,
                "stop_loss": None,
                "target_1": None,
                "risk_classification": None,
            }
        ],
        age_days=1,
    )
    with pytest.raises(ValueError, match="INSUFFICIENT_RECOMMENDATION_DATA"):
        _verified_recommendation_reference("NSE_EQ|INE0CLI01024", results_path=p)


def test_historical_reference_preserves_actual_observation_date(tmp_path: Path) -> None:
    p = _write_results(
        tmp_path,
        [
            {
                "instrument_key": "NSE_EQ|INE0CLI01024",
                "symbol": "INE0CLI01024",
                "recommendation_state": "WATCH",
                "entry_reference": 250.0,
                "stop_loss": 235.0,
                "target_1": 272.5,
                "risk_classification": "MODERATE",
            }
        ],
        age_days=4,
    )
    today_ist = datetime.now(UTC).astimezone(ZoneInfo("Asia/Kolkata")).date()
    expected_date = str(today_ist - timedelta(days=4))
    ref = _verified_recommendation_reference("NSE_EQ|INE0CLI01024", results_path=p)
    assert ref is not None
    assert ref["session"] == expected_date
    assert ref["session"] != str(today_ist)
    assert ref["observation_age_days"] == 4
