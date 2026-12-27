# AlphaLens — Complete Autonomous Operations Health Audit

**Audit Timestamp:** `2026-12-14 12:38 IST` (`2026-12-14T07:08Z`)  
**Repository:** `Bhavi123-hacker/AlphaLens`  
**Branch / HEAD:** `alphalens-master-completion` @ `cbd19177a135fdd648dc40aa3df1b43df34c9290`  
**Worktree:** `D:\al-research\p28-worktree\.campaign-worktree`  
**Audit Mode:** Strictly **READ-ONLY** (no source, config, task, power, model, snapshot, or database modifications made)

---

## Executive Summary & Component Classification

| Component | Classification | Summary Evidence |
| :--- | :--- | :--- |
| **Git & Research Freeze Integrity** | **HEALTHY** | On `alphalens-master-completion` (`cbd19177...`); 55 uncommitted entries from prior approved cycles; all 20 `.joblib` models untouched (`mtime` `2026-12-08`); `601` legacy outcomes quarantined (`ZERO_OBSERVATIONS_CONTRIBUTED`). |
| **20 ML Model Artifacts & Inference** | **HEALTHY** | All `20/20` models load cleanly; `multi_model_execution_results.json` has `497` scored securities per horizon (`H=1/5/10/20`) as of `2026-12-07`. |
| **Dashboard & Authenticated API** | **DEGRADED** | `/nse-market` (`200`), `/api/v1/health` (`200`), `/api/v1/nse-market/forward-performance` (`200` auth / `401` unauth), and `/api/v1/nse-market/xai-failure-analysis` (`200` auth / `401` unauth) work when running, **but** `/api/v1/auth/quick-access` returns `404` and neither PostgreSQL (`15430`) nor FastAPI (`8041`) auto-starts without Antigravity/manual launch. |
| **PostgreSQL 17.11 (`15430`)** | **DEGRADED** | `LISTENING` on `127.0.0.1:15430` after Antigravity daemon restart (`task-12300`), **but** not registered to auto-start by scheduled task wrappers. |
| **Daily NSE Collection (`AlphaLens-Private-NSE-Market-Research`)** | **FAILED** | **Zero** `.done.json` completions between `2026-12-10` and `2026-12-14`. Last run (`13-12-2026 22:31:19`) exited with `-2147020576` (`0x800710E0`). Currently `Running` (`supervised_launcher` PIDs `2232`/`9100`, `launcher` PIDs `25696`/`22648`), `LogonType: InteractiveToken` (cannot run logged off). |
| **Daily Settlement (`AlphaLens-Daily-Settlement-V2`)** | **DEGRADED** | Ran at `14-12-2026 02:55:03` (3h25m late after wake) with `Last Result: 0`, **but** exited early with `MARKET_DATA_PENDING_OR_UNAVAILABLE` on Dec 10, 11, and 14 (`StartWhenAvailable` unset; `LogonType: InteractiveToken`). |
| **EOD Watchlist (`AlphaLens-Private-EOD-Watchlist`)** | **FAILED** | Last run `14-12-2026 12:32:28` exited with `Last Result: 1`; `DisallowStartIfOnBatteries: true`, `WakeToRun` unset, `LogonType: InteractiveToken`. |
| **Post-Settlement Research Hook (Snapshots / Outcomes / XAI / Reports)** | **IMPLEMENTED_NOT_YET_EXECUTED** | Code exists and is unit-tested, **but** `snapshots/` contains only `2026-12-07.json`, `post_settlement_receipts/` is empty (`[]`), and `ops_logs/` has only `DAY_01_2026-12-09` baseline files because Dec 10–14 settlement exited early before reaching the hook. |
| **NSE Market Data Freshness** | **DEGRADED** | Latest complete session is `2026-12-07` (`497/497`); `2026-12-08` remains `496/497` (`NSE_EQ|INE077P01034` still `close: None`); no sessions collected for Dec 9–14 due to laptop downtime/sleep. |
| **Forward Acceptance (126 dates / 1,000 outcomes)** | **BLOCKED_EXTERNAL** *(Time-Gated)* | `0/20` models accepted; `0/126` qualified dates and `0/1000` qualified outcomes; requires future NSE sessions and time maturation. |

