"""Explainable AI (XAI) and Prediction Failure Analysis Engine.

Isolated diagnostic & research layer:
- Preserves exact point-in-time 12-feature vectors at inference time (zero look-ahead).
- Explains each of the 20 existing .joblib models independently + ensemble separately.
- Uses exact standardized linear contributions for Ridge/LogisticRegression and
  cross-sectional median baseline occlusion for HistGradientBoosting/RandomForest
  (documenting SHAP unavailability in the local Python runtime).
- Classifies matured forward outcomes and diagnoses losing predictions with
  explicit hypothesis categories, Wilson 95% CIs, and minimum-sample guards.
"""

from __future__ import annotations

import json
import math
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import joblib
import numpy as np

from workers.nse_market.multi_model_engine import (
    _safe_predict_proba,
    extract_features_and_targets,
)

HORIZONS = (1, 5, 10, 20)
MODEL_FILES = (
    "HistGB_Classifier",
    "RandomForest_Classifier",
    "LogisticRegression",
    "HistGB_Regressor",
    "Ridge_Regressor",
)


def wilson_ci(failures: int, total: int, z: float = 1.96) -> tuple[float | None, float | None]:
    """Wilson score 95% confidence interval for a binomial proportion."""
    if total <= 0:
        return None, None
    p = failures / total
    denom = 1.0 + (z * z) / total
    center = (p + (z * z) / (2.0 * total)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * total)) / total)) / denom
    return round(max(0.0, center - half) * 100.0, 2), round(min(1.0, center + half) * 100.0, 2)


def _model_output(model_name: str, model_obj: Any, x_2d: np.ndarray) -> float:
    if "Classifier" in model_name or "LogisticRegression" in model_name:
        return float(_safe_predict_proba(model_obj, x_2d)[0])
    return float(model_obj.predict(x_2d)[0])


def explain_single_model(
    model_name: str,
    model_obj: Any,
    feature_vec: np.ndarray,
    baseline_vec: np.ndarray,
    feature_names: list[str],
) -> dict[str, Any]:
    """Compute exact point-in-time feature contributions for a single model."""
    x_2d = feature_vec.reshape(1, -1)
    b_2d = baseline_vec.reshape(1, -1)
    pred_val = _model_output(model_name, model_obj, x_2d)
    base_val = _model_output(model_name, model_obj, b_2d)

    contributions: list[dict[str, Any]] = []
    if hasattr(model_obj, "named_steps") and "scaler" in model_obj.named_steps:
        scaler = model_obj.named_steps["scaler"]
        est = model_obj.named_steps.get("ridge") or model_obj.named_steps.get("lr")
        coefs = est.coef_.ravel()
        z = (feature_vec - scaler.mean_) / np.where(scaler.scale_ == 0, 1.0, scaler.scale_)
        raw_contribs = coefs * z
        method = "EXACT_STANDARDIZED_LINEAR_ATTRIBUTION"
        unit = "return" if "Ridge" in model_name else "log_odds"
    else:
        raw_contribs = np.zeros(len(feature_names), dtype=np.float64)
        for j in range(len(feature_names)):
            x_occ = feature_vec.copy()
            x_occ[j] = baseline_vec[j]
            occ_val = _model_output(model_name, model_obj, x_occ.reshape(1, -1))
            raw_contribs[j] = pred_val - occ_val
        method = "CROSS_SECTIONAL_MEDIAN_OCCLUSION"
        unit = "probability" if "Classifier" in model_name else "return"

    for j, fname in enumerate(feature_names):
        c_val = float(raw_contribs[j])
        contributions.append(
            {
                "feature": fname,
                "value": round(float(feature_vec[j]), 6),
                "contribution": round(c_val, 6),
                "direction": "POSITIVE" if c_val >= 0 else "NEGATIVE",
            }
        )
    contributions.sort(key=lambda r: abs(r["contribution"]), reverse=True)

    return {
        "model_name": model_name,
        "method": method,
        "unit": unit,
        "prediction": round(pred_val, 6),
        "baseline_prediction": round(base_val, 6),
        "top_positive": [c for c in contributions if c["contribution"] > 0][:3],
        "top_negative": [c for c in contributions if c["contribution"] < 0][:3],
        "all_contributions": contributions,
    }


