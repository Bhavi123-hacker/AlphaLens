# AlphaLens Final Test Summary (2026-12-07)

## Environment
- **Repository**: `D:\al-research\p28-worktree\.campaign-worktree`
- **Branch**: `alphalens-master-completion`
- **Python**: `D:\al-research\p28-worktree\.local-data\completion-runtime\venv\Scripts\python.exe` (Python 3.12.4)
- **Database**: Owned portable PostgreSQL 17.11 on `127.0.0.1:15430` (`SELECT 1` verified)

## Full Suite Run (from Repo Root)
- **Result**: **`2,257 passed, 20 skipped, 5 failed`** (in `1,417.33s`)
  *(Prior run from incorrect CWD `d:\al-daily-tests` had `46 failed, 55 errors` due to relative fixture paths `tests\fixtures\p3\TEST_ONLY.spec.json`.)*

## Classification & Resolution of the 5 Failures
1. **`tests/unit/test_full_universe_suite.py::test_full_universe_predictor_zero_synthetic_bse`** — **FIXED & VERIFIED**
   - **Root cause**: `workers/nse_market/market_regime.py` crashed with `TypeError` when a benchmark candle had `close: None`.
   - **Fix**: Filtered `valid_candles` where `c.get("close") is not None` in `classify_market_regime()`.
   - **Re-run**: `8 passed in 20.47s`.

2. **`tests/integration/test_p17_api.py::test_openapi_contract_has_unique_operations_and_valid_references`** — **FIXED & VERIFIED**
   - **Root cause**: OpenAPI contract check expected all non-`/api/v1/auth` routes to be `GET`-only, failing on `POST /api/v1/nse-market/pipeline/run` added in commit `2a2f512`.
   - **Fix**: Explicitly exempted `/api/v1/nse-market/pipeline/run` in `test_p17_api.py` while keeping all other non-auth routes strictly `GET`-only.
   - **Re-run**: `25 passed in 19.12s`.

3–5. **`tests/unit/test_windows_operations_and_pipeline.py` (3 tests)** — **DATA-DEPENDENT (BLOCKED BY DAILY QUOTA)**
   - `test_daily_pipeline_complete_execution_and_report_generation`
   - `test_daily_pipeline_preserves_601_quarantine`
   - `test_daily_pipeline_idempotency_and_safe_retry`
   - **Root cause**: Stage 5 (`Validate Candle Completeness & Provenance`) requires `>= 400/500` valid equities in `market-view-latest.json`. Currently `250/500` are present for `2026-12-04` because Batch 2 (`247` remaining eligible stocks) hit the `3/3` daily run / `1,800` request quota on `2026-12-07`.

## Skipped Tests (20)
- `15` PostgreSQL integration tests skipped because `ALPHALENS_TEST_DATABASE_URL` / disposable test PG URL was not set in the test environment (intentional fail-closed behavior; production `15430` cluster was kept isolated).
- `3` frozen research artifact tests (`test_p17_real_research.py`, `test_research_sample.py`) skipped due to local-only fixture isolation.
- `1` live provider test (`test_provider_live.py`) skipped (`BLOCKED: production/live source clearance and adapter remain open`).
- `1` optional PyTorch GPU test (`test_sequence_runtime.py`).