---

## 1. Git & Research Freeze Integrity

- **Branch & Commit:** `alphalens-master-completion` at `cbd19177a135fdd648dc40aa3df1b43df34c9290`.
- **Working Tree:** `55` modified/untracked entries in `git status -s` from prior approved implementation/audit cycles (unchanged during this audit).
- **Model Artifacts (`data/models/`):** All `20/20` `.joblib` files exist, load cleanly, and retain `2026-12-08` timestamps (e.g., `HistGB_Classifier_H1.joblib` `sha256_16: e44dc8ce106bda97`, `HistGB_Classifier_H10.joblib` `1b17b543b3f3c163`, `HistGB_Classifier_H20.joblib` `fbe290abeddab1e4`). No unexpected retraining or weight modification detected.
- **Quarantined Legacy Outcomes:** `docs/ml/automated_model_acceptance_receipt.json` confirms `data/forecasts/matured_outcomes_ledger.db` preserves all `601` quarantined legacy records (`tier_2_quarantined_historical_outcomes.total_records: 601`, `contribution_to_acceptance: ZERO_OBSERVATIONS_CONTRIBUTED`, reason: missing exchange sessions `2026-10-26` and `2026-10-27`).

---

## 2. Windows Scheduled Tasks Health

| Task | State / Enabled | Triggers | Last Run Time & Result | Next Run Time | Action Script Exists | LogonType | WakeToRun / StartWhenAvailable / OnBatteries |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `AlphaLens-Private-NSE-Market-Research` | `Running` / True | `20:30`, `21:30`, `22:30` Daily | `13-12-2026 22:31:19` / **`-2147020576`** (`0x800710E0`) | `14-12-2026 20:30:00` | Yes (`run-nse-collector-isolated.cmd`) | `InteractiveToken` (**Interactive only**) | `WakeToRun: true`, `StartWhenAvailable: true`, `DisallowStartIfOnBatteries: false` |
| `AlphaLens-Daily-Settlement-V2` | `Ready` / True | `23:30` Daily | `14-12-2026 02:55:03` / `0` | `14-12-2026 23:30:00` | Yes (`run-daily-settlement-v2.cmd`) | `InteractiveToken` (**Interactive only**) | `WakeToRun: true`, `StartWhenAvailable: <empty>`, `DisallowStartIfOnBatteries: false` |
| `AlphaLens-Private-EOD-Watchlist` | `Ready` / True | `08:30` Daily | `14-12-2026 12:32:28` / **`1`** | `15-12-2026 08:30:00` | Yes (`p30-daily-update-patched.cmd`) | `InteractiveToken` (**Interactive only**) | `WakeToRun: <empty>`, `StartWhenAvailable: true`, `DisallowStartIfOnBatteries: true` |

- **Critical Findings:**
  - All three tasks use `LogonType: InteractiveToken`, meaning **none** can run when Windows is logged off.
  - `AlphaLens-Private-NSE-Market-Research` has active collector processes running (`supervised_launcher` PIDs `2232`, `9100`; `launcher` PIDs `25696`, `22648`), while its previous recorded result was `-2147020576` (task/session aborted).
  - `AlphaLens-Daily-Settlement-V2` ran 3h25m late (`02:55:03` instead of `23:30:00`) after wake, and has `StartWhenAvailable` unset.
  - `AlphaLens-Private-EOD-Watchlist` failed with exit code `1` at `14-12-2026 12:32:28` and is blocked on battery power (`DisallowStartIfOnBatteries: true`).

---

## 3. Laptop Availability & Dependencies

- **Power & Sleep (`powercfg /a`):** System uses `Standby (S0 Low Power Idle) Network Connected` (Modern Standby), plus `Hibernate` and `Fast Startup`. Traditional S1/S2/S3 sleep states are not supported.
- **PostgreSQL (`127.0.0.1:15430`) & FastAPI (`127.0.0.1:8041`):** Both were down after the system/session restart until Antigravity launched `task-12300` (PostgreSQL 17.11) and `task-12301` (FastAPI + React dashboard) at `12:33 IST`.
- **Script Dependencies:** Neither `run-nse-collector-isolated.cmd` nor `run-daily-settlement-v2.cmd` starts PostgreSQL or FastAPI. Collection/settlement scripts operate on local files/SQLite, so they do not require FastAPI, **but** the web dashboard (`8041`) and PostgreSQL (`15430`) do not remain available across reboots if Antigravity is closed.

