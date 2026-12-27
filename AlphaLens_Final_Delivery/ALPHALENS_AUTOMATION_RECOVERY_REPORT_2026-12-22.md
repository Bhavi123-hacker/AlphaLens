# AlphaLens — Automation Recovery Report (2026-12-22)

**Snapshot Time:** `2026-12-22 21:44 IST`

| Task Name | State | Last Run Time | Last Result | Status & Findings |
| :--- | :--- | :--- | :--- | :--- |
| `AlphaLens-Local-Postgres` | `Ready` | `22-12-2026 17:25:19` | **`0`** | **RECOVERED** (fixed `start-postgres-p30.cmd` CWD to `D:\al-research\p28-worktree`; PID `17476` survived sleep/wake). |
| `AlphaLens-Local-API` | `Ready` | `22-12-2026 17:40:01` | **`0`** | **RECOVERED** (reloaded with live staleness fix; PID `23940` survived sleep/wake). |
| `AlphaLens-Private-NSE-Market-Research` | **`Running`** | `22-12-2026 21:43:25` | `2147946720` *(prior)* | **ACTIVE TONIGHT** (currently executing under `PT2H` limit; awaiting `.done.json`). |
| `AlphaLens-Daily-Settlement-V2` | `Ready` | `21-12-2026 23:30:01` | **`0`** | **HEALTHY GUARD** (next run `22-12-2026 23:30 IST`; `daily_settlement_workflow.py` now persists `post_settlement_research` into settlement receipt). |
| `AlphaLens-Private-EOD-Watchlist` | `Ready` | `22-12-2026 13:10:06` | **`1`** | **PROTECTIVE REJECTION** (`DAILY_DATE_CHANGED_OR_CLOCK_ROLLBACK`; `scheduler_enabled: false`). |

**InteractiveToken Dependency:** All 5 tasks require a signed-in Windows session (locked is fine). `S4U` is unsuitable because Upstox and PostgreSQL rely on Windows Credential Manager (`CredRead`). Power settings were **not** modified.
