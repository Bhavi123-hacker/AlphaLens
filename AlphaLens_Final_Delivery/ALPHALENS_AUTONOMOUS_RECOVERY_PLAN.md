# AlphaLens — Autonomous Operations Recovery Plan

**Prepared:** `2026-12-14 13:01 IST`  
**Repository:** `Bhavi123-hacker/AlphaLens`  
**Branch:** `alphalens-master-completion`  
**Phase:** Diagnostic & Planning Only (**No changes made; awaiting explicit operator approval**)

---

## 1. Phase 1 Diagnostic Findings

### 1.1 Root Causes Confirmed
1. **PostgreSQL (`15430`) & FastAPI (`8041`) Lack Autonomous Startup:**
   - `scripts/p30_local_database.py` starts the P30-owned PostgreSQL 17.11 cluster (`D:\al-research\p28-worktree\.local-data\p30-postgres\cluster`), and `alphalens_api/local/cli.py` starts FastAPI (`127.0.0.1:8041`). Neither is registered as a Windows Service or Windows logon/startup scheduled task.
   - Neither `run-nse-collector-isolated.cmd` nor `run-daily-settlement-v2.cmd` starts PostgreSQL or FastAPI.
   - **Dependency separation:** Collector (`workers/nse_market/supervised_launcher.py`) and Settlement (`scripts/daily_settlement_workflow.py`) use local SQLite (`providers.sqlite3`, `matured_outcomes_ledger.db`) and JSON files; they do **not** require PostgreSQL or FastAPI. However, the Dashboard (`8041`) and API require both.
2. **`S4U` LogonType Is NOT Suitable (Credential Manager / DPAPI Dependency):**
   - `workers/providers/credentials.py` (Upstox token), `scripts/p30_local_database.py` (PostgreSQL admin identity check), and `alphalens_api/local/postgres.py` (`reader_url`) all call `credential_module().CredRead(...)` from Windows Credential Manager.
   - In Windows Task Scheduler, `LogonType: S4U` runs without a loaded user DPAPI master key and **cannot** reliably access user-scoped Windows Credential Manager secrets. Unattended logged-off execution requires **`LogonType: Password`** ("Run whether user is logged on or not" *with* stored password) OR keeping `InteractiveToken` with an active/locked user session.
3. **Collector Interruptions (`-2147020576` / `0x800710E0`) & Zero Dec 10–14 Completions:**
   - `AlphaLens-Private-NSE-Market-Research` has `<ExecutionTimeLimit>PT1H</ExecutionTimeLimit>` and `LogonType: InteractiveToken`. When the laptop sleeps/hibernates or restarts mid-run, Task Scheduler terminates/aborts the task with `0x800710E0` (`-2147020576`).
   - Run `33caa5cdf56943f28d261ca11aa95cdb` started at `2026-12-13T17:01:50Z` (`22:31:50 IST`), reached `EOD_CAPTURE_AND_RESEARCH` at `22:32:01 IST`, and currently still has live/stalled processes (`supervised_launcher` PIDs `2232`, `9100`; `launcher` PIDs `25696`, `22648`) with **no** `.done.json` receipt.
4. **Settlement Late Execution & Unexecuted Post-Settlement Hook:**
   - `AlphaLens-Daily-Settlement-V2` has `WakeToRun: true` but **lacks** `<StartWhenAvailable>true</StartWhenAvailable>`, causing delayed wake runs (`14-12-2026 02:55:03`, 3h25m late).
   - Because Dec 10–14 collections did not complete, `daily_settlement_workflow.py` returned early with `MARKET_DATA_PENDING_OR_UNAVAILABLE` on Dec 10, 11, and 14 before reaching `run_post_settlement_research` (`post_settlement_receipts/` is `[]`, `snapshots/` has only `2026-12-07.json`, `ops_logs/` has only `DAY_01_2026-12-09`).
5. **EOD Watchlist (`AlphaLens-Private-EOD-Watchlist`) Exit Code 1:**
   - `D:\al-research\p28-worktree\.local-data\p34-runtime\daily-last-run.json` (`2026-12-14T07:03:51Z`) confirms: `reason: "DAILY_INDEPENDENT_CLOCK_UNAVAILABLE"`, `scheduler_enabled: false`, `state: "DAILY_INPUT_OR_PROVIDER_REJECTED"` (from `workers/providers/daily_clock.py:129-134`). Additionally, the task XML has `WakeToRun` unset and `DisallowStartIfOnBatteries: true`.
6. **Modern Standby & Power Configuration (`powercfg`):**
   - System supports `Standby (S0 Low Power Idle) Network Connected`, `Hibernate`, and `Fast Startup` (no S1/S2/S3).
   - `RTCWAKE` (Allow wake timers) is `1` on AC power, **`0` (Disabled) on DC battery power**.

