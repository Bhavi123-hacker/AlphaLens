# AlphaLens — Autonomous Recovery Verification Report

**Report Timestamp:** `2026-12-14 13:15 IST` (`2026-12-14T07:45Z`)  
**Repository:** `Bhavi123-hacker/AlphaLens`  
**Branch / HEAD:** `alphalens-master-completion` @ `cbd19177a135fdd648dc40aa3df1b43df34c9290`  
**Audit Mode:** Non-destructive monitoring & verification (no processes terminated; no power settings, ML models, quotas, or 601 quarantined outcomes altered)

---

## 1. Current Service Status (Independent of Antigravity)

| Service | Task Name | Port | Status | Evidence |
| :--- | :--- | :--- | :--- | :--- |
| **PostgreSQL 17.11** | `AlphaLens-Local-Postgres` | `127.0.0.1:15430` | **HEALTHY (Cold-Start Verified)** | `Listen` (`OwningProcess: 20192`) started via Windows Task Scheduler (`AtLogOn`) after Antigravity daemons were stopped. |
| **FastAPI + Dashboard** | `AlphaLens-Local-API` | `127.0.0.1:8041` | **HEALTHY (Cold-Start Verified)** | `Listen` (`OwningProcess: 25940`), task state `Running`, `GET http://127.0.0.1:8041/api/v1/health` returned **`HTTP 200`** (`"backend":"ALIVE"`). |

---

## 2. Collector Process & Receipt Status (`33caa5cdf56943f28d261ca11aa95cdb`)

### 2.1 Supervised Process Hierarchy
- `22240` (`cmd.exe /d /c run-nse-collector-isolated.cmd market-workflow-500.json`)
  - → `2232` (`venv\Scripts\python.exe -m workers.nse_market.supervised_launcher`, created `12-12-2026 22:55:42`)
    - → `9100` (`C:\Program Files\Python312\python.exe -m workers.nse_market.supervised_launcher`, created `12-12-2026 22:55:42`)
      - → `25696` (`venv\Scripts\python.exe -m workers.nse_market.launcher`, created `13-12-2026 22:31:32`)
        - → `22648` (`C:\Program Files\Python312\python.exe -m workers.nse_market.launcher`, created `13-12-2026 22:31:32`)

### 2.2 Monitoring Observations (15-Second Interval)
| Metric | Sample 1 (`13:13:08 IST`) | Sample 2 (`13:13:25 IST`) |
| :--- | :--- | :--- |
| `22648` `KernelModeTime` | `1436562500` | `1441718750` |
| `22648` `UserModeTime` | `1044375000` | `1047968750` |
| `22648` `WorkingSetSize` | `22,470,656` bytes (~21.4 MB) | `27,185,152` bytes (~25.9 MB) |
| `providers.sqlite3` total attempts | `22,575` | `22,575` (unchanged) |
| `.done.json` exists | `False` | `False` |