---

## 4. Dashboard & API Health

| Endpoint | Method / Auth | HTTP Status | Observed Result |
| :--- | :--- | :--- | :--- |
| `/nse-market` | Live HTTP `127.0.0.1:8041` | `200` | React HTML shell (`len=773`) |
| `/api/v1/health` | Live HTTP `127.0.0.1:8041` | `200` | `backend: ALIVE`, `application_version: 0.1.0`, `api_version: p17.api.v1`, `production_ready: false` |
| `/api/v1/auth/quick-access` | Live HTTP `127.0.0.1:8041` | `404` | `{"error_code":"NOT_FOUND",...}` |
| `/api/v1/nse-market/forward-performance` | Unauth HTTP / Auth ASGI (`127.0.0.1`) | `401` / `200` | `401` unauthenticated; `200` authenticated (`len=58597`, `schema: alphalens.forward_performance_report.v1`, `latest_observed_session: 2026-12-08`) |
| `/api/v1/nse-market/xai-failure-analysis` | Unauth HTTP / Auth ASGI (`127.0.0.1`) | `401` / `200` | `401` unauthenticated; `200` authenticated (`len=659419`, includes `models_loaded`, `feature_names`, `shap_available`, `failure_pattern_analysis`, `model_comparison_oos`) |

---

## 5. Real NSE Data Health

- **Session Coverage (from `market_view` / SQLite):**
  - `2026-12-04`: `497` valid closes (`497/497` eligible).
  - `2026-12-07`: `497` valid closes (`497/497` eligible — latest complete session).
  - `2026-12-08`: `496` valid closes (`496/497` eligible).
  - `2026-12-10` to `2026-12-14`: **0** completed `.done.json` collection receipts.
- **Outstanding Security:** `NSE_EQ|INE077P01034` still has `close: None` for `2026-12-08` (latest valid bar is `2026-12-07`, `close: 958.0`).
- **Identity Exclusions:** 3 identity exclusions remain quarantined.

---

## 6. Automated Research Workflow Execution Evidence

- **Daily Settlement Receipts (`2026-12-10`, `2026-12-11`, `2026-12-14`):** All three recorded `status: MARKET_DATA_PENDING_OR_UNAVAILABLE` and `audit_summary: None`. Because `data_check["available"] == False`, `daily_settlement_workflow.py` returned early before invoking `run_post_settlement_research`.
- **Snapshots (`docs/ml/forward_tracking/snapshots/`):** Contains only `2026-12-07.json` (`41,188` bytes).
- **Post-Settlement Receipts:** `[]` (empty — **no** automated execution has occurred yet).
- **Operations Logs:** Contains only `DAY_01_2026-12-09_OPERATIONS_LOG.md` and `WEEK_01_2026-12-09_BASELINE_REPORT.md` (no automated `DAY_02+` daily or weekly logs).

---

## 7. Model & Prediction Health

- **Latest Multi-Model Inference (`docs/ml/multi_model_execution_results.json`):**
  - `as_of_session`: `2026-12-07`, `generated_at`: `2026-12-09T07:55:04.619366+00:00`.
  - `497` scored securities across all 4 horizons (`0` `INSUFFICIENT DATA`):
    - `H=1`: `0 BUY CANDIDATE`, `0 WATCH`, `497 AVOID`
    - `H=5`: `0 BUY CANDIDATE`, `1 WATCH`, `496 AVOID`
    - `H=10`: `1 BUY CANDIDATE`, `2 WATCH`, `494 AVOID`
    - `H=20`: `1 BUY CANDIDATE`, `3 WATCH`, `493 AVOID`
  - **Regime:** `HIGH_VOL_CHOPPY` (`recommended_equity_exposure: 0.3`).
  - **Freshness:** Predictions are stale relative to `2026-12-14` because no complete NSE session has been collected since `2026-12-07`.

