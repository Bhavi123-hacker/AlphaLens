# AlphaLens — Operational Recovery Plan (22 December 2026)

**Prepared:** `2026-12-22 17:24 IST`  
**Repository:** `Bhavi123-hacker/AlphaLens`  
**Branch / HEAD:** `alphalens-master-completion` @ `cbd19177a135fdd648dc40aa3df1b43df34c9290`  
**Phase:** Diagnostic & Planning Only (**STOPPED before implementation — awaiting explicit operator approval**)

---

## 1. Confirmed Root Causes

### 1.1 PostgreSQL (`AlphaLens-Local-Postgres`, Exit Code `1`) & FastAPI (`AlphaLens-Local-API`, Exit Code `3`)
- **Root Cause:** `scripts/setup_p30_postgres.py` resolves `ROOT = Path(".local-data/p30-postgres")` **relative to the current working directory (`CWD`)**.
- In `scripts/windows/start-postgres-p30.cmd` line 3, `cd /d "D:\al-research\p28-worktree\.campaign-worktree"` caused `p30_local_database.py` to look for `D:\al-research\p28-worktree\.campaign-worktree\.local-data\p30-postgres\binary-manifest.json` (`FileNotFoundError` → exit `1`) and `verify(ROOT)` (`AUTH_FILESYSTEM_PERMISSION_FAILED`).
- The actual P30 PostgreSQL cluster is at `D:\al-research\p28-worktree\.local-data\p30-postgres\cluster`.
- **Stale `postmaster.pid` Check:** `pg_ctl status -D D:\al-research\p28-worktree\.local-data\p30-postgres\cluster` returned **`pg_ctl: no server running` (exit `3`)**, and PID `20192` in `postmaster.pid` is dead (`0` `postgres.exe` processes running).
- **FastAPI Exit `3`:** `start-api-local.cmd` waits 30 seconds for `127.0.0.1:15430` and exits `3` when PostgreSQL fails to start.

### 1.2 Collector Failures Since December 14
1. **`EXPANDED_DATED_CALENDAR_REFRESH_REQUIRES_NEW_REVISION` (`5ef04ecc`, Dec 19):**
   - `workers/nse_market/daily.py:36-57` raises this when an uncompleted calendar record is >7 days old and `meter is None` (preflight/status check without an active provider meter). Normal collecting runs (`meter is not None`) automatically refresh `revisions/<day>.json` via `meter.get("timings", end=day)` without bypassing validation.
2. **`DAILY_INDEPENDENT_CLOCK_UNAVAILABLE` (`2538ecefa0`, Dec 21 `22:14 IST`):**
   - `NTP_PACKET_REJECTED` occurred ~5 minutes after logon (`22:09 IST`). At the next scheduled trigger (`22:30 IST`, `83e8559962`), NTP succeeded and `250` securities were captured for `2026-12-21`.
3. **Exit Code `267014` (`0x41306`) / `ANCESTOR_EXITED_WORKER_INTERRUPTED` (`125`) on `83e8559962` (`2026-12-21`):**
   - `83e8559962` captured `250` securities for `2026-12-21` (latest attempt `23:15:05 IST`) and was then interrupted when the laptop slept/shut down (`ANCESTOR_EXITED_WORKER_INTERRUPTED 125` logged at `2026-12-22T08:26:08Z`), leaving no `.done.json`.

---

## 2. Proposed Minimal Recovery Actions (Awaiting Approval)

### Action 1 — Fix PostgreSQL Startup Working Directory & Start `AlphaLens-Local-Postgres`
- **File Changed:** `D:\al-research\p28-worktree\.campaign-worktree\scripts\windows\start-postgres-p30.cmd` (line 3: change `cd /d "D:\al-research\p28-worktree\.campaign-worktree"` → `cd /d "D:\al-research\p28-worktree"`).
- **Proposed Commands (after approval):**
  1. Edit `start-postgres-p30.cmd` line 3 to `cd /d "D:\al-research\p28-worktree"`.
  2. Run `schtasks /run /tn "AlphaLens-Local-Postgres"` (PostgreSQL `pg_ctl start` automatically recovers from a dead-PID `postmaster.pid`; only if `pg_ctl start` explicitly refuses after confirming `no server running` would stale `postmaster.pid` be inspected further).
- **Risks & Rollback:** Zero database risk (no `initdb`, no data overwrite). Rollback: restore line 3 in `start-postgres-p30.cmd`.
- **Verification:** `127.0.0.1:15430` `Listen`, `pg_ctl status` reports running, `AlphaLens-Local-Postgres` `LastTaskResult: 0`.

### Action 2 — Start `AlphaLens-Local-API` After PostgreSQL Readiness
- **File Changed:** None (`start-api-local.cmd` already uses `cd /d "D:\al-research\p28-worktree\.campaign-worktree"` and waits for `127.0.0.1:15430`).
- **Proposed Command (after approval):**
  - Run `schtasks /run /tn "AlphaLens-Local-API"` once `127.0.0.1:15430` is listening.
- **Risks & Rollback:** `start-api-local.cmd` checks if `8041` is already listening before starting, preventing duplicate instances. Rollback: `schtasks /end /tn "AlphaLens-Local-API"`.
- **Verification:** `127.0.0.1:8041` `Listen`, `GET http://127.0.0.1:8041/api/v1/health` returns `HTTP 200` (`ALIVE`), and `GET http://127.0.0.1:8041/nse-market` returns `HTTP 200`.

### Action 3 — Genuine NSE Data & Post-Settlement Research Recovery (No Code/Quota Changes)
- **Files / Settings Changed:** **None** (preserve all 20 models, weights, thresholds, 601 quarantined outcomes, quotas, cooldowns, and Windows tasks).
- **Procedure:**
  1. Allow `AlphaLens-Private-NSE-Market-Research` (`20:30` / `21:30` / `22:30 IST` today, `2026-12-22`) to run normally with the laptop awake and plugged into AC power so it completes the remaining `247` securities for `2026-12-21` (and catches up `2026-12-22` within existing `250`/run, `600` req/run, `1,800` req/day bounds).
  2. Allow `AlphaLens-Daily-Settlement-V2` (`23:30 IST`) to run after complete-session validation passes and automatically execute `run_post_settlement_research`.
- **Risks & Rollback:** Zero risk to historical data or immutable snapshots (`2026-12-07.json` preserved).
- **Verification:**
  - Legitimate `.done.json` receipt for the completed session.
  - `497/497` eligible valid OHLCV coverage (3 identity exclusions preserved).
  - Automatic creation of new snapshot, updated `evaluations/latest.json`, XAI refresh, `post_settlement_receipts/` entry, and `DAY_NN` operations log.

---

## 3. Preservation Guarantees
- All `20` `.joblib` models, weights, thresholds, and `BUY`/`WATCH`/`AVOID` rules remain untouched.
- All `601` quarantined legacy outcomes remain untouched.
- No synthetic prices, no quota increases, no cooldown bypasses, no fabricated `.done.json` receipts, no commits or pushes.
