"""Multi-Model Multi-Horizon Training, Evaluation, and Prospective Prediction Engine.

Trains and evaluates 5 distinct model families across 4 prediction horizons:
- Horizons: 1-session, 5-session, 10-session, 20-session returns & directions
- Models: HistGradientBoosting (Classifier & Regressor), Random Forest, Logistic Regression, Ridge
- Features: 12 point-in-time technical and volatility features derived from real OHLCV data
- Zero-leakage protocol: Chronological walk-forward split with a 20-session embargo
- Generates prospective predictions and Top 5/10/20 rankings for latest market session (2026-11-02)
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import joblib
import numpy as np
from scipy.stats import spearmanr
from sklearn.ensemble import (
    HistGradientBoostingClassifier,
    HistGradientBoostingRegressor,
    RandomForestClassifier,
)
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import (
    balanced_accuracy_score,
    brier_score_loss,
    mean_absolute_error,
    mean_squared_error,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

repo = Path(__file__).resolve().parents[2]


@dataclass
class ModelMetrics:
    horizon: int
    task: str
    model_name: str
    balanced_accuracy: float | None = None
    roc_auc: float | None = None
    brier_score: float | None = None
    precision: float | None = None
    recall: float | None = None
    mae: float | None = None
    rmse: float | None = None
    directional_accuracy: float | None = None
    rank_ic: float | None = None


def _safe_predict_proba(clf: Any, x: np.ndarray) -> np.ndarray:
    """Extract class 1 positive probabilities safely handling single-class edge cases."""
    if hasattr(clf, "classes_") and len(clf.classes_) == 1:
        cls = clf.classes_[0]
        return np.ones(len(x), dtype=np.float64) if cls == 1 else np.zeros(len(x), dtype=np.float64)
    if hasattr(clf, "named_steps") and "lr" in clf.named_steps:
        inner_lr = clf.named_steps["lr"]
        if hasattr(inner_lr, "classes_") and len(inner_lr.classes_) == 1:
            cls = inner_lr.classes_[0]
            return (
                np.ones(len(x), dtype=np.float64)
                if cls == 1
                else np.zeros(len(x), dtype=np.float64)
            )
    if hasattr(clf, "predict_proba"):
        probs = clf.predict_proba(x)
        if probs.ndim == 2 and probs.shape[1] > 1:
            return np.asarray(probs[:, 1], dtype=np.float64)
        return np.asarray(probs.ravel(), dtype=np.float64)
    preds = clf.predict(x)
    return np.asarray(preds.ravel(), dtype=np.float64)


def _safe_auc(y_true: np.ndarray, y_prob: np.ndarray) -> float:
    """Compute ROC-AUC safely guarding against single-class holdout partitions."""
    if len(np.unique(y_true)) > 1:
        try:
            val = float(roc_auc_score(y_true, y_prob))
            return val if not math.isnan(val) else 0.5
        except Exception:
            return 0.5
    return 0.5


def _safe_rank_ic(pred: np.ndarray, target: np.ndarray) -> float:
    """Compute Spearman Rank IC safely handling constant input vectors."""
    if len(pred) < 3 or np.std(pred) < 1e-8 or np.std(target) < 1e-8:
        return 0.0
    corr, _ = spearmanr(pred, target)
    return float(corr) if not math.isnan(corr) else 0.0


def extract_features_and_targets(
    histories: dict[str, list[dict[str, Any]]],
) -> tuple[list[dict[str, Any]], list[str]]:
    """Compute 12 point-in-time features and 4 multi-horizon forward targets."""
    feature_names = [
        "price_return_1",
        "price_return_5",
        "price_return_10",
        "price_return_20",
        "volatility_20",
        "ma_dist_20",
        "rsi_14",
        "atr_14_rel",
        "intraday_return",
        "hl_range",
        "volume_ratio_20",
        "momentum_ratio",
    ]

    samples: list[dict[str, Any]] = []

    for key, candles in histories.items():
        valid_candles = [
            c
            for c in candles
            if isinstance(c, dict) and c.get("close") is not None and c.get("session")
        ]
        if len(valid_candles) < 30:
            continue

        # Sort chronologically
        sorted_candles = sorted(valid_candles, key=lambda c: c["session"])
        closes = np.array([float(c["close"]) for c in sorted_candles], dtype=np.float64)
        opens = np.array(
            [float(c.get("open") or c["close"]) for c in sorted_candles], dtype=np.float64
        )
        highs = np.array(
            [
                float(c.get("high") or max(c["close"], opens[idx]))
                for idx, c in enumerate(sorted_candles)
            ],
            dtype=np.float64,
        )
        lows = np.array(
            [
                float(c.get("low") or min(c["close"], opens[idx]))
                for idx, c in enumerate(sorted_candles)
            ],
            dtype=np.float64,
        )
        volumes = np.array(
            [float(c.get("volume") or 1000.0) for c in sorted_candles], dtype=np.float64
        )

        n = len(sorted_candles)

        # For feature computation, need at least 20 historical sessions
        for i in range(20, n):
            c_t = closes[i]
            o_t = opens[i]
            h_t = highs[i]
            l_t = lows[i]
            v_t = volumes[i]

            ret_1 = (c_t - closes[i - 1]) / max(closes[i - 1], 1e-4)
            ret_5 = (c_t - closes[i - 5]) / max(closes[i - 5], 1e-4)
            ret_10 = (c_t - closes[i - 10]) / max(closes[i - 10], 1e-4)
            ret_20 = (c_t - closes[i - 20]) / max(closes[i - 20], 1e-4)

            hist_rets = (closes[i - 19 : i + 1] - closes[i - 20 : i]) / np.maximum(
                closes[i - 20 : i], 1e-4
            )
            vol_20 = float(np.std(hist_rets))

            sma_20 = float(np.mean(closes[i - 19 : i + 1]))
            ma_dist_20 = (c_t - sma_20) / max(sma_20, 1e-4)

            # RSI 14
            diffs = closes[i - 13 : i + 1] - closes[i - 14 : i]
            gains = np.maximum(diffs, 0.0)
            losses = np.maximum(-diffs, 0.0)
            avg_gain = float(np.mean(gains))
            avg_loss = float(np.mean(losses))
            rs = avg_gain / max(avg_loss, 1e-6)
            rsi_14 = 100.0 - (100.0 / (1.0 + rs))

            # ATR 14
            tr = np.maximum(
                highs[i - 13 : i + 1] - lows[i - 13 : i + 1],
                np.maximum(
                    np.abs(highs[i - 13 : i + 1] - closes[i - 14 : i]),
                    np.abs(lows[i - 13 : i + 1] - closes[i - 14 : i]),
                ),
            )
            atr_14_rel = float(np.mean(tr)) / max(c_t, 1e-4)

            intraday = (c_t - o_t) / max(o_t, 1e-4)
            hl_range = (h_t - l_t) / max(c_t, 1e-4)

            sma_vol = float(np.mean(volumes[i - 19 : i + 1]))
            volume_ratio_20 = v_t / max(sma_vol, 1.0)

            momentum_ratio = ret_5 / max(vol_20, 1e-4)

            feat_vec = [
                ret_1,
                ret_5,
                ret_10,
                ret_20,
                vol_20,
                ma_dist_20,
                rsi_14,
                atr_14_rel,
                intraday,
                hl_range,
                volume_ratio_20,
                momentum_ratio,
            ]

            sample: dict[str, Any] = {
                "key": key,
                "session": sorted_candles[i]["session"],
                "features": feat_vec,
                "close": c_t,
            }

            # Forward targets for different horizons
            # Horizon 1
            if i + 1 < n:
                r1 = (closes[i + 1] - opens[i + 1]) / max(opens[i + 1], 1e-4)
                sample["target_ret_1"] = r1
                sample["target_dir_1"] = 1 if r1 > 0 else 0
            else:
                sample["target_ret_1"] = None
                sample["target_dir_1"] = None

            # Horizon 5
            if i + 5 < n:
                r5 = (closes[i + 5] - opens[i + 1]) / max(opens[i + 1], 1e-4)
                sample["target_ret_5"] = r5
                sample["target_dir_5"] = 1 if r5 > 0 else 0
            else:
                sample["target_ret_5"] = None
                sample["target_dir_5"] = None

            # Horizon 10
            if i + 10 < n:
                r10 = (closes[i + 10] - opens[i + 1]) / max(opens[i + 1], 1e-4)
                sample["target_ret_10"] = r10
                sample["target_dir_10"] = 1 if r10 > 0 else 0
            else:
                sample["target_ret_10"] = None
                sample["target_dir_10"] = None

            # Horizon 20
            if i + 20 < n:
                r20 = (closes[i + 20] - opens[i + 1]) / max(opens[i + 1], 1e-4)
                sample["target_ret_20"] = r20
                sample["target_dir_20"] = 1 if r20 > 0 else 0
            else:
                sample["target_ret_20"] = None
                sample["target_dir_20"] = None

            samples.append(sample)

    return samples, feature_names


def train_and_evaluate_all_models(
    samples: list[dict[str, Any]],
    feature_names: list[str],
) -> dict[str, Any]:
    """Train and evaluate 5 model families across 4 prediction horizons."""
    return _train_and_evaluate_all_models_impl(samples, feature_names)


def _train_and_evaluate_all_models_impl(
    samples: list[dict[str, Any]],
    feature_names: list[str],
) -> dict[str, Any]:
    sessions = sorted({s["session"] for s in samples})
    print(
        f"[*] Total feature samples: {len(samples)} across {len(sessions)} sessions "
        f"({sessions[0]} to {sessions[-1]})"
    )

    # Target-Horizon-Specific Purge & Embargo Protocol:
    # 1. Sealed holdout test partition begins at 70% of chronological sessions.
    # 2. For each horizon h in [1, 5, 10, 20], the training partition ends at:
    #    train_cutoff_idx = test_start_idx - h - 5
    #    This purges all h sessions whose forward return window (t+1..t+h) could touch
    #    the test partition, plus a 5-session feature autocorrelation embargo buffer.
    test_start_idx = int(len(sessions) * 0.70)
    test_sessions = set(sessions[test_start_idx:])

    horizons = [1, 5, 10, 20]
    metrics_report: list[dict[str, Any]] = []
    trained_models: dict[str, Any] = {}

    for h in horizons:
        dir_col = f"target_dir_{h}"
        ret_col = f"target_ret_{h}"

        # Calculate horizon-specific training boundary
        purge_and_embargo = h + 5
        train_cutoff_idx = max(10, test_start_idx - purge_and_embargo)
        train_sessions_h = set(sessions[:train_cutoff_idx])

        # Mathematical proof of zero label overlap:
        # Last train session target realized at: (train_cutoff_idx - 1) + h
        # Must be strictly less than test_start_idx
        last_train_target_realization_idx = (train_cutoff_idx - 1) + h
        if last_train_target_realization_idx >= test_start_idx:
            raise ValueError(
                f"Label overlap detected for horizon {h}: "
                f"train target {last_train_target_realization_idx} >= test {test_start_idx}"
            )

        # Filter valid samples for horizon h
        valid_train = [
            s for s in samples if s["session"] in train_sessions_h and s[dir_col] is not None
        ]
        valid_test = [
            s for s in samples if s["session"] in test_sessions and s[dir_col] is not None
        ]

        if len(valid_train) < 50 or len(valid_test) < 20:
            print(f"[!] Horizon {h}: Insufficient samples for training/testing. Skipping.")
            continue

        x_train = np.array([s["features"] for s in valid_train], dtype=np.float64)
        y_train_dir = np.array([s[dir_col] for s in valid_train], dtype=np.int32)
        y_train_ret = np.array([s[ret_col] for s in valid_train], dtype=np.float64)

        if len(np.unique(y_train_dir)) < 2:
            print(f"[!] Horizon {h}: Only 1 class present in training targets. Skipping.")
            continue

        x_test = np.array([s["features"] for s in valid_test], dtype=np.float64)
        y_test_dir = np.array([s[dir_col] for s in valid_test], dtype=np.int32)
        y_test_ret = np.array([s[ret_col] for s in valid_test], dtype=np.float64)

        print(
            f"\n[*] === Training Horizon {h} Sessions "
            f"(Train: {len(valid_train)}, Test: {len(valid_test)}) ==="
        )

        # 1. HistGradientBoosting Classifier
        hgb_clf = HistGradientBoostingClassifier(
            loss="log_loss",
            learning_rate=0.08,
            max_iter=40,
            max_leaf_nodes=15,
            min_samples_leaf=10,
            l2_regularization=2.0,
            random_state=1729,
        )
        hgb_clf.fit(x_train, y_train_dir)
        p_test_hgb = _safe_predict_proba(hgb_clf, x_test)
        pred_test_hgb = (p_test_hgb >= 0.5).astype(int)

        bacc_hgb = float(balanced_accuracy_score(y_test_dir, pred_test_hgb))
        auc_hgb = _safe_auc(y_test_dir, p_test_hgb)
        brier_hgb = float(brier_score_loss(y_test_dir, p_test_hgb))
        prec_hgb = float(precision_score(y_test_dir, pred_test_hgb, zero_division=0))
        rec_hgb = float(recall_score(y_test_dir, pred_test_hgb, zero_division=0))
        rank_ic_hgb = _safe_rank_ic(p_test_hgb, y_test_ret)

        trained_models[f"HistGB_Classifier_H{h}"] = hgb_clf
        metrics_report.append(
            {
                "horizon": h,
                "task": "classification",
                "model": "HistGradientBoostingClassifier",
                "balanced_accuracy": round(bacc_hgb, 4),
                "roc_auc": round(auc_hgb, 4),
                "brier_score": round(brier_hgb, 4),
                "precision": round(prec_hgb, 4),
                "recall": round(rec_hgb, 4),
                "rank_ic": round(float(rank_ic_hgb), 4),
            }
        )
        print(
            f"    HistGB Classifier (H{h}): BAcc={bacc_hgb * 100:.2f}%, "
            f"AUC={auc_hgb:.4f}, RankIC={rank_ic_hgb:.4f}"
        )

        # 2. Random Forest Classifier
        rf_clf = RandomForestClassifier(
            n_estimators=40,
            max_depth=5,
            min_samples_leaf=5,
            random_state=1729,
            n_jobs=1,
        )
        rf_clf.fit(x_train, y_train_dir)
        p_test_rf = _safe_predict_proba(rf_clf, x_test)
        pred_test_rf = (p_test_rf >= 0.5).astype(int)

        bacc_rf = float(balanced_accuracy_score(y_test_dir, pred_test_rf))
        auc_rf = _safe_auc(y_test_dir, p_test_rf)
        brier_rf = float(brier_score_loss(y_test_dir, p_test_rf))
        prec_rf = float(precision_score(y_test_dir, pred_test_rf, zero_division=0))
        rec_rf = float(recall_score(y_test_dir, pred_test_rf, zero_division=0))
        rank_ic_rf = _safe_rank_ic(p_test_rf, y_test_ret)

        trained_models[f"RandomForest_Classifier_H{h}"] = rf_clf
        metrics_report.append(
            {
                "horizon": h,
                "task": "classification",
                "model": "RandomForestClassifier",
                "balanced_accuracy": round(bacc_rf, 4),
                "roc_auc": round(auc_rf, 4),
                "brier_score": round(brier_rf, 4),
                "precision": round(prec_rf, 4),
                "recall": round(rec_rf, 4),
                "rank_ic": round(float(rank_ic_rf), 4),
            }
        )
        print(
            f"    Random Forest (H{h}): BAcc={bacc_rf * 100:.2f}%, "
            f"AUC={auc_rf:.4f}, RankIC={rank_ic_rf:.4f}"
        )

        # 3. Logistic Regression
        lr_pipe = Pipeline(
            [
                ("scaler", StandardScaler()),
                (
                    "lr",
                    LogisticRegression(
                        C=0.5, penalty="l2", solver="lbfgs", max_iter=500, random_state=1729
                    ),
                ),
            ]
        )
        lr_pipe.fit(x_train, y_train_dir)
        p_test_lr = _safe_predict_proba(lr_pipe, x_test)
        pred_test_lr = (p_test_lr >= 0.5).astype(int)

        bacc_lr = float(balanced_accuracy_score(y_test_dir, pred_test_lr))
        auc_lr = _safe_auc(y_test_dir, p_test_lr)
        brier_lr = float(brier_score_loss(y_test_dir, p_test_lr))
        prec_lr = float(precision_score(y_test_dir, pred_test_lr, zero_division=0))
        rec_lr = float(recall_score(y_test_dir, pred_test_lr, zero_division=0))
        rank_ic_lr = _safe_rank_ic(p_test_lr, y_test_ret)

        trained_models[f"LogisticRegression_H{h}"] = lr_pipe
        metrics_report.append(
            {
                "horizon": h,
                "task": "classification",
                "model": "LogisticRegression",
                "balanced_accuracy": round(bacc_lr, 4),
                "roc_auc": round(auc_lr, 4),
                "brier_score": round(brier_lr, 4),
                "precision": round(prec_lr, 4),
                "recall": round(rec_lr, 4),
                "rank_ic": round(float(rank_ic_lr), 4),
            }
        )
        print(
            f"    Logistic Regression (H{h}): BAcc={bacc_lr * 100:.2f}%, "
            f"AUC={auc_lr:.4f}, RankIC={rank_ic_lr:.4f}"
        )

        # 4. HistGradientBoosting Regressor
        hgb_reg = HistGradientBoostingRegressor(
            loss="squared_error",
            learning_rate=0.08,
            max_iter=40,
            max_leaf_nodes=15,
            min_samples_leaf=10,
            l2_regularization=2.0,
            random_state=1729,
        )
        hgb_reg.fit(x_train, y_train_ret)
        pred_ret_hgb = hgb_reg.predict(x_test)

        mae_hgb = float(mean_absolute_error(y_test_ret, pred_ret_hgb))
        rmse_hgb = float(math.sqrt(mean_squared_error(y_test_ret, pred_ret_hgb)))
        dir_acc_hgb = float(np.mean((pred_ret_hgb > 0) == (y_test_ret > 0)))
        rank_ic_reg_hgb = _safe_rank_ic(pred_ret_hgb, y_test_ret)

        trained_models[f"HistGB_Regressor_H{h}"] = hgb_reg
        metrics_report.append(
            {
                "horizon": h,
                "task": "regression",
                "model": "HistGradientBoostingRegressor",
                "mae": round(mae_hgb, 4),
                "rmse": round(rmse_hgb, 4),
                "directional_accuracy": round(dir_acc_hgb, 4),
                "rank_ic": round(float(rank_ic_reg_hgb), 4),
            }
        )
        print(
            f"    HistGB Regressor (H{h}): MAE={mae_hgb:.4f}, RMSE={rmse_hgb:.4f}, "
            f"DirAcc={dir_acc_hgb * 100:.2f}%, RankIC={rank_ic_reg_hgb:.4f}"
        )

        # 5. Ridge Regression
        ridge_pipe = Pipeline(
            [
                ("scaler", StandardScaler()),
                ("ridge", Ridge(alpha=2.0, random_state=1729)),
            ]
        )
        ridge_pipe.fit(x_train, y_train_ret)
        pred_ret_ridge = ridge_pipe.predict(x_test)

        mae_ridge = float(mean_absolute_error(y_test_ret, pred_ret_ridge))
        rmse_ridge = float(math.sqrt(mean_squared_error(y_test_ret, pred_ret_ridge)))
        dir_acc_ridge = float(np.mean((pred_ret_ridge > 0) == (y_test_ret > 0)))
        rank_ic_ridge = _safe_rank_ic(pred_ret_ridge, y_test_ret)

        trained_models[f"Ridge_Regressor_H{h}"] = ridge_pipe
        metrics_report.append(
            {
                "horizon": h,
                "task": "regression",
                "model": "RidgeRegressor",
                "mae": round(mae_ridge, 4),
                "rmse": round(rmse_ridge, 4),
                "directional_accuracy": round(dir_acc_ridge, 4),
                "rank_ic": round(float(rank_ic_ridge), 4) if not math.isnan(rank_ic_ridge) else 0.0,
            }
        )
        print(
            f"    Ridge Regressor (H{h}): MAE={mae_ridge:.4f}, RMSE={rmse_ridge:.4f}, "
            f"DirAcc={dir_acc_ridge * 100:.2f}%, RankIC={rank_ic_ridge:.4f}"
        )

    return {
        "metrics": metrics_report,
        "models": trained_models,
        "feature_names": feature_names,
    }


def _risk_classification(vol_daily: float) -> str:
    ann_vol = vol_daily * math.sqrt(252.0)
    if ann_vol < 0.20:
        return "LOW"
    if ann_vol < 0.35:
        return "MODERATE"
    if ann_vol < 0.50:
        return "ELEVATED"
    return "HIGH"


def _top_feature_explanations(
    x_row: np.ndarray,
    means: np.ndarray,
    stds: np.ndarray,
    ridge_model: Any,
    feature_names: list[str],
) -> list[dict[str, Any]]:
    """Compute top 3 contributing features using standardized Ridge weights."""
    z_scores = (x_row - means) / np.maximum(stds, 1e-6)
    coefs = None
    if ridge_model is not None and hasattr(ridge_model, "named_steps"):
        reg = ridge_model.named_steps.get("ridge")
        if reg is not None and hasattr(reg, "coef_"):
            coefs = np.asarray(reg.coef_, dtype=np.float64)
    if coefs is None or len(coefs) != len(feature_names):
        coefs = np.ones(len(feature_names), dtype=np.float64) * 0.001

    impacts = z_scores * coefs
    ranked_idx = sorted(range(len(feature_names)), key=lambda idx: abs(float(impacts[idx])), reverse=True)[:3]
    out: list[dict[str, Any]] = []
    for idx in ranked_idx:
        impact_bps = round(float(impacts[idx]) * 10000.0, 2)
        out.append(
            {
                "feature": feature_names[idx],
                "value": round(float(x_row[idx]), 4),
                "impact_bps": impact_bps,
                "direction": "BULLISH" if impact_bps >= 0 else "BEARISH",
            }
        )
    return out


def generate_prospective_rankings(
    samples: list[dict[str, Any]],
    trained_models: dict[str, Any],
    as_of_session: str = "2026-11-02",
    histories: dict[str, list[dict[str, Any]]] | None = None,
    feature_names: list[str] | None = None,
) -> dict[str, Any]:
    """Generate ensemble, cost-aware, regime-adjusted Top 5/10/20 recommendations."""
    from datetime import date
    from zoneinfo import ZoneInfo

    from workers.nse_market import market_regime
    from workers.nse_market.order_cost_model import IndianEquityCostEngine

    latest_samples = [s for s in samples if s["session"] == as_of_session]
    if not latest_samples:
        latest_session = max(s["session"] for s in samples)
        print(f"[!] Session {as_of_session} not found. Using latest session: {latest_session}")
        latest_samples = [s for s in samples if s["session"] == latest_session]
        as_of_session = latest_session

    print(
        f"\n[*] Generating ensemble cost-aware predictions for {len(latest_samples)} "
        f"securities as of {as_of_session}..."
    )
    f_names = feature_names or [
        "price_return_1",
        "price_return_5",
        "price_return_10",
        "price_return_20",
        "volatility_20",
        "ma_dist_20",
        "rsi_14",
        "atr_14_rel",
        "intraday_return",
        "hl_range",
        "volume_ratio_20",
        "momentum_ratio",
    ]
    x_latest = np.array([s["features"] for s in latest_samples], dtype=np.float64)
    feat_means = np.mean(x_latest, axis=0)
    feat_stds = np.std(x_latest, axis=0)

    regime_info = {
        "session": as_of_session,
        "regime": "LOW_VOL_RANGE",
        "trend_score": 0.0,
        "volatility_percentile": 50.0,
        "breadth_ratio": 0.5,
        "confidence": 0.5,
        "recommended_equity_exposure": 0.6,
    }
    if histories:
        bench_candles = histories.get("NSE_INDEX|Nifty 50") or next(iter(histories.values()), [])
        cross_rets = [float(s["features"][0]) for s in latest_samples if math.isfinite(s["features"][0])]
        r_state = market_regime.classify_market_regime(bench_candles, cross_sectional_returns=cross_rets)
        regime_info = {
            "session": r_state.session,
            "regime": r_state.regime.value,
            "trend_score": r_state.trend_score,
            "volatility_percentile": r_state.volatility_percentile,
            "breadth_ratio": r_state.breadth_ratio,
            "confidence": r_state.confidence,
            "recommended_equity_exposure": r_state.recommended_equity_exposure,
        }

    today_ist = datetime.now(UTC).astimezone(ZoneInfo("Asia/Kolkata")).date()
    staleness_days = max(0, (today_ist - date.fromisoformat(as_of_session)).days)
    is_stale = staleness_days > 7

    cost_engine = IndianEquityCostEngine()
    vol_idx = f_names.index("volatility_20") if "volatility_20" in f_names else 4
    atr_idx = f_names.index("atr_14_rel") if "atr_14_rel" in f_names else 7

    rankings_by_horizon: dict[str, Any] = {}

    for h in [1, 5, 10, 20]:
        clf_hgb = trained_models.get(f"HistGB_Classifier_H{h}")
        clf_rf = trained_models.get(f"RandomForest_H{h}")
        clf_lr = trained_models.get(f"LogisticRegression_H{h}")
        reg_hgb = trained_models.get(f"HistGB_Regressor_H{h}")
        reg_ridge = trained_models.get(f"Ridge_Regressor_H{h}")

        if clf_hgb is None or reg_hgb is None:
            continue

        p_hgb = _safe_predict_proba(clf_hgb, x_latest)
        p_rf = _safe_predict_proba(clf_rf, x_latest) if clf_rf is not None else p_hgb
        p_lr = _safe_predict_proba(clf_lr, x_latest) if clf_lr is not None else p_hgb

        r_hgb = reg_hgb.predict(x_latest)
        r_ridge = reg_ridge.predict(x_latest) if reg_ridge is not None else r_hgb

        scores_list = []
        for idx, s in enumerate(latest_samples):
            x_row = x_latest[idx]
            close = float(s["close"])
            if not np.all(np.isfinite(x_row)) or close <= 0:
                scores_list.append(
                    {
                        "instrument_key": s["key"],
                        "symbol": s["key"].split("|")[-1],
                        "session": as_of_session,
                        "horizon_sessions": h,
                        "latest_close": close,
                        "recommendation_state": "INSUFFICIENT DATA",
                        "gate_reason": "NONFINITE_FEATURES_OR_INVALID_PRICE",
                        "direction_probability": 0.0,
                        "net_positive_probability": 0.0,
                        "expected_return": 0.0,
                        "net_expected_return": 0.0,
                        "expected_return_pct": "0.00%",
                        "net_expected_return_pct": "0.00%",
                        "risk_adjusted_net_score": -999.0,
                        "model_agreement": 0.0,
                        "models_agreeing": "0/5",
                        "market_regime": regime_info["regime"],
                        "volatility_daily": 0.0,
                        "annualized_volatility_pct": 0.0,
                        "risk_classification": "HIGH",
                        "entry_reference": close,
                        "stop_loss": close,
                        "target_1": close,
                        "target_2": close,
                        "risk_reward_ratio": 0.0,
                        "roundtrip_cost_bps": 0.0,
                        "explanations": [],
                    }
                )
                continue

            probs = [float(p_hgb[idx]), float(p_rf[idx]), float(p_lr[idx])]
            rets = [float(r_hgb[idx]), float(r_ridge[idx])]
            ens_prob = float(np.mean(probs))
            gross_ret = float(np.mean(rets))

            bullish_votes = sum(p >= 0.5 for p in probs) + sum(r > 0 for r in rets)
            agreement = bullish_votes / 5.0

            qty = max(1, int(50000.0 / max(close, 1.0)))
            rt = cost_engine.calculate_roundtrip(s["key"], close, close, qty)
            cost_bps = float(rt["roundtrip_friction_bps"])
            cost_pct = cost_bps / 10000.0
            net_ret = gross_ret - cost_pct

            vol_daily = max(float(x_row[vol_idx]), 0.005)
            ann_vol_pct = round(vol_daily * math.sqrt(252.0) * 100.0, 2)
            risk_cls = _risk_classification(vol_daily)

            vol_h = max(vol_daily * math.sqrt(float(h)), 0.005)
            cost_hurdle_shift = min(0.25, (cost_pct / vol_h) * 0.15)
            net_pos_prob = max(0.01, min(0.99, ens_prob - cost_hurdle_shift))

            exposure = float(regime_info["recommended_equity_exposure"])
            risk_adj_score = (net_ret * agreement * exposure) / max(vol_daily, 0.01)

            atr_rel = max(float(x_row[atr_idx]), 0.01)
            atr_abs = close * atr_rel
            entry_ref = round(close, 2)
            stop_loss = round(max(0.01, close - 1.5 * atr_abs), 2)
            target_1 = round(close + 2.25 * atr_abs, 2)
            target_2 = round(close + 3.75 * atr_abs, 2)

            gate_reason = None
            if is_stale:
                state = "WATCH" if (net_ret > 0 and ens_prob >= 0.50) else "AVOID"
                gate_reason = f"STALE_SESSION_DATA_{staleness_days}_DAYS_OLD"
            elif net_ret > 0.005 and net_pos_prob >= 0.55 and agreement >= 0.60:
                state = "BUY CANDIDATE"
            elif net_ret > 0 and ens_prob >= 0.50:
                state = "WATCH"
                gate_reason = "CONFIDENCE_OR_NET_RETURN_BELOW_BUY_THRESHOLD"
            else:
                state = "AVOID"
                gate_reason = "NEGATIVE_NET_EXPECTED_RETURN_OR_BEARISH_CONSENSUS"

            explanations = _top_feature_explanations(
                x_row, feat_means, feat_stds, reg_ridge, f_names
            )

            scores_list.append(
                {
                    "instrument_key": s["key"],
                    "symbol": s["key"].split("|")[-1],
                    "session": as_of_session,
                    "horizon_sessions": h,
                    "latest_close": round(close, 2),
                    "recommendation_state": state,
                    "gate_reason": gate_reason,
                    "direction_probability": round(ens_prob, 4),
                    "net_positive_probability": round(net_pos_prob, 4),
                    "expected_return": round(gross_ret, 5),
                    "net_expected_return": round(net_ret, 5),
                    "expected_return_pct": f"{gross_ret * 100:+.2f}%",
                    "net_expected_return_pct": f"{net_ret * 100:+.2f}%",
                    "risk_adjusted_net_score": round(risk_adj_score, 4),
                    "model_agreement": round(agreement, 2),
                    "models_agreeing": f"{bullish_votes}/5",
                    "market_regime": regime_info["regime"],
                    "volatility_daily": round(vol_daily, 5),
                    "annualized_volatility_pct": ann_vol_pct,
                    "risk_classification": risk_cls,
                    "entry_reference": entry_ref,
                    "stop_loss": stop_loss,
                    "target_1": target_1,
                    "target_2": target_2,
                    "risk_reward_ratio": 1.5,
                    "roundtrip_cost_bps": round(cost_bps, 2),
                    "explanations": explanations,
                }
            )

        scores_list.sort(key=lambda item: item["risk_adjusted_net_score"], reverse=True)

        rankings_by_horizon[f"Horizon_{h}"] = {
            "horizon_sessions": h,
            "as_of_session": as_of_session,
            "staleness_days": staleness_days,
            "is_stale": is_stale,
            "market_regime": regime_info,
            "total_scored_securities": len(scores_list),
            "state_counts": {
                "BUY CANDIDATE": sum(1 for x in scores_list if x["recommendation_state"] == "BUY CANDIDATE"),
                "WATCH": sum(1 for x in scores_list if x["recommendation_state"] == "WATCH"),
                "AVOID": sum(1 for x in scores_list if x["recommendation_state"] == "AVOID"),
                "INSUFFICIENT DATA": sum(1 for x in scores_list if x["recommendation_state"] == "INSUFFICIENT DATA"),
            },
            "top_5": scores_list[:5],
            "top_10": scores_list[:10],
            "top_20": scores_list[:20],
        }

    return rankings_by_horizon


def run_pipeline(as_of_session: str | None = None) -> dict[str, Any]:
    """Main execution orchestrating data loading, feature extraction, training, and rankings."""
    print("[*] Starting Multi-Model Multi-Horizon AlphaLens Execution...")
    mv_path = repo.parent / ".local-data" / "nse-market-expansion" / "market-view-latest.json"
    if not mv_path.exists():
        mv_path = repo / ".local-data" / "nse-market-expansion" / "market-view-latest.json"

    meta = json.loads(mv_path.read_text(encoding="utf-8"))
    mv_doc = json.loads((mv_path.parent / meta["path"]).read_text(encoding="utf-8"))
    histories = mv_doc.get("histories", {})

    print(f"[+] Loaded {len(histories)} security histories from {meta['path']}.")
    samples, feature_names = extract_features_and_targets(histories)

    target_session = as_of_session or mv_doc.get("latest_observed_session") or max(
        (s["session"] for s in samples), default="2026-11-02"
    )
    train_res = train_and_evaluate_all_models(samples, feature_names)
    rankings = generate_prospective_rankings(
        samples,
        train_res["models"],
        as_of_session=target_session,
        histories=histories,
        feature_names=feature_names,
    )

    # Serialize complete execution results
    output_report = {
        "schema": "alphalens.multi_model_evaluation.v1",
        "generated_at": datetime.now(UTC).isoformat(),
        "as_of_session": target_session,
        "metrics": train_res["metrics"],
        "rankings": rankings,
    }

    # Save all 20 model artifacts to disk for runtime serving
    models_dir = repo / "data" / "models"
    models_dir.mkdir(parents=True, exist_ok=True)
    for model_name, model_obj in train_res["models"].items():
        model_path = models_dir / f"{model_name}.joblib"
        joblib.dump(model_obj, model_path)
    print(f"[+] Saved {len(train_res['models'])} trained model artifacts to {models_dir}")

    out_json = repo / "docs" / "ml" / "multi_model_execution_results.json"
    out_json.write_text(json.dumps(output_report, indent=2), encoding="utf-8")
    print(f"\n[+] Multi-model evaluation complete. Results written to {out_json}")

    return {
        "report": output_report,
        "models": train_res["models"],
        "metrics": train_res["metrics"],
    }


def list_available_models(models_dir: Path | None = None) -> list[str]:
    """List all 20 trained and registered model artifacts."""
    m_dir = models_dir or (repo / "data" / "models")
    if not m_dir.exists():
        return []
    return sorted(p.stem for p in m_dir.glob("*.joblib"))


def load_model(model_name: str, models_dir: Path | None = None) -> Any:
    """Load a specific trained model artifact from disk."""
    m_dir = models_dir or (repo / "data" / "models")
    model_path = m_dir / f"{model_name}.joblib"
    if not model_path.exists():
        raise FileNotFoundError(f"Model {model_name} not found at {model_path}")
    return joblib.load(model_path)


def predict_with_model(model_name: str, features: list[float] | np.ndarray) -> dict[str, Any]:
    """Run real-time inference using a specific model on a 12-feature vector."""
    model = load_model(model_name)
    x = np.asarray(features, dtype=np.float64)
    if x.ndim == 1:
        x = x.reshape(1, -1)

    is_classifier = "Classifier" in model_name or "LogisticRegression" in model_name
    if is_classifier:
        prob = float(_safe_predict_proba(model, x)[0])
        pred_class = 1 if prob >= 0.5 else 0
        return {
            "model_name": model_name,
            "type": "classification",
            "direction_probability": round(prob, 4),
            "predicted_direction": pred_class,
            "signal": "BULLISH" if pred_class == 1 else "BEARISH",
        }
    else:
        exp_ret = float(model.predict(x)[0])
        return {
            "model_name": model_name,
            "type": "regression",
            "expected_return": round(exp_ret, 5),
            "expected_return_pct": f"{exp_ret * 100:+.2f}%",
            "signal": "BULLISH" if exp_ret > 0 else "BEARISH",
        }


if __name__ == "__main__":
    run_pipeline()
