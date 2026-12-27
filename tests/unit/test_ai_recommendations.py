"""Regression tests for ensemble, cost-aware, regime-adjusted AI/ML recommendations."""

from __future__ import annotations

import math
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import numpy as np

from workers.nse_market import multi_model_engine


class _DummyClassifier:
    def __init__(self, probs: list[float]) -> None:
        self._probs = probs

    def predict_proba(self, x: np.ndarray) -> np.ndarray:
        return np.array([[1.0 - p, p] for p in self._probs[: len(x)]], dtype=np.float64)


class _DummyRegressor:
    def __init__(self, preds: list[float]) -> None:
        self._preds = preds

    def predict(self, x: np.ndarray) -> np.ndarray:
        return np.array(self._preds[: len(x)], dtype=np.float64)


def test_ensemble_cost_aware_states_and_staleness_gate() -> None:
    today_ist = datetime.now(UTC).astimezone(ZoneInfo("Asia/Kolkata")).date()
    fresh_session = str(today_ist)
    stale_session = str(today_ist - timedelta(days=15))

    samples = [
        {
            "key": "NSE_EQ|INE002A01018",
            "session": fresh_session,
            "close": 1300.0,
            "features": [0.02, 0.04, 0.05, 0.08, 0.015, 0.03, 58.0, 0.02, 0.01, 0.02, 1.2, 0.02],
        },
        {
            "key": "NSE_EQ|INE009A01021",
            "session": fresh_session,
            "close": 1500.0,
            "features": [-0.01, -0.02, -0.03, -0.04, 0.02, -0.02, 40.0, 0.025, -0.01, 0.02, 0.9, -0.01],
        },
        {
            "key": "NSE_EQ|INE040A01034",
            "session": fresh_session,
            "close": 100.0,
            "features": [math.nan, 0.0, 0.0, 0.0, 0.01, 0.0, 50.0, 0.01, 0.0, 0.01, 1.0, 0.0],
        },
    ]

    trained: dict[str, object] = {}
    for h in (1, 5, 10, 20):
        trained[f"HistGB_Classifier_H{h}"] = _DummyClassifier([0.65, 0.42, 0.50])
        trained[f"RandomForest_H{h}"] = _DummyClassifier([0.62, 0.40, 0.50])
        trained[f"LogisticRegression_H{h}"] = _DummyClassifier([0.60, 0.44, 0.50])
        trained[f"HistGB_Regressor_H{h}"] = _DummyRegressor([0.025, -0.010, 0.0])
        trained[f"Ridge_Regressor_H{h}"] = _DummyRegressor([0.020, -0.008, 0.0])

    fresh_rankings = multi_model_engine.generate_prospective_rankings(
        samples, trained, as_of_session=fresh_session
    )
    assert set(fresh_rankings.keys()) == {"Horizon_1", "Horizon_5", "Horizon_10", "Horizon_20"}

    h5 = fresh_rankings["Horizon_5"]
    assert h5["is_stale"] is False
    assert h5["state_counts"]["BUY CANDIDATE"] == 1
    assert h5["state_counts"]["AVOID"] == 1
    assert h5["state_counts"]["INSUFFICIENT DATA"] == 1

    top = h5["top_5"][0]
    assert top["instrument_key"] == "NSE_EQ|INE002A01018"
    assert top["recommendation_state"] == "BUY CANDIDATE"
    assert top["models_agreeing"] == "5/5"
    assert top["net_expected_return"] < top["expected_return"]
    assert top["net_positive_probability"] < top["direction_probability"]
    assert top["stop_loss"] < top["entry_reference"] < top["target_1"] < top["target_2"]
    assert len(top["explanations"]) == 3

    # Stale session must suppress BUY CANDIDATE
    stale_samples = [{**s, "session": stale_session} for s in samples]
    stale_rankings = multi_model_engine.generate_prospective_rankings(
        stale_samples, trained, as_of_session=stale_session
    )
    assert stale_rankings["Horizon_5"]["is_stale"] is True
    assert stale_rankings["Horizon_5"]["state_counts"]["BUY CANDIDATE"] == 0
    assert stale_rankings["Horizon_5"]["top_5"][0]["recommendation_state"] == "WATCH"