### 2.3 Exact Last Meaningful Progress & Diagnosis
- **Last Meaningful Progress Timestamp:** **`2026-12-14T13:01:13.717371+05:30`** (`daily\2026-12-11\INE918I01026\record.json.sha256`).
- **What Happened:** After the laptop woke, run `33caa5cdf56943f28d261ca11aa95cdb` (`quota_day: 2026-12-13`, `reserved_requests: 600`) captured **`2,460` files** under `daily\2026-12-11\` (~246 securities, matching the `250` per-run cap) with `SUCCEEDED` Upstox calls ending at `13:01:13.426222+05:30`.
- **Current State:** Since `13:01:13.717 IST` (13+ minutes), zero new provider requests or `nse-market-expansion` files have been written, while `22648` continues consuming CPU inside `EOD_CAPTURE_AND_RESEARCH` without emitting `33caa5cdf56943f28d261ca11aa95cdb.done.json`.
- **Termination Consequences (Not Executed — Approval Required):**
  - `supervised_launcher` (`9100`) holds a Windows Job Object over `25696`/`22648`. Forced termination (`Stop-Process`) will kill the tree immediately **without writing `.done.json`**, leaving `33caa5cdf56943f28d261ca11aa95cdb.started.json` unclosed (and keeping its `600` reserved requests accounted under `quota_day: 2026-12-13`).
  - Waiting allows natural completion if post-capture research is still running, **but** while `AlphaLens-Private-NSE-Market-Research` remains `Running` (`MultipleInstancesPolicy: IgnoreNew`), future scheduled triggers (`20:30` / `21:30` / `22:30 IST`) will be ignored unless `22648` finishes or is explicitly terminated with operator approval.

---

## 3. Provider Quota Reconciliation

- `33caa5cdf56943f28d261ca11aa95cdb` reserved `600` requests (`quota_day: 2026-12-13`).
- `providers.sqlite3` total attempts stand at `22,575`, with the latest `SUCCEEDED` attempts recorded at `2026-12-14T13:01:13.426222+05:30`.
- Full per-run request reconciliation (`reserved` vs `attempted` vs `succeeded` vs `failed`) remains **pending** `.done.json` completion. No synthetic receipt was created.

---

## 4. Scheduled-Task Configuration Comparison (Backup vs Current XML)

| Task Name | Field | Backup Value | Current Value | Approved? | Discrepancy? |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `AlphaLens-Private-NSE-Market-Research` | `ExecutionTimeLimit` | `PT1H` | `PT2H` | Yes | **None** |
| `AlphaLens-Private-NSE-Market-Research` | `WakeToRun` / `StartWhenAvailable` / `DisallowBatteries` / `LogonType` / `Triggers` | `true` / `true` / `false` / `InteractiveToken` / `20:30,21:30,22:30` | Identical | Preserved | **None** |
| `AlphaLens-Daily-Settlement-V2` | `StartWhenAvailable` | *(unset)* | `true` | Yes | **None** |
| `AlphaLens-Daily-Settlement-V2` | `WakeToRun` / `DisallowBatteries` / `ExecutionTimeLimit` / `LogonType` / `Triggers` | `true` / `false` / *(unset)* / `InteractiveToken` / `23:30` | Identical | Preserved | **None** |
| `AlphaLens-Private-EOD-Watchlist` | `WakeToRun` | *(unset)* | `true` | Yes | **None** |
| `AlphaLens-Private-EOD-Watchlist` | `StartWhenAvailable` / `DisallowBatteries` / `ExecutionTimeLimit` / `LogonType` / `Triggers` | `true` / `true` / `PT10M` / `InteractiveToken` / `08:30` | Identical | Preserved | **None** |

**Result:** **Zero unapproved changes detected.**

---

## 5. Genuine Data Completeness & Autonomous Research Status

- **NSE Data Coverage:**
  - `2026-12-04`: `497/497` eligible complete.
  - `2026-12-07`: `497/497` eligible complete (latest complete session).
  - `2026-12-08`: `496/497` (`NSE_EQ|INE077P01034` missing).
  - `2026-12-11`: Partial capture in progress (`2,460` files written by `33caa5cdf56943f28d261ca11aa95cdb`, not yet finalized with `.done.json`).
- **Autonomous Post-Settlement Research:**
  - `snapshots/`: `['2026-12-07.json']` only.
  - `post_settlement_receipts/`: `[]` (empty).
  - `ops_logs/` (under `docs/ml/forward_tracking/ops_logs`): `[]` (empty; baseline `DAY_01_2026-12-09` logs remain in their original location).
  - **Status:** Still waiting for a complete NSE session + `AlphaLens-Daily-Settlement-V2` run to trigger `run_post_settlement_research`.

---

## 6. Remaining Blockers & Seven-Day Unattended Readiness Verdict

### Remaining Blockers
1. **Unclosed Collector Run (`33caa5cdf56943f28d261ca11aa95cdb`):** PID `22648` has had no file/provider progress since `13:01:13.717 IST` and blocks `MultipleInstancesPolicy: IgnoreNew` while `Running`.
2. **Incomplete `2026-12-08` / `2026-12-11` / `2026-12-14` Sessions:** Settlement cannot run post-settlement research until a complete eligible session is finalized.
3. **`InteractiveToken` Logon & Modern Standby:** All tasks require an active/locked Windows user session (cannot run if signed out), and the laptop must remain on AC power overnight.
4. **EOD Watchlist (`AlphaLens-Private-EOD-Watchlist`):** Previously exited `1` with `DAILY_INDEPENDENT_CLOCK_UNAVAILABLE` / `scheduler_enabled: false`.

### Verdict: Is AlphaLens Safe for a 7-Day Unattended Test?
**NOT YET.** PostgreSQL (`15430`) and FastAPI (`8041`) now pass cold-start verification without Antigravity, and scheduled-task XMLs are clean, **but** unattended 7-day readiness cannot be claimed until:
1. Run `33caa5cdf56943f28d261ca11aa95cdb` either finishes cleanly or is explicitly cleared with operator approval.
2. One full live cycle (`20:30–22:30 IST` collection → `.done.json` → `23:30 IST` settlement → `post_settlement_receipts` + snapshot + evaluation + XAI + daily log) completes end-to-end.