def explain_horizon_ensemble(
    horizon: int,
    models: dict[str, Any],
    feature_vec: np.ndarray,
    baseline_vec: np.ndarray,
    feature_names: list[str],
    *,
    model_version: str = "alphalens.multi_model_v1",
) -> dict[str, Any]:
    """Explain all 5 models for a given horizon independently + ensemble separately."""
    per_model: dict[str, Any] = {}
    clf_probs: list[float] = []
    reg_rets: list[float] = []
    clf_contribs = np.zeros(len(feature_names), dtype=np.float64)
    clf_count = 0

    for family in MODEL_FILES:
        m_name = f"{family}_H{horizon}"
        m_obj = models.get(m_name)
        if m_obj is None:
            continue
        exp = explain_single_model(m_name, m_obj, feature_vec, baseline_vec, feature_names)
        per_model[m_name] = exp
        if "Classifier" in family or "LogisticRegression" in family:
            clf_probs.append(exp["prediction"])
            if exp["unit"] == "probability":
                c_map = {c["feature"]: c["contribution"] for c in exp["all_contributions"]}
                clf_contribs += np.array([c_map[f] for f in feature_names], dtype=np.float64)
                clf_count += 1
        else:
            reg_rets.append(exp["prediction"])

    mean_prob = float(np.mean(clf_probs)) if clf_probs else 0.5
    prob_std = float(np.std(clf_probs)) if len(clf_probs) > 1 else 0.0
    mean_ret = float(np.mean(reg_rets)) if reg_rets else 0.0
    bullish_votes = sum(1 for p in clf_probs if p >= 0.5) + sum(1 for r in reg_rets if r > 0)
    total_votes = len(clf_probs) + len(reg_rets)

    ens_contribs = []
    if clf_count > 0:
        avg_c = clf_contribs / clf_count
        for j, fname in enumerate(feature_names):
            ens_contribs.append(
                {
                    "feature": fname,
                    "value": round(float(feature_vec[j]), 6),
                    "contribution": round(float(avg_c[j]), 6),
                    "direction": "POSITIVE" if avg_c[j] >= 0 else "NEGATIVE",
                }
            )
        ens_contribs.sort(key=lambda r: abs(r["contribution"]), reverse=True)

    return {
        "horizon_sessions": horizon,
        "model_version": model_version,
        "explained_at": datetime.now(UTC).isoformat(),
        "shap_status": "UNAVAILABLE_IN_LOCAL_RUNTIME_USING_EXACT_LINEAR_AND_MEDIAN_OCCLUSION",
        "ensemble": {
            "mean_direction_probability": round(mean_prob, 4),
            "classifier_prob_std": round(prob_std, 4),
            "mean_expected_return": round(mean_ret, 6),
            "bullish_votes": bullish_votes,
            "total_models": total_votes,
            "model_disagreement": round(1.0 - max(bullish_votes, total_votes - bullish_votes) / max(total_votes, 1), 4),
            "top_contributions": ens_contribs[:5],
        },
        "models": per_model,
    }


def classify_matured_outcome(outcome_row: dict[str, Any]) -> str:
    """Classify a prediction outcome strictly after maturity; never labels PENDING as failure."""
    status = outcome_row.get("status")
    if status == "PENDING":
        return "PENDING"
    if status != "EVALUATED":
        return "UNAVAILABLE"

    net_ret = float(outcome_row.get("net_return_pct") or 0.0)
    gross_ret = float(outcome_row.get("gross_return_pct") or 0.0)
    if gross_ret > 0 and net_ret > 0:
        return "CORRECT_PROFITABLE"
    if gross_ret > 0 and net_ret <= 0:
        return "CORRECT_DIR_POOR_NET"
    return "INCORRECT_DIRECTION"


