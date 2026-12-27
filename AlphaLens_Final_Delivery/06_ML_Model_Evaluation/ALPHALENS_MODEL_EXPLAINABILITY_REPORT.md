# AlphaLens — 20-Model Explainability Report

**Report Date:** 2026-12-09 (17:29 IST)  
**Models Covered:** `5` architectures (`HistGB_Classifier`, `RandomForest_Classifier`, `LogisticRegression`, `HistGB_Regressor`, `Ridge_Regressor`) × `4` horizons (`H=1, 5, 10, 20`) = **`20` models**.

---

## 1. Per-Model Explanation Methods & Limitations

| Model Family | Horizons | Local Explanation Method | Output Unit | Known Limitation |
|---|---|---|---|---|
| `Ridge_Regressor` | `H=1,5,10,20` | Exact Standardized Linear Attribution (`w_j * z_j`) | Expected Return | Linear additivity misses non-linear threshold interactions. |
| `LogisticRegression` | `H=1,5,10,20` | Exact Standardized Linear Attribution (`w_j * z_j`) | Log-Odds | Assumes monotonic linear log-odds per feature. |
| `HistGB_Classifier` | `H=1,5,10,20` | Cross-Sectional Median Baseline Occlusion | Probability | Single-feature occlusion omits higher-order interaction terms (`shap` not installed). |
| `RandomForest_Classifier` | `H=1,5,10,20` | Cross-Sectional Median Baseline Occlusion | Probability | Single-feature occlusion omits correlated tree-split interactions. |
| `HistGB_Regressor` | `H=1,5,10,20` | Cross-Sectional Median Baseline Occlusion | Expected Return | Same as above; paired with OOS permutation importance. |

---

## 2. Ensemble & Disagreement Tracking

For every candidate and horizon, `explain_horizon_ensemble()` records:
- `mean_direction_probability` and `classifier_prob_std` across the 3 classifiers.
- `mean_expected_return` across the 2 regressors.
- `bullish_votes / total_models` and `model_disagreement` (`0.0` = unanimous, `0.4`–`0.5` = split).
- Top-5 averaged probability attributions across the ensemble.