---

## 8. Forward Performance & Acceptance Progress

From `docs/ml/forward_tracking/evaluations/latest.json` (`generated_at: 2026-12-09T11:33:45+00:00`):

- **`Horizon_1` (`2026-12-07` → `2026-12-08`, 1 snapshot, 1 evaluated session):**
  - **Benchmark (`NSE_ELIGIBLE_UNIVERSE_EQUAL_WEIGHT`, 496 stocks):** `+0.1118%` gross, `-0.314%` net.
  - **Research `Top 5` (`5/5` valid):** `-1.2109%` gross, `-1.6344%` net, `-1.3204%` excess, `20.0%` hit rate.
  - **Research `Top 10` (`10/10` valid):** `-0.0452%` gross, `-0.4707%` net, `-0.1567%` excess, `40.0%` hit rate.
  - **Research `Top 15` (`15/15` valid):** `-0.2013%` gross, `-0.6266%` net, `-0.3126%` excess, `33.33%` hit rate.
  - **`BUY_ONLY`:** `0` selected (never padded with `WATCH`/`AVOID`).
- **`Horizon_5`, `Horizon_10`, `Horizon_20`:** `0` evaluated sessions (`5/5`, `10/10`, `15/15` research candidates pending; `BUY_ONLY` has `0` at `H=5`, `1` pending at `H=10`, `1` pending at `H=20`).
- **Acceptance Progress (`automated_model_acceptance_receipt.json`):** `0/20` models independently accepted; `0/126` qualified trading dates; `0/1,000` qualified prospective outcomes per model (`601` legacy outcomes quarantined with zero credit). **No profitability claim can be made.**

---

## 9. Explicit Answers to the 9 Operational Questions

1. **Can AlphaLens run without Antigravity being open?**  
   **Partially / No for the Dashboard & DB.** Collection and settlement scheduled tasks invoke Python directly and do not depend on Antigravity, **but** PostgreSQL (`15430`) and FastAPI (`8041`) are currently started by Antigravity background daemons (`task-12300`, `task-12301`) and stop when Antigravity or the Windows session closes.  
   *Smallest fix:* Register a lightweight Windows startup/on-logon task (or Windows service) for PostgreSQL (`15430`) and `alphalens_api.local.cli` (`8041`) with explicit operator approval.

2. **Can it run when Windows is logged off?**  
   **No.** All three scheduled tasks use `LogonType: InteractiveToken` (`Interactive only`). If Windows is signed out, none of the tasks will launch.  
   *Smallest fix:* Switch the scheduled tasks to `S4U` / "Run whether user is logged on or not" (with explicit operator approval).

3. **Can it run when the laptop enters sleep or Modern Standby?**  
   **Unreliably / Degraded.** The laptop uses Modern Standby (`S0 Low Power Idle`) and Hibernate. `AlphaLens-Daily-Settlement-V2` ran 3h25m late (`02:55:03`) after wake, `AlphaLens-Private-NSE-Market-Research` recorded `-2147020576` (`0x800710E0`), and `AlphaLens-Private-EOD-Watchlist` has `WakeToRun` unset and `DisallowStartIfOnBatteries: true`.  
   *Smallest fix:* Keep the laptop plugged in, prevent Hibernate/sleep during the `20:00–00:30 IST` window, and set `StartWhenAvailable: true` on `AlphaLens-Daily-Settlement-V2`.

4. **Are PostgreSQL and FastAPI dependencies handled automatically?**  
   **No.** Neither `run-nse-collector-isolated.cmd` nor `run-daily-settlement-v2.cmd` checks or starts PostgreSQL (`15430`) or FastAPI (`8041`).  
   *Smallest fix:* Add a Windows service/startup task for PostgreSQL and FastAPI, or keep them decoupled if only CLI collection/settlement is needed overnight.

5. **Did collection and settlement actually execute successfully?**  
   **No for collection (Dec 10–14); Partial for settlement.** Zero collections completed since `2026-12-09` (`-2147020576` on Dec 13, and `2026-12-08` remains `496/497`). Settlement (`AlphaLens-Daily-Settlement-V2`) ran on Dec 10, 11, and 14 (`Last Result: 0`), but exited early with `MARKET_DATA_PENDING_OR_UNAVAILABLE` because collection had not completed.

