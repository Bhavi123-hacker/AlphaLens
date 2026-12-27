# AlphaLens — AI/ML Academic Research & Engineering Report

**Project:** AlphaLens — Private NSE Quantitative Research & AI/ML Stock Recommendation Platform  
**Date:** 2026-12-08  
**Branch:** `alphalens-master-completion`  
**Stack:** Python 3.12, FastAPI, PostgreSQL 17.11 (`127.0.0.1:15430`), SQLite (`discovery.sqlite`), scikit-learn, React + TypeScript + Vite (`127.0.0.1:8041/nse-market`).

---

## 1. Problem Statement & System Architecture

AlphaLens addresses the problem of **leakage-free, risk-aware equity opportunity ranking** across the National Stock Exchange (NSE) 500-stock historical cohort (`497` active eligible + `3` quarantined identity exclusions), paired with an `8,169`-security NSE+BSE discovery catalog (`7,911` securities, `10,683` aliases).

Unlike naive price-charting tools or backtest-overfit predictors, AlphaLens enforces:
1. **Strict Zero-Leakage Temporal Splitting:** Chronological `70% / 30%` split (`46,877` samples across `100` trading sessions from `2026-07-06` to `2026-12-07`; test partition starts `2026-10-14`) with a horizon-specific purge/embargo of `h + 5` sessions.
2. **Multi-Model, Multi-Horizon Ensemble (`20` models):** 5 distinct model families (`HistGradientBoostingClassifier`, `RandomForestClassifier`, `LogisticRegression`, `RidgeRegressor`, `HistGradientBoostingRegressor`) across 4 horizons (`H = 1, 5, 10, 20` trading sessions).
3. **Transaction-Cost & Regime-Aware Decision Desk:** Integrates `IndianEquityCostEngine` (round-trip brokerage/STT/exchange/stamp/slippage), `market_regime.py` (`HIGH_VOL_CHOPPY`, `LOW_VOL_RANGE`, `BULL_TREND`, `BEAR_TREND`), ATR-based entry/stop-loss/target levels, and 4 explicit states (`BUY CANDIDATE`, `WATCH`, `AVOID`, `INSUFFICIENT DATA`).
4. **Scientific Governance:** Separates engineering completeness from statistical profitability; preserves the `601` quarantined legacy records (`0` acceptance credit) and requires `126` prospective trading dates / `1,000` outcomes per model before any acceptance claim.

---

## 2. Feature Engineering (12 Point-in-Time Features)

1. `price_return_1`, `price_return_5`, `price_return_10`, `price_return_20` (multi-horizon momentum)
2. `volatility_20` (20-session realized return standard deviation)
3. `ma_dist_20` (normalized distance from 20-session simple moving average)
4. `rsi_14` (14-session Relative Strength Index)
5. `atr_14_rel` (14-session Average True Range normalized by close)
6. `intraday_return` (`(close - open) / open`), `hl_range` (`(high - low) / close`)
7. `volume_ratio_20` (current volume vs 20-session mean volume)
8. `momentum_ratio` (short- vs medium-horizon return ratio)

---

## 3. Key Empirical Findings

- **Strongest Horizon (`H=5`):** `HistGradientBoostingClassifier` achieved OOS `ROC-AUC = 0.5647`, `Rank IC = 0.1229`, and `Brier = 0.2439`; `RandomForestClassifier` achieved `ROC-AUC = 0.5608`, `Rank IC = 0.1094`; `RidgeRegressor` achieved positive `R² = 0.0088` and `Rank IC = 0.1004`.
- **Walk-Forward Consistency:** Across 3 expanding-window chronological folds, `H=5` maintained positive Rank IC in every fold (`0.0990`, `0.0176`, `0.1017`).
- **Probability Calibration:** Chronological Platt scaling on `H=5` reduced holdout ECE from `0.0277` to `0.0094`, whereas `H=1` was already well-calibrated (`ECE = 0.0108`).
- **Explainability:** Permutation importance and Ridge standardized weights consistently identify `ma_dist_20`, `atr_14_rel`, `momentum_ratio`, and `rsi_14` as the primary drivers.
- **Honest Backtest Limitation:** Across `2026-07-02` to `2026-11-04`, `HYBRID` Top-5/10/20 underperformed `UNIVERSE_EQUAL_WEIGHT` (`-11.32%`), confirming that experimental models must not be promoted to live capital without structural improvements and prospective validation.
