# AlphaLens — 22 December 2026 Complete Project Status & Autonomous Operations Audit

**Audit Timestamp:** `2026-12-22 17:19 IST`  
**Repository:** `Bhavi123-hacker/AlphaLens`  
**Branch / HEAD:** `alphalens-master-completion` @ `cbd19177a135fdd648dc40aa3df1b43df34c9290`  
**Worktree:** `D:\al-research\p28-worktree\.campaign-worktree`  
**Audit Mode:** Strictly **READ-ONLY** (no processes started/stopped/terminated; no code, task, power, model, quota, or database changes)

---

## 1. Previous Stalled Collector Recovery (`33caa5cdf56943f28d261ca11aa95cdb`)

- **Termination Executed & Verified:** `schtasks /end /tn "AlphaLens-Private-NSE-Market-Research"` terminated `33caa5cdf56943f28d261ca11aa95cdb` at `2026-12-14T13:41:49+05:30` (`LastTaskResult: 3221225786` / `0xC000013A`).
- **PIDs `2232`, `9100`, `25696`, `22648`:** Verified **absent** (`0` matching processes running today).
- **Task State:** Returned to `Ready` (and subsequently ran again on Dec 14, 16, 19, 21).
- **Receipt & Quota Preservation:**
  - `33caa5cdf56943f28d261ca11aa95cdb.started.json`: **`True`** (intact; `quota_day: 2026-12-13`, `reserved_requests: 600`, `started_at: 2026-12-13T17:01:50.966900+00:00`).
  - `33caa5cdf56943f28d261ca11aa95cdb.done.json`: **`False`** (not fabricated).
  - `daily/2026-12-11` files: **`4,960` files** intact (including all `2,460` files written post-wake).
  - `providers.sqlite3` history: Intact and grew from `22,575` to `23,588` total attempts.

---

## 2. PostgreSQL & FastAPI Status

- **PostgreSQL 17.11 (`127.0.0.1:15430`):** **NOT RUNNING** (TCP port `15430` not listening; `0` `postgres.exe` processes active).
  - `AlphaLens-Local-Postgres` last ran `21-12-2026 22:09:28` and exited with **`LastTaskResult: 1`**.
  - `D:\al-research\p28-worktree\.local-data\p30-postgres\cluster\postmaster.pid` exists on disk pointing to stale PID `20192` (`2026-12-14 13:04:49 IST`), and `postgres.log` last logged on `2026-12-18 12:30:59 IST`.
- **FastAPI (`127.0.0.1:8041`):** **NOT RUNNING** (TCP port `8041` not listening; `0` `python.exe` processes active; `http://127.0.0.1:8041/nse-market` and `/api/v1/health` both fail to connect).
  - `AlphaLens-Local-API` last ran `21-12-2026 22:09:43` and exited with **`LastTaskResult: 3`** (because `start-api-local.cmd` waits 30s for `127.0.0.1:15430` and exits `3` when PostgreSQL fails to start).
- **Duplicate Processes / Survival Across Logon:** Zero duplicate processes; however, `AlphaLens-Local-Postgres` failed on Dec 21 logon/wake (`LastTaskResult: 1`), preventing `AlphaLens-Local-API` from starting.

---

## 3. Windows Scheduled Tasks Status

| Task Name | Registered | State | Last Run Time | Last Result | Next Run Time | LogonType | Limit | WakeToRun | StartWhenAvailable | DisallowBatteries | Action Succeeded? |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `AlphaLens-Local-Postgres` | Yes | `Ready` | `21-12-2026 22:09:28` | **`1`** | *(Logon)* | `Interactive` | `PT5M` | `False` | `True` | `False` | **No** (port `15430` down) |
| `AlphaLens-Local-API` | Yes | `Ready` | `21-12-2026 22:09:43` | **`3`** | *(Logon)* | `Interactive` | `PT0S` | `False` | `True` | `False` | **No** (blocked waiting for `15430`) |
| `AlphaLens-Private-NSE-Market-Research` | Yes | `Ready` | `21-12-2026 22:30:01` | **`267014`** (`0x41306`) | `22-12-2026 20:30:00` | `Interactive` | `PT2H` | `True` | `True` | `False` | **No** (terminated/incomplete) |
| `AlphaLens-Daily-Settlement-V2` | Yes | `Ready` | `21-12-2026 23:30:01` | `0` | `22-12-2026 23:30:00` | `Interactive` | `PT72H` | `True` | `True` | `False` | **Partial** (ran & wrote receipt, exited early: pending market data) |
| `AlphaLens-Private-EOD-Watchlist` | Yes | `Ready` | `22-12-2026 13:10:06` | **`1`** | `23-12-2026 08:30:00` | `Interactive` | `PT10M` | `True` | `True` | `True` | **No** (`DAILY_DATE_CHANGED_OR_CLOCK_ROLLBACK`) |

