# AlphaLens — Ensemble & Model Agreement Research Report

**Evaluation Date:** 2026-12-08  
**Ensemble Definition:** Equal-weight mean of the 3 directional classifiers (`HistGradientBoostingClassifier`, `RandomForestClassifier`, `LogisticRegression`) paired with `RidgeRegressor` & `HistGradientBoostingRegressor` expected return estimates and `IndianEquityCostEngine` transaction cost deduction.

---

## 1. Ensemble vs Individual Classifier Performance (OOS)

| Horizon | N Test | Best Single AUC | Ensemble AUC | Best Single Brier | Ensemble Brier | Ensemble BAcc | Ensemble Rank IC |
|---|---:|---:|---:|---:|---:|---:|---:|
| H=1 | 13,128 | 0.5129 (LR) | 0.5120 | 0.2408 (RF) | **0.2406** | 0.4995 | 0.0178 |
| H=5 | 11,128 | 0.5647 (HistGB) | 0.5600 | 0.2439 (HistGB) | 0.2442 | 0.5204 | 0.1130 |
| H=10 | 8,628 | 0.5502 (RF) | 0.5385 | 0.2538 (RF) | 0.2550 | 0.5115 | 0.0662 |
| H=20 | 3,666 | 0.4901 (RF) | 0.4550 | 0.2617 (RF) | 0.2625 | 0.5065 | -0.1003 |

---

## 2. Pairwise Classifier Probability Correlations

| Horizon | Corr(HistGB, RF) | Corr(HistGB, LR) | Corr(RF, LR) | Interpretation |
|---|---:|---:|---:|---|
| H=1 | 0.8360 | 0.6060 | 0.6393 | Moderate diversity between trees & linear model |
| H=5 | 0.8883 | 0.5969 | 0.6471 | Tree models strongly aligned; LR adds linear regularization |
| H=10 | 0.8439 | 0.2924 | 0.3567 | Linear vs tree divergence grows at 10-day horizon |
| H=20 | 0.7331 | 0.1763 | 0.1799 | Low correlation due to regime/sample-size instability |

---

## 3. Prospective Decision Distribution (`2026-12-04`, `497` Eligible Securities)

| Horizon | Market Regime | BUY CANDIDATE | WATCH | AVOID | INSUFFICIENT DATA |
|---|---|---:|---:|---:|---:|
| H=1 | `HIGH_VOL_CHOPPY` | 0 | 0 | 497 | 0 |
| H=5 | `HIGH_VOL_CHOPPY` | 0 | 4 | 493 | 0 |
| H=10 | `HIGH_VOL_CHOPPY` | 3 | 3 | 491 | 0 |
| H=20 | `HIGH_VOL_CHOPPY` | 3 | 7 | 487 | 0 |

**Interpretation:** In a `HIGH_VOL_CHOPPY` market regime (`breadth_ratio = 0.3903`, `volatility_percentile = 100.0`, `recommended_equity_exposure = 0.3`), the risk-aware ensemble appropriately suppresses `BUY CANDIDATE` signals at short horizons (`H=1, H=5`) rather than forcing recommendations.
