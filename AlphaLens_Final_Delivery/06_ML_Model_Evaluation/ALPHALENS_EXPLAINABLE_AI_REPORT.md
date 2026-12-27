# AlphaLens — Explainable AI (XAI) & Feature Attribution Report

**Evaluation Date:** 2026-12-08  
**Methods Used:**
1. **Model-Agnostic Permutation Importance** (`n_repeats=5, random_state=1729`) on the out-of-sample test set (`HistGradientBoostingClassifier` scored by ROC-AUC; `HistGradientBoostingRegressor` scored by negative MAE).
2. **Standardized Ridge Linear Coefficients** (`RidgeRegressor` weights across standardized 12 features).
3. **Per-Candidate Production Explanations** (`workers/nse_market/multi_model_engine.py` reports top-3 feature impacts in basis points).

---

## 1. Top 5 Features by Horizon (Out-of-Sample Permutation Importance)

### Horizon H=1 (1-Session)
- **Classifier (AUC drop):** `momentum_ratio` (`-0.004179`), `hl_range` (`+0.003001`), `atr_14_rel` (`+0.002831`), `price_return_1` (`+0.002745`), `price_return_5` (`-0.002360`).
- **Regressor (MAE gain):** `intraday_return` (`+0.000073`), `atr_14_rel` (`+0.000065`), `price_return_20` (`+0.000061`), `price_return_5` (`+0.000046`), `price_return_1` (`+0.000043`).
- **Ridge Coefs:** `ma_dist_20` (`-0.001965`), `price_return_1` (`-0.001924`), `atr_14_rel` (`-0.001885`), `volatility_20` (`+0.001268`), `intraday_return` (`+0.001021`).

### Horizon H=5 (5-Session — Strongest Signal Horizon)
- **Classifier (AUC drop):** `ma_dist_20` (`+0.017776`), `atr_14_rel` (`+0.014843`), `momentum_ratio` (`+0.013066`), `price_return_5` (`+0.010415`), `rsi_14` (`+0.009090`).
- **Regressor (MAE gain):** `momentum_ratio` (`+0.000188`), `price_return_5` (`+0.000179`), `price_return_20` (`+0.000134`), `rsi_14` (`+0.000073`), `price_return_10` (`+0.000072`).
- **Ridge Coefs:** `ma_dist_20` (`-0.005286`), `price_return_10` (`+0.003283`), `rsi_14` (`+0.002990`), `price_return_1` (`-0.002507`), `price_return_5` (`-0.001702`).

### Horizon H=10 (10-Session)
- **Classifier (AUC drop):** `ma_dist_20` (`+0.022737`), `volatility_20` (`-0.011926`), `price_return_1` (`+0.008068`), `atr_14_rel` (`+0.007342`), `price_return_10` (`-0.006759`).
- **Regressor (MAE gain):** `atr_14_rel` (`-0.000250`), `rsi_14` (`+0.000235`), `price_return_1` (`+0.000210`), `ma_dist_20` (`+0.000202`), `price_return_20` (`+0.000139`).
- **Ridge Coefs:** `ma_dist_20` (`-0.006829`), `rsi_14` (`+0.005172`), `price_return_1` (`-0.004060`), `price_return_10` (`+0.003992`), `price_return_20` (`-0.003214`).

### Horizon H=20 (20-Session)
- **Classifier (AUC drop):** `atr_14_rel` (`-0.031688`), `price_return_20` (`-0.018478`), `price_return_5` (`-0.007283`), `rsi_14` (`-0.006528`), `volatility_20` (`+0.006371`).
- **Regressor (MAE gain):** `atr_14_rel` (`-0.001258`), `ma_dist_20` (`-0.000394`), `price_return_10` (`+0.000288`), `rsi_14` (`+0.000285`), `hl_range` (`+0.000173`).
- **Ridge Coefs:** `atr_14_rel` (`+0.005854`), `ma_dist_20` (`-0.005798`), `momentum_ratio` (`+0.004649`), `price_return_1` (`-0.004480`), `intraday_return` (`+0.003568`).

---

## 2. Quantitative Interpretation

Across `H=5` and `H=10`, **mean-reversion / trend-extension distance (`ma_dist_20`)**, **relative volatility (`atr_14_rel`)**, and **short-term momentum (`momentum_ratio`, `rsi_14`)** dominate predictive power. Negative `Ridge` coefficients on `ma_dist_20` and `price_return_1` indicate short-term mean reversion in the NSE mid/large-cap cohort during the July–December 2026 sample.