---

## 4. Genuine NSE Data Collection & Coverage

### 4.1 Latest Complete Session
- **Latest session with 100% eligible-universe coverage:** **`2026-12-07`** (`497 / 497` valid OHLCV, `0` invalid/empty).
- **Per-session genuine OHLCV counts (`2026-12-04` to `2026-12-22`):**
  - `2026-12-04`: `497` valid OHLCV (`0` invalid)
  - `2026-12-07`: `497` valid OHLCV (`0` invalid)
  - `2026-12-08`: `496` valid OHLCV (`0` invalid) — `NSE_EQ|INE077P01034` still **`False`** (`candles.json` absent)
  - `2026-12-11`: `496` valid OHLCV (`0` invalid)
  - `2026-12-15`: `250` valid OHLCV (Batch 1 only)
  - `2026-12-18`: `0` valid OHLCV (`1` empty directory)
  - `2026-12-21`: `250` valid OHLCV (Batch 1 only)

### 4.2 Collection Runs Since 14 December (`providers.sqlite3`: `23,588` total attempts = `23,586` `SUCCEEDED`, `2` `FAILED`, latest `2026-12-22T13:10:42+05:30`)
1. `5cabd1dfa4d141fe9f833d4b885a07dc` (`started_at: 2026-12-14T16:59:18Z`, `quota_day: 2026-12-14`, `reserved: 600`) → **No `.done.json`**.
2. `6b96c60da1bc4a71b86eaa0e45670e3e` (`started_at: 2026-12-16T05:00:32Z`, `quota_day: 2026-12-16`, `reserved: 600`) → **No `.done.json`**.
3. `5ef04ecc0a7343a1b876c1d622cd4f4e` (`started_at: 2026-12-19T05:00:14Z`, `quota_day: 2026-12-19`, `reserved: 600`) → `.done.json` `state: FAILED`, `error_code: EXPANDED_DATED_CALENDAR_REFRESH_REQUIRES_NEW_REVISION` (`completed_at: 2026-12-19T11:06:51Z`).
4. `beb9a770149c47eeb098dff3a246a3a1` (`started_at: 2026-12-19T17:03:31Z`, `quota_day: 2026-12-19`, `reserved: 600`) → **No `.done.json`**.
5. `2538ecefa036410b8c08be444a5b6fcd` (`completed_at: 2026-12-21T16:44:14Z`) → `.done.json` `state: FAILED`, `error_code: DAILY_INDEPENDENT_CLOCK_UNAVAILABLE` (`NTP_PACKET_REJECTED`).
6. `83e8559962894557b3d672b3401bd6ad` (`started_at: 2026-12-21T17:00:29Z`, `quota_day: 2026-12-21`, `reserved: 600`) → **No `.done.json`** (Task Scheduler ended with `267014`).

**Result:** **Zero** collection runs since Dec 14 produced a successful `.done.json` completion receipt, and **zero** sessions since `2026-12-07` reached `497/497` complete coverage.

---

## 5. Forward Recommendation Performance Tracker