### 1.2 Root Causes Still Uncertain
1. Whether the currently active collector tree (PIDs `2232`/`9100`/`25696`/`22648`, run `33caa5cdf56943f28d261ca11aa95cdb`) is deadlocked post-wake or waiting on a socket/timeout inside `EOD_CAPTURE_AND_RESEARCH`.
2. Whether `NSE_EQ|INE077P01034` (`2026-12-08`) is still unpublished by Upstox or simply unretried due to Dec 10–14 downtime.
3. Whether `DAILY_INDEPENDENT_CLOCK_UNAVAILABLE` at `12:32 IST` occurred solely due to transient post-wake NTP unavailability or requires `scheduler_enabled` review in `p34-runtime`.

---

## 2. Phase 2 Minimal Remediation Plan (Awaiting Approval)

### Change A — PostgreSQL (`15430`) Automatic Startup
- **Affected Target:** New Windows Scheduled Task `AlphaLens-Local-Postgres` (calling `scripts\windows\start-postgres-p30.cmd` -> `python -m scripts.p30_local_database start`, trigger `AtLogOn` of `BHAVY17\Dell` with `StartWhenAvailable: true`, `ExecutionTimeLimit: PT0S` or short start-and-exit).
- **Why Required:** Decouples PostgreSQL 17.11 (`15430`) startup from Antigravity.
- **Permissions / Credentials:** Standard user `BHAVY17\Dell` (`InteractiveToken` on logon or `Password` logon) so `CredRead` can access `AlphaLens/PostgreSQL/...` in Windows Credential Manager.
- **Risks & Rollback:** Risk: port `15430` conflict if already running (`p30_local_database.py` already probes `127.0.0.1:15430` and skips `pg_ctl start` safely). Rollback: `schtasks /delete /tn AlphaLens-Local-Postgres /f`.
- **Verification:** Reboot/re-logon and verify `127.0.0.1:15430` is `LISTENING` without Antigravity open.

### Change B — FastAPI (`8041`) Automatic Startup
- **Affected Target:** New Windows Scheduled Task `AlphaLens-Local-API` (calling `scripts\windows\start-api-local.cmd` -> `python -m alphalens_api.local.cli --config D:\al-research\p28-worktree\.local-data\private-v1-release\config-saved-refresh-20261102.json start`, trigger `AtLogOn` with 10s delay after PostgreSQL, `MultipleInstancesPolicy: IgnoreNew`).
- **Why Required:** Ensures dashboard (`http://127.0.0.1:8041/nse-market`) runs independently of Antigravity.
- **Permissions / Credentials:** Standard user `BHAVY17\Dell` with loaded user profile (`InteractiveToken` at logon or `Password`) so `reader_url()` can `CredRead("AlphaLens/PostgreSQL/ResearchReadOnly")`.
- **Risks & Rollback:** Risk: API starts before PostgreSQL is ready (mitigated by 10s delay + `p30_local_database` check in wrapper). Rollback: `schtasks /delete /tn AlphaLens-Local-API /f`.
- **Verification:** `GET http://127.0.0.1:8041/api/v1/health` returns `200` (`ALIVE`) with Antigravity closed.

### Change C — Collector Recovery & Reliable Process Supervision
- **Affected Target:**
  1. Inspect/cleanly terminate the stalled Dec 13 collector process tree (`2232`/`9100`/`25696`/`22648`, run `33caa5cdf56943f28d261ca11aa95cdb`) if still hung, without altering quota counters or deleting receipts.
  2. Update `AlphaLens-Private-NSE-Market-Research` `<ExecutionTimeLimit>` from `PT1H` to `PT2H` (or `PT3H`) so legitimate provider backoff + 250-stock runs are not killed by Task Scheduler at 60 minutes.
- **Why Required:** Prevents `-2147020576` aborts and clears the stuck `Running` state that blocks `MultipleInstancesPolicy: IgnoreNew`.
- **Permissions / Credentials:** Task Scheduler update for `BHAVY17\Dell` (no quota/model changes).
- **Risks & Rollback:** Risk: longer timeout only applies if a run is legitimately active; existing `max_requests_per_run=600`, `max_runs_per_day=3`, `cooldown_minutes=60` remain enforced in Python. Rollback: restore `PT1H` in task XML.
- **Verification:** Next scheduled run (`20:30` / `21:30` / `22:30 IST`) produces a valid `.done.json` receipt and updates `providers.sqlite3`.

### Change D — Windows Scheduled-Task Execution & Missed-Run Handling
- **Affected Target:**
  1. `AlphaLens-Private-NSE-Market-Research`, `AlphaLens-Daily-Settlement-V2`, `AlphaLens-Private-EOD-Watchlist`:
     - Set `<StartWhenAvailable>true</StartWhenAvailable>` on `AlphaLens-Daily-Settlement-V2`.
     - If logged-off execution is required: switch `<LogonType>` to `Password` (requires entering Windows password once in `schtasks /change /ru BHAVY17\Dell /rp <password>`) — **do NOT use `S4U`**, because `CredRead` requires a user profile/DPAPI context. Alternatively, keep `InteractiveToken` and leave the Windows session signed in (locked is fine).
  2. `AlphaLens-Private-EOD-Watchlist`:
     - Investigate/allow AC + battery (`DisallowStartIfOnBatteries: false`, `WakeToRun: true`) and verify `daily_clock.py` NTP retry / `p34-runtime` config.