def diagnose_losing_prediction(
    outcome_row: dict[str, Any],
    feature_map: dict[str, float],
    explanation: dict[str, Any] | None,
    benchmark_net_pct: float | None,
) -> dict[str, Any]:
    """Produce a structured hypothesis diagnosis for a matured losing prediction."""
    net_ret = float(outcome_row.get("net_return_pct") or 0.0)
    gross_ret = float(outcome_row.get("gross_return_pct") or 0.0)
    ens = (explanation or {}).get("ensemble") or {}
    disagreement = float(ens.get("model_disagreement") or 0.0)

    vol_20 = feature_map.get("volatility_20", 0.0)
    rsi_14 = feature_map.get("rsi_14", 50.0)
    mom_ratio = feature_map.get("momentum_ratio", 0.0)
    vol_ratio = feature_map.get("volume_ratio_20", 1.0)
    atr_rel = feature_map.get("atr_14_rel", 0.0)

    evidence: list[str] = []
    if benchmark_net_pct is not None and benchmark_net_pct <= -0.25 and gross_ret < 0:
        category = "Market-wide sell-off"
        evidence.append(f"Universe benchmark net return was {benchmark_net_pct:+.2f}% over the same holding window.")
    elif gross_ret > 0 and net_ret <= 0:
        category = "Poor calibration"
        evidence.append(f"Gross return was positive ({gross_ret:+.2f}%), but transaction costs turned net return negative ({net_ret:+.2f}%).")
    elif disagreement >= 0.4:
        category = "Model disagreement"
        evidence.append(f"Model disagreement was elevated ({disagreement:.2f}; {ens.get('bullish_votes')}/{ens.get('total_models')} bullish).")
    elif vol_20 >= 0.025 or atr_rel >= 0.035:
        category = "Volatility shock"
        evidence.append(f"Elevated pre-entry volatility (vol_20={vol_20:.4f}, atr_14_rel={atr_rel:.4f}).")
    elif vol_ratio < 0.8:
        category = "Weak volume confirmation"
        evidence.append(f"Below-average volume ratio at signal (volume_ratio_20={vol_ratio:.2f}).")
    elif mom_ratio > 0.02 or rsi_14 >= 65.0:
        category = "Momentum reversal"
        evidence.append(f"Extended short-term momentum/RSI (momentum_ratio={mom_ratio:.4f}, rsi_14={rsi_14:.1f}) reversed.")
    else:
        category = "Feature instability"
        evidence.append("Negative realized return without single-factor extreme; consistent with regime noise.")

    top_contribs = ens.get("top_contributions") or []
    top_pos = [c for c in top_contribs if c.get("contribution", 0) > 0][:2]
    top_neg = [c for c in top_contribs if c.get("contribution", 0) < 0][:2]

    return {
        "instrument_key": outcome_row.get("instrument_key"),
        "symbol": outcome_row.get("symbol"),
        "signal_session": outcome_row.get("signal_session"),
        "exit_session": outcome_row.get("exit_session"),
        "expected_net_return": outcome_row.get("net_expected_return"),
        "actual_net_return_pct": net_ret,
        "benchmark_net_return_pct": benchmark_net_pct,
        "model_disagreement": disagreement,
        "potential_failure_category": category,
        "hypothesis_note": "Diagnostic hypothesis only; not an established causal proof.",
        "evidence": evidence,
        "largest_positive_contributions": top_pos,
        "largest_negative_contributions": top_neg,
        "feature_values": feature_map,
    }


