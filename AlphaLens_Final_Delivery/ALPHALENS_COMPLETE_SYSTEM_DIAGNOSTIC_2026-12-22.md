# AlphaLens — Complete System Diagnostic (22 December 2026)

**Date:** `2026-12-22 17:27 IST`  
**Repository:** `Bhavi123-hacker/AlphaLens`  
**Branch / HEAD:** `alphalens-master-completion` @ `cbd19177a135fdd648dc40aa3df1b43df34c9290`  
**Worktree:** `D:\al-research\p28-worktree\.campaign-worktree`

---

## 1. What Was Inspected
- **Phase 0 Baseline:** Git branch/HEAD (`62` uncommitted `git status -s` entries), 20 `.joblib` model artifacts and SHA-256 hashes, `601` quarantined legacy outcomes in `matured_outcomes_ledger.db`, `providers.sqlite3` (`23,588` total attempts), and prior reports.
- **Phase 1 PostgreSQL & FastAPI:** `start-postgres-p30.cmd`, `setup_p30_postgres.py`, `p30_local_database.py`, `postmaster.pid`, `postgres.log`, `start-api-local.cmd`, `AlphaLens-Local-Postgres`, `AlphaLens-Local-API`.
- **Phase 2 Windows Automation:** All 5 scheduled tasks (`AlphaLens-Local-Postgres`, `AlphaLens-Local-API`, `AlphaLens-Private-NSE-Market-Research`, `AlphaLens-Daily-Settlement-V2`, `AlphaLens-Private-EOD-Watchlist`).
- **Phase 3 NSE Collection & Integrity:** `workers/nse_market/daily.py`, all runs since `2026-12-13`, `.started.json` / `.done.json`, `diagnostics/`, and OHLCV coverage from `2026-12-04` to `2026-12-22`.
- **Phase 4–8 Settlement, ML, Forward Tracker, XAI & Backtesting:** `daily_settlement_receipt_2026-12-*.json`, `multi_model_execution_results.json`, `docs/ml/forward_tracking/`, `evaluations/latest.json`, `automated_model_acceptance_receipt.json`, ASGI `/api/v1/nse-market/forward-performance` & `/xai-failure-analysis`.
- **Phase 9–10 Frontend & Testing:** `apps/web` `tsc -b && vite build` (`2,721` modules) and targeted `pytest` suite (`53 passed in 11.54s`).

## 2. Root Causes Identified
1. **PostgreSQL (`LastTaskResult: 1`) & FastAPI (`LastTaskResult: 3`) Down on Dec 21:** `scripts/setup_p30_postgres.py:14` computes `ROOT = Path(__file__).resolve().parents[1] / ".local-data/p30-postgres"`. Having `cd /d "D:\al-research\p28-worktree\.campaign-worktree"` in `start-postgres-p30.cmd` resolved `setup_p30_postgres.py` from `.campaign-worktree` (where `.local-data/p30-postgres` does not exist → `FileNotFoundError` → exit `1`), causing `start-api-local.cmd` to time out waiting for `127.0.0.1:15430` and exit `3`.
2. **Calendar Refresh Error (`EXPANDED_DATED_CALENDAR_REFRESH_REQUIRES_NEW_REVISION`):** Intentional safeguard in `workers/nse_market/daily.py:36-57`. Fires when an uncompleted calendar record >7 days old is inspected with `meter=None`. Collecting runs (`meter is not None`) automatically fetch `revisions/<day>.json`.
3. **Independent Clock Error (`DAILY_INDEPENDENT_CLOCK_UNAVAILABLE`):** Transient `NTP_PACKET_REJECTED` at `2026-12-21T16:44:14Z` (`22:14 IST`, 5 min post-logon). The next `22:30 IST` run (`83e8559962`) passed NTP and captured `250` securities for `2026-12-21`.
4. **Collector Exit `267014` & `ANCESTOR_EXITED_WORKER_INTERRUPTED 125`:** Run `83e8559962` captured `250` securities through `23:15:05 IST` on Dec 21, then was interrupted when the laptop slept/shut down (`2026-12-22T08:26:08Z`), leaving no `.done.json`.
5. **EOD Watchlist Exit `1`:** `DAILY_DATE_CHANGED_OR_CLOCK_ROLLBACK` (`2026-12-22T07:40:43Z`, `scheduler_enabled: false`).

## 3. What Was Fixed vs Not Fixed
- **Fixed (Low-Risk Reversible):** Restored `start-postgres-p30.cmd` line 3 to `cd /d "D:\al-research\p28-worktree"`, started `AlphaLens-Local-Postgres` (`LastTaskResult: 0`, `127.0.0.1:15430 Listen`, PID `17476`) and `AlphaLens-Local-API` (`State: Running`, `127.0.0.1:8041 Listen`, PID `23940`, `/api/v1/health` `200`, `/nse-market` `200`).
- **Not Fixed (Requires Approval / Time-Gated / External):** Collector sleep/interruption resilience, `InteractiveToken` logon requirement, `NSE_EQ|INE077P01034` (`2026-12-08`) publication delay, Dec 11–21 incomplete sessions, `shap` package installation, and `126`-date / `1,000`-outcome forward acceptance.

## 4. Exact Data Integrity & Verification Results
- **OHLCV Coverage (`0` invalid/empty):** `2026-12-04`: `497/497`, `2026-12-07`: `497/497` (**latest complete**), `2026-12-08`: `496/497`, `2026-12-11`: `496/497`, `2026-12-15`: `250/497`, `2026-12-18`: `0/497`, `2026-12-21`: `250/497`.
- **20 Models & Quarantine:** `20/20` `.joblib` models loaded cleanly; hashes intact (`HistGB_Classifier_H1`: `e44dc8ce106bda97`, `H10`: `1b17b543b3f3c163`, `H20`: `fbe290abeddab1e4`, `H5`: `132cc2d0e3697bd0`); `601` legacy outcomes quarantined (`ZERO_OBSERVATIONS_CONTRIBUTED`).
- **Independent Dec 7 `H=1` Recalculation:** Top-5 gross mean recalculated **`-1.2109%`** == stored **`-1.2109%`** (exact match; `buy_only`: `0`). Stored net return `-1.6344%` vs equal-weight benchmark `-0.3140%`.
- **Tests:** Targeted `pytest` (`9` unit suites) → **`53 passed in 11.54s` (`0 failed`)**; Frontend `tsc -b && vite build` → **PASS (`2,721` modules, `2.33s`)**.

## 5. Risks, Dependencies & Rollback
- **Rollback:** Revert line 3 of `scripts/windows/start-postgres-p30.cmd` if needed; no database, model, quota, or snapshot files were modified.
- **Next Action:** Keep laptop awake on AC power for tonight's `20:30` / `21:30` / `22:30 IST` collector and `23:30 IST` settlement runs.
