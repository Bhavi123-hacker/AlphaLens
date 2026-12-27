# AlphaLens — AI/ML Viva & Technical Defense Preparation

**Date:** 2026-12-08

## High-Probability Viva Questions & Evidence-Backed Answers

### Q1: How did you prevent data leakage and look-ahead bias in financial time-series training?
**Answer:** We enforced two safeguards in `workers/nse_market/multi_model_engine.py`:
1. Strict chronological `70% / 30%` session split (`test_start_session = 2026-10-14`), never random shuffling.
2. Horizon-specific **purge and embargo** of `h + 5` sessions (`train_cutoff_idx = test_start_idx - h - 5`), mathematically asserting `(train_cutoff_idx - 1) + h < test_start_idx` so no training forward-return label touches the test window.

### Q2: Why did you use 5 model families across 4 horizons (`20` models) instead of a single deep neural network?
**Answer:** Tabular financial datasets (`46,877` samples × `12` engineered features) are prone to overfitting with high-capacity neural networks. Comparing tree ensembles (`HistGradientBoosting`, `RandomForest`) against regularized linear baselines (`LogisticRegression`, `Ridge`) across `H=1, 5, 10, 20` lets us measure linear vs non-linear signal, model agreement (`4/5`, `5/5`), and horizon decay (`H=5` outperforms `H=1` noise and `H=20` sample scarcity).

### Q3: Your backtest shows negative returns (`-20.14%` to `-33.49%`). Is the project a failure?
**Answer:** No—it is an example of **scientific integrity and negative-result reporting**. Rather than curve-fitting or hiding transaction costs (`30.8 bps`), AlphaLens reports the exact OOS underperformance vs `UNIVERSE_EQUAL_WEIGHT` (`-11.32%`), keeps `accepted_models = 0`, and uses regime gating (`HIGH_VOL_CHOPPY`, `recommended_equity_exposure = 0.3`) to suppress `BUY CANDIDATE` signals (`0` at `H=1`, `0` at `H=5`).

### Q4: How are probabilities calibrated and explained to the end user?
**Answer:** Each candidate in `AiRecommendations.tsx` displays `net_positive_probability` (after `IndianEquityCostEngine` cost deduction), `model_agreement`, `market_regime`, ATR-based `entry_reference` / `stop_loss` / `target_1` / `target_2`, and the top-3 Ridge feature attributions in basis points. Offline research also evaluated 10-bin ECE and chronological Platt/Isotonic calibration (`H=5` ECE improved `0.0277 -> 0.0094`).

### Q5: How does `/position-scenario` integrate with the ML pipeline?
**Answer:** `apps/api/src/alphalens_api/nse_market.py` converts validated ensemble recommendations from `docs/ml/multi_model_execution_results.json` via `_verified_recommendation_reference()` (checking symbol, `latest_close > 0`, `session`, and staleness `<= 7` days) into `workers.personal.research_sizing.calculate()` inputs, returning whole-unit position sizing (`quantity_whole_units`) and rejecting unknown/stale/invalid keys with HTTP `422`.
