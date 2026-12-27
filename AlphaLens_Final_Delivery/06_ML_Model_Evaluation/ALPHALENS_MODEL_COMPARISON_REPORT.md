# AlphaLens — Multi-Model & Multi-Horizon Comparison Report

**Evaluation Date:** 2026-12-08  
**Dataset:** `46,877` point-in-time samples across `100` NSE trading sessions (`2026-07-06` to `2026-12-07`), `12` zero-leakage technical/volatility features.  
**Chronological Split:** Strict `70% / 30%` chronological split (`test_start_session = 2026-10-14`, `30` test sessions) with `h + 5` session purge/embargo per horizon.  
**Metrics Artifact:** `AlphaLens_Final_Delivery/06_ML_Model_Evaluation/aiml_research_metrics_2026-12-08.json`

---

## 1. Classification Models Out-of-Sample Comparison (12 Models = 3 Families × 4 Horizons)

| Horizon | Model | N Test | Accuracy | Balanced Acc | Precision | Recall | F1 | ROC-AUC | Brier | Rank IC |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| H=1 | HistGradientBoostingClassifier | 13,128 | 0.5983 | 0.5006 | 0.4667 | 0.0053 | 0.0105 | 0.5087 | 0.2409 | 0.0137 |
| H=1 | RandomForestClassifier | 13,128 | 0.5986 | 0.5000 | 0.4286 | 0.0006 | 0.0011 | 0.5080 | 0.2408 | 0.0041 |
| H=1 | LogisticRegression | 13,128 | 0.5961 | 0.4990 | 0.3455 | 0.0072 | 0.0141 | **0.5129** | 0.2411 | **0.0283** |
| H=5 | HistGradientBoostingClassifier | 11,128 | 0.5664 | 0.5242 | 0.5327 | 0.1589 | 0.2448 | **0.5647** | **0.2439** | **0.1229** |
| H=5 | RandomForestClassifier | 11,128 | 0.5687 | **0.5262** | **0.5424** | 0.1585 | **0.2453** | 0.5608 | 0.2440 | 0.1094 |
| H=5 | LogisticRegression | 11,128 | 0.5583 | 0.5068 | 0.5051 | 0.0610 | 0.1088 | 0.5365 | 0.2469 | 0.0700 |
| H=10 | HistGradientBoostingClassifier | 8,628 | **0.5211** | **0.5196** | 0.6110 | 0.1063 | **0.1811** | 0.5481 | 0.2544 | 0.0797 |
| H=10 | RandomForestClassifier | 8,628 | 0.5204 | 0.5188 | **0.6356** | 0.0872 | 0.1534 | **0.5502** | **0.2538** | **0.0805** |
| H=10 | LogisticRegression | 8,628 | 0.4998 | 0.4980 | 0.4536 | 0.0205 | 0.0392 | 0.4866 | 0.2594 | -0.0134 |
| H=20 | HistGradientBoostingClassifier | 3,666 | **0.4986** | **0.5087** | 0.5648 | 0.0906 | **0.1561** | 0.4760 | 0.2638 | -0.0600 |
| H=20 | RandomForestClassifier | 3,666 | 0.4973 | 0.5086 | **0.6604** | 0.0373 | 0.0706 | **0.4901** | **0.2617** | -0.0243 |
| H=20 | LogisticRegression | 3,666 | 0.4902 | 0.5019 | 0.6053 | 0.0123 | 0.0240 | 0.3868 | 0.2647 | -0.2200 |

---

## 2. Regression Models Out-of-Sample Comparison (8 Models = 2 Families × 4 Horizons)

| Horizon | Model | N Test | MAE | RMSE | R² | Directional Acc | Rank IC |
|---|---|---:|---:|---:|---:|---:|---:|
| H=1 | RidgeRegressor | 13,128 | **0.019568** | **0.027644** | -0.0041 | 0.5822 | **0.0571** |
| H=1 | HistGradientBoostingRegressor | 13,128 | 0.019614 | 0.027669 | -0.0059 | **0.5874** | 0.0275 |
| H=5 | RidgeRegressor | 11,128 | **0.051420** | **0.071447** | **0.0088** | **0.5551** | **0.1004** |
| H=5 | HistGradientBoostingRegressor | 11,128 | 0.051654 | 0.071629 | 0.0038 | 0.5477 | 0.0859 |
| H=10 | RidgeRegressor | 8,628 | **0.070009** | **0.095015** | -0.0056 | **0.5166** | **0.0654** |
| H=10 | HistGradientBoostingRegressor | 8,628 | 0.070142 | 0.095442 | -0.0147 | 0.5043 | 0.0129 |
| H=20 | RidgeRegressor | 3,666 | **0.100368** | **0.132227** | -0.0185 | 0.4184 | -0.1756 |
| H=20 | HistGradientBoostingRegressor | 3,666 | 0.100457 | 0.132392 | -0.0211 | **0.4711** | -0.0563 |

---

## 3. Key Findings

1. **Best Horizon Signal:** `H=5` (5-session) shows the strongest out-of-sample discrimination across all architectures (`HistGB` AUC `0.5647`, Rank IC `0.1229`; `RandomForest` AUC `0.5608`, Rank IC `0.1094`; `Ridge` positive R² `0.0088` and Rank IC `0.1004`).
2. **Short-Horizon Noise (`H=1`):** Daily 1-session direction has near-random AUC (`0.508–0.513`) and very low recall (`0.0006–0.0072`) at `p >= 0.5`, reflecting high overnight/intraday microstructure noise.
3. **Long-Horizon Sample Scarcity (`H=20`):** With `100` total sessions and a `25`-session purge/embargo (`h + 5`), only `3,666` OOS samples remain at `H=20`, causing non-stationary regime drift (`AUC < 0.50`).
4. **Governance Conclusion:** None of the 20 models are independently accepted for live capital deployment (`0` accepted); they operate strictly as experimental research signals.