def analyze_failure_patterns(
    evaluated_records: list[dict[str, Any]],
    *,
    min_samples: int = 5,
) -> list[dict[str, Any]]:
    """Aggregate failure rates and returns across market/feature conditions with minimum sample guards."""
    buckets: dict[str, list[dict[str, Any]]] = {
        "High Volatility (vol_20 >= 0.025)": [],
        "Low Volatility (vol_20 < 0.025)": [],
        "Overbought RSI (rsi_14 >= 65)": [],
        "Neutral/Oversold RSI (rsi_14 < 65)": [],
        "Weak Volume (volume_ratio_20 < 0.8)": [],
        "Strong Volume (volume_ratio_20 >= 0.8)": [],
        "High Model Disagreement (>= 0.4)": [],
        "Low Model Disagreement (< 0.4)": [],
    }
    for rec in evaluated_records:
        f = rec.get("features") or {}
        if f.get("volatility_20", 0.0) >= 0.025:
            buckets["High Volatility (vol_20 >= 0.025)"].append(rec)
        else:
            buckets["Low Volatility (vol_20 < 0.025)"].append(rec)
        if f.get("rsi_14", 50.0) >= 65.0:
            buckets["Overbought RSI (rsi_14 >= 65)"].append(rec)
        else:
            buckets["Neutral/Oversold RSI (rsi_14 < 65)"].append(rec)
        if f.get("volume_ratio_20", 1.0) < 0.8:
            buckets["Weak Volume (volume_ratio_20 < 0.8)"].append(rec)
        else:
            buckets["Strong Volume (volume_ratio_20 >= 0.8)"].append(rec)
        if (rec.get("model_disagreement") or 0.0) >= 0.4:
            buckets["High Model Disagreement (>= 0.4)"].append(rec)
        else:
            buckets["Low Model Disagreement (< 0.4)"].append(rec)

    summary: list[dict[str, Any]] = []
    for label, rows in buckets.items():
        n = len(rows)
        if n == 0:
            summary.append(
                {
                    "condition": label,
                    "sample_count": 0,
                    "sufficient_sample": False,
                    "failure_rate_pct": None,
                    "ci_95_low_pct": None,
                    "ci_95_high_pct": None,
                    "mean_net_return_pct": None,
                }
            )
            continue
        failures = sum(1 for r in rows if (r.get("net_return_pct") or 0.0) <= 0.0)
        ci_lo, ci_hi = wilson_ci(failures, n)
        mean_ret = round(sum(float(r.get("net_return_pct") or 0.0) for r in rows) / n, 4)
        summary.append(
            {
                "condition": label,
                "sample_count": n,
                "sufficient_sample": n >= min_samples,
                "failure_rate_pct": round((failures / n) * 100.0, 2),
                "ci_95_low_pct": ci_lo,
                "ci_95_high_pct": ci_hi,
                "mean_net_return_pct": mean_ret,
            }
        )
    return summary


