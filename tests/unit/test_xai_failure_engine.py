"""Unit tests for Explainable AI (XAI) and Prediction Failure Analysis Engine."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import joblib
import numpy as np
from workers.nse_market.xai_failure_engine import (
    analyze_failure_patterns,
    classify_matured_outcome,
    diagnose_losing_prediction,
    explain_horizon_ensemble,
    explain_single_model,
)

MODELS_DIR = Path(__file__).resolve().parents[2] / "data" / "models"
FEATURE_NAMES = [
    "price_return_1", "price_return_5", "price_return_10", "price_return_20",
    "volatility_20", "ma_dist_20", "rsi_14", "atr_14_rel",
    "intraday_return", "hl_range", "volume_ratio_20", "momentum_ratio",
]


def test_all_20_models_explain_consistently_and_preserve_feature_vector() -> None:
    models = {p.stem: joblib.load(p) for p in sorted(MODELS_DIR.glob("*.joblib"))}
    assert len(models) == 20

    x = np.array([0.01, 0.02, 0.03, 0.04, 0.02, -0.01, 55.0, 0.02, 0.005, 0.015, 1.2, 0.01], dtype=np.float64)
    base = np.zeros(12, dtype=np.float64)

    for h in (1, 5, 10, 20):
        res = explain_horizon_ensemble(h, models, x, base, FEATURE_NAMES)
        assert res["horizon_sessions"] == h
        assert "UNAVAILABLE" in res["shap_status"]
        assert len(res["models"]) == 5
        assert 0.0 <= res["ensemble"]["mean_direction_probability"] <= 1.0
        assert 0.0 <= res["ensemble"]["model_disagreement"] <= 0.5
        # Reproducibility check
        res2 = explain_horizon_ensemble(h, models, x, base, FEATURE_NAMES)
        assert res["ensemble"] == res2["ensemble"]


def test_linear_standardized_attribution_and_tree_occlusion() -> None:
    ridge = joblib.load(MODELS_DIR / "Ridge_Regressor_H5.joblib")
    hgb = joblib.load(MODELS_DIR / "HistGB_Classifier_H5.joblib")
    x = np.array([0.01, -0.02, 0.01, 0.03, 0.02, -0.04, 42.0, 0.025, 0.002, 0.018, 0.9, -0.01], dtype=np.float64)
    base = np.zeros(12, dtype=np.float64)

    exp_r = explain_single_model("Ridge_Regressor_H5", ridge, x, base, FEATURE_NAMES)
    assert exp_r["method"] == "EXACT_STANDARDIZED_LINEAR_ATTRIBUTION"
    assert len(exp_r["all_contributions"]) == 12
    # Sum of standardized contributions + intercept equals prediction
    intercept = float(ridge.named_steps["ridge"].intercept_)
    contrib_sum = sum(c["contribution"] for c in exp_r["all_contributions"])
    assert abs((intercept + contrib_sum) - exp_r["prediction"]) < 1e-4

    exp_h = explain_single_model("HistGB_Classifier_H5", hgb, x, base, FEATURE_NAMES)
    assert exp_h["method"] == "CROSS_SECTIONAL_MEDIAN_OCCLUSION"
    assert len(exp_h["all_contributions"]) == 12


def test_outcome_classification_never_marks_pending_as_failure() -> None:
    assert classify_matured_outcome({"status": "PENDING", "net_return_pct": -5.0}) == "PENDING"
    assert classify_matured_outcome({"status": "UNAVAILABLE"}) == "UNAVAILABLE"
    assert classify_matured_outcome({"status": "EVALUATED", "gross_return_pct": 1.5, "net_return_pct": 1.1}) == "CORRECT_PROFITABLE"
    assert classify_matured_outcome({"status": "EVALUATED", "gross_return_pct": 0.2, "net_return_pct": -0.1}) == "CORRECT_DIR_POOR_NET"
    assert classify_matured_outcome({"status": "EVALUATED", "gross_return_pct": -1.2, "net_return_pct": -1.6}) == "INCORRECT_DIRECTION"


def test_failure_diagnosis_categories_and_sample_size_guard() -> None:
    f_base = {"volatility_20": 0.015, "rsi_14": 50.0, "momentum_ratio": 0.0, "volume_ratio_20": 1.2, "atr_14_rel": 0.02}
    d_mkt = diagnose_losing_prediction({"instrument_key": "K1", "gross_return_pct": -1.0, "net_return_pct": -1.4}, f_base, None, -0.5)
    assert d_mkt["potential_failure_category"] == "Market-wide sell-off"

    d_cal = diagnose_losing_prediction({"instrument_key": "K2", "gross_return_pct": 0.15, "net_return_pct": -0.15}, f_base, None, 0.2)
    assert d_cal["potential_failure_category"] == "Poor calibration"

    d_dis = diagnose_losing_prediction(
        {"instrument_key": "K3", "gross_return_pct": -1.0, "net_return_pct": -1.3},
        f_base,
        {"ensemble": {"model_disagreement": 0.4, "bullish_votes": 3, "total_models": 5}},
        0.1,
    )
    assert d_dis["potential_failure_category"] == "Model disagreement"

    # Minimum sample-size guard (n=3 < 5 -> sufficient_sample=False)
    recs: list[dict[str, Any]] = [
        {"net_return_pct": -1.0, "features": {**f_base, "volatility_20": 0.03}, "model_disagreement": 0.0}
        for _ in range(3)
    ]
    patterns = analyze_failure_patterns(recs, min_samples=5)
    hv = next(p for p in patterns if p["condition"].startswith("High Volatility"))
    assert hv["sample_count"] == 3
    assert hv["sufficient_sample"] is False
    assert hv["ci_95_low_pct"] is not None and hv["ci_95_high_pct"] is not None
