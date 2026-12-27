# AlphaLens — End-to-End Automation Status (2026-12-23)

**Report Timestamp:** `2026-12-23 10:39 IST`

| Component | Status | Evidence |
| :--- | :--- | :--- |
| **PostgreSQL (`15430`) & FastAPI (`8041`)** | **LIVE EXECUTION VERIFIED** | PID `17476` & PID `23940` survived sleep/wake and overnight (`/api/v1/health` & `/nse-market` `HTTP 200`). |
| **`AlphaLens-Private-EOD-Watchlist`** | **LIVE EXECUTION VERIFIED** | `LastResult=0` at `2026-12-23 10:22:38 IST` (`INDEPENDENT_DATE_BOUNDS_AGREE`, `2/2` Upstox API calls `SUCCEEDED`). |
| **Full `pytest` Suite & Frontend Build** | **VERIFIED WORKING** | `2,299 passed, 20 skipped, 0 failed` (`2026-12-23 10:34 IST`); `tsc -b && vite build` `2,721` modules (`2.33s`). |
| **Bounded Clock Preflight Retry (`.campaign-worktree`)** | **FIXED & REGRESSION-TESTED** | `tests/unit/test_preflight_clock_retry.py` + 11 suites → **`179 passed in 35.00s`** (`0` failed). |
| **Live Collector (`p28-worktree` path)** | **BLOCKED (Awaiting Deployment Approval & `20:30 IST` Run)** | `run-nse-collector-isolated.cmd` runs `p28-worktree\workers\nse_market\operational.py`, not `.campaign-worktree`. |
| **Daily Settlement & Post-Settlement Hook** | **PARTIALLY OPERATIONAL** | Settlement runs (`LastResult=0`, protective guard active); `post_settlement_research.py` awaits a complete post-`2026-12-07` session. |
| **Forward Acceptance (`126` dates / `1,000` outcomes)** | **AWAITING TIME-GATED EVIDENCE** | `0/20` accepted; `601` quarantined outcomes preserved (`ledger_sha256: 33656849f248b93a`); `20/20` models intact. |
| **Preservation Audit** | **VERIFIED WORKING** | All `20/20` model hashes (`H1`: `e44dc8ce106bda97`, `H5`: `132cc2d0e3697bd0`, `H10`: `1b17b543b3f3c163`, `H20`: `fbe290abeddab1e4`), `601` ledger rows, `2026-12-07.json` snapshot, `23,590` provider attempts unchanged. |
