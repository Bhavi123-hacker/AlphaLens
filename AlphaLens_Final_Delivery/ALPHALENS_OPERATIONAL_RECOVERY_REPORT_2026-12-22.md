# AlphaLens — Operational Recovery Report (22 December 2026)

**Date:** `2026-12-22 17:27 IST`  
**Repository:** `Bhavi123-hacker/AlphaLens` (`alphalens-master-completion` @ `cbd19177a135fdd648dc40aa3df1b43df34c9290`)

---

## 1. Recovery Actions Executed
1. **Verified Root Cause in Source:** Confirmed `scripts/setup_p30_postgres.py:14` computes `ROOT = Path(__file__).resolve().parents[1] / ".local-data/p30-postgres"`.
2. **Edited `scripts/windows/start-postgres-p30.cmd` Line 3:** Changed `cd /d "D:\al-research\p28-worktree\.campaign-worktree"` → `cd /d "D:\al-research\p28-worktree"` (preserving `PYTHONPATH` pointing to `.campaign-worktree`).
3. **Started `AlphaLens-Local-Postgres` via Windows Task Scheduler:** `pg_ctl` recovered cleanly from the dead-PID `postmaster.pid` (`20192`) without initializing or deleting any database files.
   - `127.0.0.1:15430`: **`Listen`** (`OwningProcess: 17476`).
   - `pg_ctl status`: **`server is running (PID: 17476)`**.
   - `p30_local_database status`: `{"owned_postgres_running": true, "port": 15430, "scope": "P30_OWNED_CLUSTER_ONLY", "windows_service_changed": false}`.
   - Task `LastTaskResult`: **`0`**.
4. **Started `AlphaLens-Local-API` via Windows Task Scheduler:**
   - `127.0.0.1:8041`: **`Listen`** (`OwningProcess: 23940`), zero duplicate API processes.
   - Task State: **`Running`**.
   - `GET http://127.0.0.1:8041/api/v1/health`: **`HTTP 200`** (`"backend":"ALIVE"`, `len=621`).
   - `GET http://127.0.0.1:8041/nse-market`: **`HTTP 200`** (`len=773`).

## 2. Preservation Verification
- Zero database files initialized/deleted/overwritten.
- All `20/20` `.joblib` models loaded cleanly with unchanged hashes.
- All `601` quarantined legacy outcomes preserved (`ZERO_OBSERVATIONS_CONTRIBUTED`).
- `docs/ml/forward_tracking/snapshots/2026-12-07.json` untouched; `33caa5cd.started.json` and all `.done.json` receipts untouched.
- No Windows power settings, quotas, cooldowns, credentials, or ML rules changed.

## 3. Rollback Procedure
- To revert the single line edited: change line 3 of `scripts/windows/start-postgres-p30.cmd` back to `cd /d "D:\al-research\p28-worktree\.campaign-worktree"`.

## 4. Tests & Build Evidence
- Targeted `pytest` (`9` unit suites): **`53 passed in 11.54s`** (`0 failed`).
- Frontend `apps/web` (`tsc -b && vite build`): **PASS (`2,721` modules, `2.33s`)**.
- Authenticated ASGI endpoints: `/api/v1/health` (`200`), `/api/v1/nse-market/forward-performance` (`200`), `/api/v1/nse-market/xai-failure-analysis` (`200`).

## 5. Remaining Dependencies & Next Action
- Tonight's `20:30` / `21:30` / `22:30 IST` collector and `23:30 IST` settlement runs must complete cleanly (laptop awake on AC power) to prove end-to-end production execution of `post_settlement_research.py`.