- **Why Required:** Prevents missed settlement runs after sleep and fixes EOD Watchlist battery/wake/clock failures.
- **Permissions / Credentials:** Operator approval; if using `LogonType: Password`, operator provides Windows account password directly to `schtasks` (never stored in repo).
- **Risks & Rollback:** Exported XML backups of all 3 tasks prior to change allow 1-command `schtasks /create /xml ... /f` rollback.
- **Verification:** `schtasks /query /tn <name> /v /fo LIST` shows `Last Result: 0` after scheduled triggers.

### Change E — Modern Standby & Laptop Power Handling
- **Affected Target:** Windows Power Plan (`SCHEME_BALANCED`) AC settings (only if approved):
  - Keep laptop plugged into AC power during `20:00–00:30 IST` (since `RTCWAKE` is enabled on AC and disabled on DC).
  - Optionally enable DC wake timers (`powercfg /setdcvalueindex SCHEME_CURRENT SUB_SLEEP RTCWAKE 1`) or configure AC lid-close / unattended sleep timeout during overnight research.
- **Why Required:** Modern Standby (`S0`) + disabled DC wake timers caused missed/late `20:30–23:30 IST` runs.
- **Permissions / Credentials:** Administrator UAC elevation may be required for `powercfg` changes; **no** elevation needed for operator simply keeping AC plugged in.
- **Risks & Rollback:** Minimal (power profile restore via `powercfg /setdcvalueindex ... 0`).
- **Verification:** `powercfg /query SCHEME_CURRENT SUB_SLEEP` confirms wake timers and sleep timeouts.

### Change F & G — Settlement & Automatic Post-Settlement Research Hook
- **Affected Target:** **No source-code changes required** in `scripts/daily_settlement_workflow.py` (the hook is already implemented and tested). Only requires:
  1. Completing a genuine NSE trading-session collection (`20:30–22:30 IST`) so `data_check["available"] == True`.
  2. Running `AlphaLens-Daily-Settlement-V2` (`23:30 IST`, or `StartWhenAvailable` catch-up) cleanly.
- **Why Required:** Settlement exited early on Dec 10–14 solely because market data was incomplete/pending.
- **Risks & Rollback:** Zero code risk; all 20 ML models, thresholds, and 601 quarantined outcomes remain untouched.
- **Verification:** Verify `docs/ml/forward_tracking/snapshots/<session>.json`, `evaluations/latest.json`, `post_settlement_receipts/`, and `ops_logs/DAY_XX_*.md` are created automatically after settlement.

---

## 3. Summary of Required User Approvals

Please explicitly confirm which of the following you approve before any action is taken:
1. **Approve Change A & B:** Create `AlphaLens-Local-Postgres` and `AlphaLens-Local-API` logon scheduled tasks (independent of Antigravity).
2. **Approve Change C:** Terminate the stalled Dec 13 collector process tree (`33caa5cdf56943f28d261ca11aa95cdb`) and raise `AlphaLens-Private-NSE-Market-Research` `ExecutionTimeLimit` from `PT1H` to `PT2H`.
3. **Approve Change D:** Add `StartWhenAvailable: true` to `AlphaLens-Daily-Settlement-V2`; choose between **(D1)** keeping `InteractiveToken` (stay signed in, locked) or **(D2)** switching to `LogonType: Password` for logged-off `CredRead` support; and fix `AlphaLens-Private-EOD-Watchlist` battery/wake settings.
4. **Approve Change E:** Keep laptop on AC power overnight (and optionally enable DC `RTCWAKE` via `powercfg`).

---

## 4. Verification Procedure for One Complete Automatic Research Cycle

1. Reboot/close Antigravity and confirm `127.0.0.1:15430` (PostgreSQL) and `127.0.0.1:8041/api/v1/health` (`200 ALIVE`) come up automatically.
2. Confirm `AlphaLens-Private-NSE-Market-Research` runs at `20:30` / `21:30` / `22:30 IST`, writes a `.done.json` receipt, and completes eligible NSE coverage without duplicate processes.
3. Confirm `AlphaLens-Daily-Settlement-V2` runs at `23:30 IST` (`Last Result: 0`), settles matured horizons, and automatically triggers `run_post_settlement_research` — creating a new snapshot, updating `evaluations/latest.json`, refreshing XAI, and writing a `post_settlement_receipts/` + `DAY_XX` ops log.
4. Confirm `AlphaLens-Private-EOD-Watchlist` runs at `08:30 IST` with `Last Result: 0`.
