# AlphaLens — Final Project Report

**Date:** `2026-12-07`  
**Repository:** `Bhavi123-hacker/AlphaLens`  
**Branch:** `alphalens-master-completion`  
**Worktree:** `D:\al-research\p28-worktree\.campaign-worktree`  
**Delivery Package:** [AlphaLens_Final_Delivery](file:///D:/al-research/p28-worktree/.campaign-worktree/AlphaLens_Final_Delivery)

---

## 1. Executive Summary
AlphaLens is a private, localhost-only NSE quantitative research platform combining FastAPI (`127.0.0.1:8041`), React/TypeScript, owned portable PostgreSQL 17.11 (`127.0.0.1:15430`), SQLite catalog search (`7,911` securities), 20 trained scikit-learn models across 4 horizons (`H=1, 5, 10, 20`), technical & candlestick intelligence, transaction-cost-aware backtesting, and strict fail-closed governance.

During this finalization cycle:
1. **Service Recovery**: Restarted the owned PostgreSQL 17.11 cluster (`15430`) and the FastAPI/React dashboard (`8041`).
2. **Data Collection Bug Fix & Catch-Up**: Diagnosed and fixed `EXPANDED_DATED_CALENDAR_REFRESH_REQUIRES_NEW_REVISION` in [daily.py](file:///D:/al-research/p28-worktree/.campaign-worktree/workers/nse_market/daily.py#L24-L74) by caching post-close schedule revisions under `calendar/revisions/<day>.json` without mutating immutable records. Completed Batch 1 (`250/500` stocks, `0` failures) advancing `latest_observed_session` from `2026-11-20` to **`2026-12-04`**.
3. **ML Rankings Engine Fix**: Updated [multi_model_engine.py](file:///D:/al-research/p28-worktree/.campaign-worktree/workers/nse_market/multi_model_engine.py#L603-L633) so `run_pipeline()` dynamically targets the latest observed session instead of hardcoded `2026-11-02`.
4. **Test Suite Repair**: Re-ran `pytest` from the repository root (`2,257 passed, 20 skipped, 5 failed`), fixed `market_regime.py` null-close handling (`test_full_universe_suite.py` → `8/8` passed) and `test_p17_api.py` OpenAPI route check (`25/25` passed).
5. **Risk Management & Delivery Assembly**: Verified ATR-based stops/targets, `research_sizing.calculate()` valid & invalid-price rejections, empty-candidate `422` handling, and assembled all 13 folders in `AlphaLens_Final_Delivery/`.

---

## 2. Remaining External, Quota & Time-Gated Limitations
- **Daily Collection Quota (`2026-12-07`)**: All `3/3` daily run slots (`1,800` reserved requests) were consumed on `2026-12-07` (`20:40`, `21:40` `CAPTURED`, `22:40` interrupted by server restart). Remaining `247` eligible stocks for `2026-12-04` and `2026-12-07` EOD must run on the next IST day (`2026-12-08`) without bypassing quota controls.
- **Data-Dependent Pipeline Tests & Fresh Rankings**: The 3 tests in `test_windows_operations_and_pipeline.py` and the `2026-12-04`/`2026-12-07` Top 5/10/20 + `research.candidates` refresh require `>= 400/500` valid equities in `market-view-latest.json` (currently `250/500`).
- **Prospective Statistical Acceptance**: `0/20` models are independently accepted; `601` legacy records remain quarantined; genuine forward observations must accumulate across `126` trading dates and `1,000` qualified outcomes per model.
- **Strategy Profitability & Commercial Deployment**: Historical backtests did not establish positive net alpha over equal-weight benchmarks, and public commercial redistribution remains blocked by free-tier market data rights.
