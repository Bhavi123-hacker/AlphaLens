# AlphaLens — Explainable AI (XAI) Research Report

**Report Date:** 2026-12-09 (17:29 IST)  
**Scope:** Isolated diagnostic & XAI analysis across all `20` existing `.joblib` models (`5` architectures × `4` horizons) and matured forward predictions (`2026-12-07` → `2026-12-08`). Existing model artifacts, weights, thresholds, and `601` quarantined legacy outcomes were preserved untouched.

---

## 1. Executive Summary

- **20 / 20 Models Explained:** Every `HistGradientBoosting`, `RandomForest`, `LogisticRegression`, and `Ridge` model across `H=1, 5, 10, 20` is explained independently alongside the ensemble summary in `workers/nse_market/xai_failure_engine.py` and `docs/ml/xai_failure_analysis/latest.json`.
- **Runtime Method Disclosure:** `shap` is not installed in the local Python 3.12 runtime; therefore, `Ridge_Regressor` and `LogisticRegression` use **exact standardized linear attribution** (`coef_j * z_j`), while `HistGB` and `RandomForest` use **point-in-time cross-sectional median baseline occlusion** (`f(x) - f(x_{-j=median})`) paired with OOS permutation importance (`aiml_research_metrics_2026-12-08.json`).
- **Matured Forward Outcomes (`H=1`, `2026-12-07` → `2026-12-08`):** `15` evaluated Top-15 research candidates (`5` `CORRECT_PROFITABLE`, `9` `INCORRECT_DIRECTION`, `1` `CORRECT_DIR_POOR_NET`); `H=5, 10, 20` remain `PENDING` (`15` each) and are never labeled as failures before maturity.

---

## 2. Dashboard & API Integration

- **Backend Endpoint:** `GET /api/v1/nse-market/xai-failure-analysis` (`200 OK`).
- **Frontend Section:** `XaiFailureAnalysis.tsx` mounted in `NseMarket.tsx` displaying global permutation importance, 20-model OOS metrics, failure-pattern table with 95% Wilson CIs and minimum sample-size flags (`n < 5`), and losing-prediction hypothesis diagnoses.
