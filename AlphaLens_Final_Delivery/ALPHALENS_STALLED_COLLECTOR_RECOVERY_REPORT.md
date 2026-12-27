# AlphaLens — Stalled Collector Recovery Report

**Report Timestamp:** `2026-12-14 13:42 IST`  
**Target Run:** `33caa5cdf56943f28d261ca11aa95cdb`  
**Scheduled Task:** `AlphaLens-Private-NSE-Market-Research`

---

## 1. Termination Timestamp & Action Executed
- **Termination Timestamp (IST):** `2026-12-14T13:41:49+05:30`
- **Action Executed:** `schtasks /end /tn "AlphaLens-Private-NSE-Market-Research"` → `SUCCESS: The scheduled task "AlphaLens-Private-NSE-Market-Research" has been terminated successfully.`

---

## 2. Processes Terminated & Ownership
- Prior to termination, the active supervised tree belonging to `AlphaLens-Private-NSE-Market-Research` / `run_id: 33caa5cdf56943f28d261ca11aa95cdb` (`launch_id: 0f4af02656074daa8840b87811546b3f`) was verified as:
  - `2232` (`venv\Scripts\python.exe -m workers.nse_market.supervised_launcher --config ...\market-workflow-500.json`)
  - `9100` (`C:\Program Files\Python312\python.exe -m workers.nse_market.supervised_launcher ...`, Job Object owner)
  - `25696` (`venv\Scripts\python.exe -m workers.nse_market.launcher ...`)
  - `22648` (`C:\Program Files\Python312\python.exe -m workers.nse_market.launcher ...`, active worker)
- Ending the task via `schtasks /end` terminated the entire process tree cleanly with Windows exit status `3221225786` (`0xC000013A`).

---

## 3. Descendant Exit & Clean Process State
- Post-termination inspection confirmed **zero** `workers.nse_market` Python processes remain running and **no** replacement or overlapping collector was started.

---

## 4. Scheduled Task Final State
- **Task Name:** `AlphaLens-Private-NSE-Market-Research`
- **State:** `Ready`
- **LastRunTime:** `13-12-2026 22:31:19`
- **LastTaskResult:** `3221225786` (`0xC000013A`, terminated via `schtasks /end`)
- **NextRunTime:** `14-12-2026 20:30:00`

---

## 5. Receipt, Quota & Data Preservation Confirmation
- **Started Receipt Preserved:** `33caa5cdf56943f28d261ca11aa95cdb.started.json` = **`True`** (untouched).
- **No Fabricated Completion Receipt:** `33caa5cdf56943f28d261ca11aa95cdb.done.json` = **`False`** (not created or fabricated).
- **600-Request Reservation Preserved:** `quota_day: 2026-12-13`, `reserved_requests: 600` (not transferred, refunded, reset, or reused; December 14 quota accounting untouched).
- **Captured Files & Provider DB Intact:**
  - `nse-market-expansion\daily\2026-12-11\`: **`4,960` files** preserved (including all `2,460` files written post-wake up to `13:01:13.717 IST`).
  - `providers.sqlite3` `attempts` count: **`22,575`** (unchanged).
- **Research Freeze Preserved:** All 20 ML models, 601 quarantined outcomes, historical records, power settings, and other scheduled tasks remain untouched.

---

## 6. Next Scheduled Trigger Eligibility
- **Eligible:** **Yes.** With `AlphaLens-Private-NSE-Market-Research` back in **`Ready`** state and zero active collector processes, the next scheduled trigger at **`2026-12-14 20:30:00 IST`** is eligible to execute cleanly under the `PT2H` timeout.
