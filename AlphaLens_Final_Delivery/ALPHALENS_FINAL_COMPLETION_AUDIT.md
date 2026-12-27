# AlphaLens — Final Data Freshness, Regression & 6-Part Acceptance Audit

**Audit Date:** 2026-12-08 (20:22 IST)  
**Repository:** `Bhavi123-hacker/AlphaLens`  
**Branch:** `alphalens-master-completion`  
**Worktree:** `D:\al-research\p28-worktree\.campaign-worktree`  
**Dashboard:** `http://127.0.0.1:8041/nse-market` | **PostgreSQL:** `127.0.0.1:15430`

---

## 1. Application Functionality — **PASS**

- **Local Runtime & Databases:** Owned PostgreSQL 17.11 (`127.0.0.1:15430`), FastAPI + React/Vite (`127.0.0.1:8041`), and SQLite discovery (`7,911` securities, `10,683` aliases) are operational.
- **Position-Scenario Freshness & Integration (`apps/api/src/alphalens_api/nse_market.py`):**
  - `_verified_recommendation_reference()` validates `generated_at`, `symbol`, `session`, `age <= 7` days, `entry_reference`/`latest_close`, `stop_loss`, `target_1`, and `risk_classification`, returning actual historical `session` without fabricating current prices.
  - Live authenticated `GET /api/v1/nse-market/position-scenario` verified: `200 OK` (`quantity_whole_units: 115`, `observation_date: "2026-12-04"`, `observed_price: "610.2"`) on `NSE_EQ|INE0CLI01024`; `422 INVALID_REQUEST` on unknown key `NSE_EQ|NOTAREALKEY99`.
  - Regression suite (`tests/unit/test_position_scenario_integration.py`): **`10 passed in 4.15s`**, including stale-reference rejection (`STALE_SCENARIO_REFERENCE_REJECTED`), `INSUFFICIENT DATA` rejection (`INSUFFICIENT_RECOMMENDATION_DATA`), and historical observation-date preservation.
- **Invalid Date Safety (`workers/nse_market/multi_model_engine.py` & `tests/unit/test_multi_model_engine.py`):**
  - Removed the `try ... except ValueError: staleness_days = 0` fallback so malformed production dates raise `ValueError` instead of silently becoming fresh.
  - Updated `test_multi_model_engine.py` fixture to valid calendar dates and added `test_malformed_as_of_session_rejected` (`"2026-08-35"`, `"not-a-date"`, `"2026-13-01"`). **`5 passed in 5.23s`**.
- **Dashboard Observation-Date Exposure (`apps/web/src/components/AiRecommendations.tsx`):**
  - Displays `As-of Session` (`2026-12-04`), `STALE DATA` badge when `is_stale`, and explicit per-row `Close ₹{latest_close} ({row.session})` so December 4 prices are never labeled as December 8 prices.
- **Regression Suite Status:**
  - Full `pytest tests -q --tb=short` (prior run): **`2,267 passed, 20 skipped, 4 failed` (`969.49s`)**.
  - Targeted post-edit run (`test_multi_model_engine.py`, `test_position_scenario_integration.py`, `test_ai_recommendations.py`, `test_windows_operations_and_pipeline.py`): **`26 passed, 3 failed in 19.60s`**.
  - The `3` remaining failures in `tests/unit/test_windows_operations_and_pipeline.py` fail authentically at `scripts/daily_pipeline_orchestrator.py:211` (`Cohort validation failed: 250/500 valid`) because `2026-12-07` Batch 1 captured `250/497` eligible securities while Batch 2 (`247` securities) has null-close `2026-12-07` entries pending completion on `2026-12-09`. Thresholds (`400`) and the `601`-record quarantine were **not** weakened.

---

## 2. Genuine Daily Data Freshness — **PARTIAL (Quota-Bound; 100% Authentic)**

- **2026-12-04 Session:** **497 / 497 (100.0%)** eligible captured (`2580660250744a28a2155d9896ff40b7.json` + `2e79f0ab8e474a618ecaf33d5d0e9bba.json`, `3` identity exclusions quarantined: `INE00HZ01011`, `INE00M901018`, `INE0CJD01029`).
- **2026-12-07 Session (Latest Observed NSE Session):**
  - **Batch 1:** `250 / 497` eligible captured (`daily-runs/907829e0202541e884ded5a6105c6ab8.json`, `run_id: cc4cd90b69834ed4827ff06275e64ce3`, `2026-12-08T12:53:01Z`, `501` API calls, `0` failures).
  - **Batch 2 (`247` eligible):** Pending. Independent execution attempt (`run_id: 5dfcaac88aaf4588b7a036698a84200b`, `2026-12-08T14:51:35Z`) was legitimately blocked by `EXPANDED_DAILY_ATTEMPT_LIMIT` (`3 / 3` daily runs used on `2026-12-08`). Queued for `2026-12-09`.
- **2026-12-08 Session:** Not yet collected (quota-blocked on `2026-12-08`).
- **Per-Stock Verification:** `AlphaLens_Final_Delivery/10_Data_Collection_Audit/per_stock_freshness_2026-12-08.csv` (`250` with valid `2026-12-07` close, `247` eligible at `2026-12-04` close, `3` quarantined).

---

## 3. ML Research Performance — **COMPLETE (Experimental Research Only)**

- Evaluated all `20` `.joblib` models on **`46,877` samples (`100` sessions, `2026-07-06` to `2026-12-07`, `70/30` split + `h+5` embargo)** in `aiml_research_metrics_2026-12-08.json`.
- **Strongest Horizon (`H=5`):** `HistGradientBoostingClassifier` OOS `ROC-AUC = 0.5647`, `Rank IC = 0.1229`, `Brier = 0.2439`; `RandomForestClassifier` `ROC-AUC = 0.5608`, `Rank IC = 0.1094`; `RidgeRegressor` `R² = 0.0088`, `Rank IC = 0.1004`; chronological Platt scaling reduced `H=5` ECE from `0.0277` to `0.0094`.

---

## 4. Forward Acceptance — **TIME-GATED (`0` Accepted Models)**

- Independent prospective acceptance requires **`126` trading dates / `1,000` outcomes per model**.
- The `601` quarantined legacy outcome records remain untouched with **`0` acceptance credit**.

---

## 5. Financial Profitability — **NOT PROVEN (Negative Backtest Expectancy)**

- Across `2026-07-02` to `2026-11-04` (`docs/ml/portfolio_backtest_results.json`), `HYBRID` strategies returned **`-20.14%` to `-33.49%`** (Sharpe `-4.95` to `-6.10`) under realistic costs (`30.8 bps`), underperforming `UNIVERSE_EQUAL_WEIGHT` (`-11.32%`).
- No profitability or live-trading claim is made.

---

## 6. External Commercial Data Restrictions — **EXTERNAL BLOCKED**

- Private localhost research only (`UPSTOX_OFFICIAL_PRIVATE_RESEARCH_REPLY_17302_POST3_2026_09_01_AND_ANALYTICS_TOKEN`). Commercial redistribution or public deployment remains blocked without commercial licensing.
