# AlphaLens — ML & Recommendation Verification (2026-12-22)

- **Models Verified (`20/20`):** All 5 architectures (`HistGB_Classifier`, `RandomForest_Classifier`, `LogisticRegression`, `HistGB_Regressor`, `Ridge_Regressor`) × 4 horizons (`H=1, 5, 10, 20`) loaded cleanly with untouched SHA-256 hashes (frozen since `2026-12-08`).
- **Real Feature Extraction Verified:** `market_view` (`500` histories, `latest_observed_session: 2026-12-08`) extracted **`47,153` samples × `12` features** (`price_return_1/5/10/20`, `volatility_20`, `ma_dist_20`, `rsi_14`, `atr_14_rel`, `intraday_return`, `hl_range`, `volume_ratio_20`, `momentum_ratio`).
- **Rankings Verified (`multi_model_execution_results.json`, `as_of_session: 2026-12-07`, `497` scored/horizon):**
  - `H=1`: `0 BUY / 0 WATCH / 497 AVOID` (`Top 5/10/20` populated)
  - `H=5`: `0 BUY / 1 WATCH / 496 AVOID` (`Top 5/10/20` populated)
  - `H=10`: `1 BUY / 2 WATCH / 494 AVOID` (`Top 5/10/20` populated)
  - `H=20`: `1 BUY / 3 WATCH / 493 AVOID` (`Top 5/10/20` populated)
- **Live Staleness Fix Verified:** `/api/v1/nse-market/models/rankings?horizon=5` now returns **`staleness_days: 15, is_stale: True`** (matching `multi_model_engine.py:655`).
- **Position-Scenario Fail-Closed Verified:** Returns `HTTP 422` for both stale (`>7d`) references and invalid keys.
- **Independent Model Acceptance:** **`0 / 20`** (`0/126` dates, `0/1,000` outcomes; `601` legacy outcomes quarantined with `ZERO_OBSERVATIONS_CONTRIBUTED`).