6. **Did snapshot creation, outcome evaluation and XAI actually execute automatically?**  
   **No (`IMPLEMENTED_NOT_YET_EXECUTED`).** `snapshots/` still has only `2026-12-07.json`, `post_settlement_receipts/` is empty, and `daily_settlement_workflow.py` exited early before reaching the post-settlement hook.

7. **Are daily and weekly reports being generated automatically?**  
   **No (`IMPLEMENTED_NOT_YET_EXECUTED`).** Only `DAY_01_2026-12-09_OPERATIONS_LOG.md` and `WEEK_01_2026-12-09_BASELINE_REPORT.md` exist; no `DAY_02+` logs have been generated automatically.

8. **Is any manual intervention required?**  
   **Yes.** You must resolve why `AlphaLens-Private-NSE-Market-Research` failed/stalled across Dec 10–13, fix `AlphaLens-Private-EOD-Watchlist` (`Last Result: 1`), keep the laptop awake & logged in (or change `LogonType`), and verify `2026-12-08` (`NSE_EQ|INE077P01034`) / current-session collection completes so settlement can trigger the post-settlement hook.

9. **Is it safe to leave the system unattended for seven days?**  
   **No.** In its current state (Modern Standby/Hibernate, `InteractiveToken` logon requirement, failed/aborted collector runs `-2147020576`, exit-code-1 watchlist task, and no auto-start for PostgreSQL/FastAPI), leaving it unattended for 7 days will likely result in missed collections and zero automated forward-tracking progress.

---

## Final Concise Checklist

### Working
- `20/20` ML model artifacts preserved, loaded, and uncorrupted (`2026-12-08` freeze intact).
- `601` quarantined legacy outcomes preserved (`ZERO_OBSERVATIONS_CONTRIBUTED`).
- FastAPI + React dashboard (`127.0.0.1:8041`) and PostgreSQL (`127.0.0.1:15430`) are currently running and serving `/nse-market`, `/api/v1/health`, `/api/v1/nse-market/forward-performance`, and `/api/v1/nse-market/xai-failure-analysis`.
- Historical genuine NSE data through `2026-12-07` (`497/497`) and `2026-12-08` (`496/497`) is intact.
- Post-settlement research hook code (snapshots, H=1/5/10/20 evaluation, XAI, daily/weekly reports) is implemented.

### Not Working / Degraded
- Daily NSE collection has **0** completions from `2026-12-10` to `2026-12-14` (`Last Result: -2147020576`).
- `AlphaLens-Private-EOD-Watchlist` failed (`Last Result: 1`).
- Post-settlement research hook has **0** automated executions (`post_settlement_receipts/` empty; no `DAY_02+` logs).
- `LogonType: InteractiveToken` blocks all 3 tasks when logged off; Modern Standby/Hibernate delays/interrupts overnight runs.
- `/api/v1/auth/quick-access` returns `404`.
- PostgreSQL (`15430`) and FastAPI (`8041`) do not auto-start without Antigravity/manual launch.

### What You Personally Need To Do
1. **Approve Windows Task Scheduler updates** (if you want unattended operation): switch tasks from `InteractiveToken` to run-when-logged-off (`S4U`), set `StartWhenAvailable: true` on `AlphaLens-Daily-Settlement-V2`, and enable `WakeToRun` / AC-power consistency on `AlphaLens-Private-EOD-Watchlist`.
2. **Keep the laptop powered on, plugged in, and awake** during the `20:00–00:30 IST` collection + settlement window (or adjust Windows sleep/hibernate settings with your approval).
3. **Allow the collector (`AlphaLens-Private-NSE-Market-Research`) to finish cleanly** without interrupting/sleeping the machine, then verify `post_settlement_receipts/` and `ops_logs/` populate after the next `23:30 IST` settlement run.
4. **Approve a startup task/service** for PostgreSQL (`15430`) and FastAPI (`8041`) if you want the dashboard available without opening Antigravity.