def run_xai_and_failure_analysis(
    tracking_dir: Path,
    market_view_doc: dict[str, Any],
    models_dir: Path,
    *,
    aiml_metrics_path: Path | None = None,
    out_dir: Path | None = None,
) -> dict[str, Any]:
    """Run isolated XAI & failure diagnosis across forward snapshots and all 20 models."""
    histories = market_view_doc.get("histories") or {}
    samples, feature_names = extract_features_and_targets(histories)

    # Index point-in-time feature vectors strictly by (instrument_key, session)
    feat_index: dict[tuple[str, str], np.ndarray] = {}
    session_vectors: dict[str, list[np.ndarray]] = {}
    for s in samples:
        k = str(s.get("instrument_key") or s.get("key") or "")
        sess = str(s["session"])
        vec = np.asarray(s["features"], dtype=np.float64)
        feat_index[(k, sess)] = vec
        session_vectors.setdefault(sess, []).append(vec)

    models: dict[str, Any] = {}
    for p in sorted(models_dir.glob("*.joblib")):
        models[p.stem] = joblib.load(p)

    eval_path = tracking_dir / "evaluations" / "latest.json"
    eval_doc = json.loads(eval_path.read_text(encoding="utf-8")) if eval_path.exists() else {"horizons": {}}

    horizon_reports: dict[str, Any] = {}
    all_evaluated_records: list[dict[str, Any]] = []
    all_diagnoses: list[dict[str, Any]] = []
    failure_cat_counts: dict[str, int] = {}

    for h in HORIZONS:
        h_key = f"Horizon_{h}"
        h_eval = (eval_doc.get("horizons") or {}).get(h_key) or {}
        latest = h_eval.get("latest_evaluation")
        if not latest:
            horizon_reports[h_key] = {"horizon_sessions": h, "explanations": [], "outcome_counts": {}, "diagnoses": []}
            continue

        sig_sess = str(latest.get("signal_session") or "")
        vecs_for_sess = session_vectors.get(sig_sess) or []
        baseline_vec = (
            np.median(np.vstack(vecs_for_sess), axis=0)
            if vecs_for_sess
            else np.zeros(len(feature_names), dtype=np.float64)
        )
        bench_net = (latest.get("benchmark") or {}).get("net_return_pct")
        outcomes = (latest.get("research_candidates") or {}).get("outcomes") or []

        explanations: list[dict[str, Any]] = []
        outcome_counts: dict[str, int] = {}
        h_diagnoses: list[dict[str, Any]] = []

        for row in outcomes:
            k = str(row.get("instrument_key") or "")
            vec = feat_index.get((k, sig_sess))
            exp = (
                explain_horizon_ensemble(h, models, vec, baseline_vec, feature_names)
                if vec is not None
                else None
            )
            cls = classify_matured_outcome(row)
            outcome_counts[cls] = outcome_counts.get(cls, 0) + 1
            f_map = {fn: round(float(vec[j]), 6) for j, fn in enumerate(feature_names)} if vec is not None else {}

            explanations.append(
                {
                    "instrument_key": k,
                    "symbol": row.get("symbol"),
                    "rank": row.get("rank"),
                    "recommendation_state": row.get("recommendation_state"),
                    "outcome_classification": cls,
                    "gross_return_pct": row.get("gross_return_pct"),
                    "net_return_pct": row.get("net_return_pct"),
                    "features": f_map,
                    "explanation": exp,
                }
            )

            if cls in {"CORRECT_PROFITABLE", "CORRECT_DIR_POOR_NET", "INCORRECT_DIRECTION"}:
                rec = {
                    "horizon": h,
                    "instrument_key": k,
                    "net_return_pct": row.get("net_return_pct"),
                    "features": f_map,
                    "model_disagreement": (exp or {}).get("ensemble", {}).get("model_disagreement", 0.0),
                }
                all_evaluated_records.append(rec)

            if cls in {"CORRECT_DIR_POOR_NET", "INCORRECT_DIRECTION"}:
                diag = diagnose_losing_prediction(row, f_map, exp, bench_net)
                h_diagnoses.append(diag)
                all_diagnoses.append(diag)
                cat = diag["potential_failure_category"]
                failure_cat_counts[cat] = failure_cat_counts.get(cat, 0) + 1

        horizon_reports[h_key] = {
            "horizon_sessions": h,
            "signal_session": sig_sess,
            "exit_session": latest.get("exit_session"),
            "outcome_counts": outcome_counts,
            "explanations": explanations,
            "diagnoses": h_diagnoses,
        }

    aiml_summary = {}
    if aiml_metrics_path and aiml_metrics_path.exists():
        aiml_doc = json.loads(aiml_metrics_path.read_text(encoding="utf-8"))
        aiml_summary = {
            "models_oos": aiml_doc.get("models_oos", []),
            "ensemble_comparison": aiml_doc.get("ensemble_comparison", []),
            "explainability": aiml_doc.get("explainability", {}),
        }

    result = {
        "schema": "alphalens.xai_failure_analysis.v1",
        "generated_at": datetime.now(UTC).isoformat(),
        "models_loaded": len(models),
        "feature_names": feature_names,
        "shap_available": False,
        "explanation_methods": [
            "EXACT_STANDARDIZED_LINEAR_ATTRIBUTION (Ridge_Regressor, LogisticRegression)",
            "CROSS_SECTIONAL_MEDIAN_OCCLUSION (HistGB_Classifier, HistGB_Regressor, RandomForest_Classifier)",
            "OOS_PERMUTATION_IMPORTANCE (Global validation-set importance)",
        ],
        "failure_pattern_analysis": analyze_failure_patterns(all_evaluated_records, min_samples=5),
        "failure_category_distribution": failure_cat_counts,
        "matured_evaluated_count": len(all_evaluated_records),
        "matured_losing_count": len(all_diagnoses),
        "horizons": horizon_reports,
        "model_comparison_oos": aiml_summary,
    }

    target_dir = out_dir or (tracking_dir.parent / "xai_failure_analysis")
    target_dir.mkdir(parents=True, exist_ok=True)
    (target_dir / "latest.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result