- **Immutable Snapshots (`docs/ml/forward_tracking/snapshots/`):** **`1`** (`2026-12-07.json` only — unchanged since Dec 9).
- **`evaluations/latest.json` (`generated_at: 2026-12-09T11:33:45Z`, `latest_observed_session: 2026-12-08`):**
  - **`Horizon_1` (`2026-12-07` → `2026-12-08`, `1` evaluated session):**
    - Benchmark (`NSE_ELIGIBLE_UNIVERSE_EQUAL_WEIGHT`, 496 stocks): `+0.1118%` gross, `-0.314%` net.
    - Research `Top 5` (`5/5` valid): `-1.2109%` gross, `-1.6344%` net, `-1.3204%` excess, `20.0%` hit rate.
    - Research `Top 10` (`10/10` valid): `-0.0452%` gross, `-0.4707%` net, `-0.1567%` excess, `40.0%` hit rate.
    - Research `Top 15` (`15/15` valid): `-0.2013%` gross, `-0.6266%` net, `-0.3126%` excess, `33.33%` hit rate.
    - `BUY_ONLY`: `0` selected (never padded).
  - **`Horizon_5`, `Horizon_10`, `Horizon_20`:** `0` evaluated sessions (`5/5`, `10/10`, `15/15` research candidates pending; `BUY_ONLY` has `0` at H=5, `1` pending at H=10, `1` pending at H=20).

---

## 6. Explainable AI & Failure Analysis

- **In-Process Read-Only Verification (`/api/v1/nse-market/xai-failure-analysis` via ASGI `200 OK`):**
  - `models_loaded`: **`20`** (`shap_available: False` — uses exact standardized linear attribution for `Ridge`/`LogisticRegression`, cross-sectional median occlusion for `HistGB`/`RandomForest`, and OOS permutation importance).
  - `matured_evaluated_count`: **`15`** (`2026-12-07` H=1 Top-15), `matured_losing_count`: **`10`**.
  - `failure_category_distribution` (diagnostic hypotheses, not proven causes): `Market-wide sell-off`: `8`, `Poor calibration`: `1`, `Volatility shock`: `1`.
  - **Automatic XAI Refresh Status:** Has **NOT** run automatically in production since implementation (`post_settlement_receipts/` missing).

---

## 7. Post-Settlement Research Automation

- **Daily Settlement Receipts Since Dec 10:**
  - `2026-12-10`, `2026-12-11`, `2026-12-14`, `2026-12-15`, `2026-12-16`, `2026-12-21`: All `status: MARKET_DATA_PENDING_OR_UNAVAILABLE`, `audit_summary: None`, `post_settlement_research: None`.
  - `2026-12-19`: `status: MARKET_SESSION_WEEKEND_NON_TRADING`, `post_settlement_research: None`.
- **`post_settlement_receipts/` & `ops_logs/`:** Both **MISSING** under `docs/ml/forward_tracking/` (zero production executions of `post_settlement_research.py` have occurred; no `DAY_NN`, weekly, or 30-day reports generated).

---

## 8. Engineering, Application, Profitability & Academic Status

- **Git:** `alphalens-master-completion` @ `cbd19177a135fdd648dc40aa3df1b43df34c9290`, `62` uncommitted `git status -s` entries.
- **Models & Quarantine:** `20/20` `.joblib` artifacts intact; `601` legacy outcomes quarantined (`ZERO_OBSERVATIONS_CONTRIBUTED`).
- **Latest Recorded Test & Build Evidence (no Python source changes since HEAD `cbd19177`):**
  - Full `pytest tests -q --tb=short`: `2,296 passed, 20 skipped, 0 failed` (`825.55s`).
  - Post-settlement targeted suite: `30 passed` (`7.28s`).
  - Frontend (`apps/web`): `npx tsc --noEmit && npm run build` passed (`2,721` modules).
- **Profitability & Acceptance (`automated_model_acceptance_receipt.json`):**
  - **`0 / 20` models independently accepted** (`0 / 126` qualified trading dates, `0 / 1,000` qualified prospective outcomes per model).
  - Historical `HYBRID` backtests (`2026-07-02` to `2026-11-04`: `-20.14%` to `-33.49%` vs `-11.32%` benchmark) and 1-day `H=1` forward sample (`-1.6344%` net vs `-0.314%` benchmark) do **not** demonstrate positive net excess alpha or profitability.
