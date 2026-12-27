# AlphaLens — Daily Data Collection Reliability Remediation

**Audit Date:** 2026-12-08 (23:53 IST)  
**Repository:** `Bhavi123-hacker/AlphaLens`  
**Branch:** `alphalens-master-completion`  
**Worktree:** `D:\al-research\p28-worktree\.campaign-worktree`  

---

## 1. Complete Collection Lifecycle Audit

| Stage | Module / Artifact | Verified Behavior |
|---|---|---|
| **Scheduler** | Windows Task `AlphaLens-Private-NSE-Market-Research` (`task-activation.json`) | Registered, `Ready`, next scheduled run `2026-12-09 20:30:00 IST` (`cadence_ist = ["20:30", "21:30", "22:30"]`). |
| **Preflight** | `workers/nse_market/operational.py` (`_collection_preflight`) | Under `worker.lock`, validates NTP clock bounds (`guard()`), rejects future sessions, checks `clock_rollback`, enforces `max_runs_per_day = 3`, `max_requests_per_day = 1800`, and `cooldown_minutes = 60`. |
| **Quota Reservation** | `operational.py` (`*.started.json`) | Writes `<run_id>.started.json` reserving `600` requests **before** the first provider GET so crashed workers cannot erase daily reservations. |
| **Provider Backoff** | `workers/nse_market/engine.py` (`Meter.get()`) | Enforces per-run request ceiling (`600`), sleeps remaining `MAX(retry_at) - time.time()` (up to 60s) on provider backoff without bypassing rate limits. |
| **Batch Creation** | `workers/nse_market/daily.py` (`_run`) | Computes `observed = {row["key"] for row in frame["rows"] if row["session"] == str(session)}`, filters out identity exclusions, sorts `pending` by `(_attempted_target, latest_by_key, provider_key)`, and caps each run at `max_stocks = 250`. |
| **Session Completeness** | `daily.py` (`_timing`, `SESSION_NOT_COMPLETED`) | Verifies exchange `close_at < clock["lower_at"]` and next official open (`NEXT_OFFICIAL_OPEN_UNAVAILABLE` guard). Incomplete/open sessions return `SESSION_NOT_COMPLETED` with `0` API calls. |
| **Download & Persistence** | `daily.py` (`records / isin`) | Stores immutable `candles.json` + `response.json` receipts; rejects orphan raw `candles.json` without `response.json`. |
| **Receipt & Publication** | `daily-runs/*.json`, `operational/runs/*.done.json`, `market-view-latest.json` | Emits durable run receipts, updates `daily-latest.json` / `operational-latest.json`, and publishes `market-view-latest.json`. |
| **Retry & Recovery** | `daily.py` (`REPLAY` path) | When `pending == []`, enters `"state": "REPLAY"` with `api_calls = 0` and recovers scoring/publication without re-downloading. |

---

## 2. Updated Collection State Diagram

```mermaid
stateDiagram-v2
    [*] --> PREFLIGHT: Scheduler / Operator Trigger
    PREFLIGHT --> BLOCKED_CLOCK: NTP_OFFSET_OR_DISTANCE_REJECTED
    PREFLIGHT --> BLOCKED_QUOTA: len(same_day) >= 3 or reserved + 600 > 1800
    PREFLIGHT --> BLOCKED_COOLDOWN: remaining > 60s (or unscheduled)
    PREFLIGHT --> RESERVATION_WRITTEN: Write *.started.json (600 reqs)

    RESERVATION_WRITTEN --> IDENTITY_VALIDATION: _refresh_identities()
    IDENTITY_VALIDATION --> FAILED_ATTEMPT_BURNED: Stage Error (0 GETs, slot still counted)
    IDENTITY_VALIDATION --> BATCH_SELECTION: 497 eligible, 3 excluded

    BATCH_SELECTION --> REPLAY: pending == 0 (0 API calls)
    BATCH_SELECTION --> SESSION_GATE: pending > 0 (slice <= 250)
    SESSION_GATE --> SESSION_NOT_COMPLETED: close_at >= clock.lower_at
    SESSION_GATE --> COLLECTING: Meter.get() with backoff & 600 cap

    COLLECTING --> PARTIAL_CAPTURED: 250 captured, 247 pending
    COLLECTING --> FULL_CAPTURED: 497/497 eligible observed
    PARTIAL_CAPTURED --> BATCH_SELECTION: Next eligible slot (>=60m cooldown / next quota_day)
    FULL_CAPTURED --> [*]: Session Complete
    REPLAY --> [*]: Publication Recovered
```

---

## 3. Quota Accounting Audit (`2026-12-07` & `2026-12-08`)

| Run ID | `quota_day` | Started (UTC) | Started (IST) | Reserved | Actual Reqs | `done` State | What Happened |
|---|---|---|---:|---:|---:|---|---|
| `ea6caf729ce54d29` | `2026-12-07` | `2026-12-07T15:10:12Z` | `20:40 IST` | 600 | — | `FAILED` | Failed pre-fix |
| `2bfb62264ca54720` | `2026-12-07` | `2026-12-07T16:10:17Z` | `21:40 IST` | 600 | 504 | `CAPTURED` | Captured **Dec 4 Batch 1 (250)** |
| `3cc729b381f14713` | `2026-12-07` | `2026-12-07T17:10:44Z` | `22:40 IST` | 600 | — | `None` | Interrupted/no `.done.json` |
| `98112dbd790f4251` | **`2026-12-08`** | `2026-12-07T18:30:45Z` | **`2026-12-08 00:00:45 IST`** | **600** | **0** | **`FAILED`** | Crossed midnight IST (`18:30Z`), burned **Slot 1/3** on Dec 8 |
| `195b302dd1974856` | **`2026-12-08`** | `2026-12-08T10:51:06Z` | `16:21 IST` | 600 | 486 | `CAPTURED` | Captured **Dec 4 Batch 2 (247 -> 497/497)** (**Slot 2/3**) |
| `cc4cd90b69834ed4` | **`2026-12-08`** | `2026-12-08T11:54:04Z` | `17:24 IST` | 600 | 501 | `CAPTURED` | Captured **Dec 7 Batch 1 (250)** (**Slot 3/3**) |
| `5dfcaac88aaf4588` | `2026-12-08` | `2026-12-08T14:51:32Z` | `20:21 IST` | 0 | 0 | `FAILED` | Blocked at `PREFLIGHT`: `EXPANDED_DAILY_ATTEMPT_LIMIT` |
| `0c673b26de914331` | `2026-12-08` | `2026-12-08T18:18:50Z` | `23:48 IST` | 0 | 0 | `FAILED` | Dry-run blocked at `PREFLIGHT`: `DAILY_INDEPENDENT_CLOCK_UNAVAILABLE` (`NTP_OFFSET_OR_DISTANCE_REJECTED`) |

---

## 4. Why a Split Batch Cannot Finish Within Existing Daily Policy

1. **497 Eligible Securities Require 2 Runs Per Session (`max_stocks_per_run = 250`):** Every trading day needs 2 of the `3` daily runs (`250 + 247`).
2. **Backlog + Failed Attempt Collision:** Completing a prior day's Batch 2 (`1` run) + a new session (`2` runs) consumes **all `3 / 3` runs**. When a late `22:30 IST` retry or missed-trigger run crosses `00:00 IST` (`18:30 UTC`, as `98112dbd` did at `00:00:45 IST`) and fails after writing `.started.json`, it permanently burns `1 / 3` daily slots with `0` candles captured, leaving only `2` productive slots—insufficient to finish both carryover (`1` run) and a full 2-batch session (`2` runs).

---

## 5. Safe Quota-Compliant Recovery Strategy (No Limit Changes)

1. **Preserve All Guards:** Keep `max_runs_per_day = 3`, `max_requests_per_run = 600`, `max_requests_per_day = 1800`, `cooldown_minutes = 60`, and pre-GET `.started.json` reservations untouched.
2. **Dec 7 Batch 2 First on `2026-12-09`:** `daily.run(..., session=2026-12-07, collect=True)` automatically selects only the `247` uncollected eligible keys (`0` overlap with the `250` captured keys), leaving `2` remaining slots on `2026-12-09` for `2026-12-08` (`250 + 247`).
3. **Normal Schedule for Subsequent Sessions:** `AlphaLens-Private-NSE-Market-Research` runs at `20:30`, `21:30`, and `22:30 IST` (`60m` apart, never crossing `00:00 IST`), completing all `497` eligible securities in slots 1–2 and leaving slot 3 as a recovery/replay buffer.
4. **Zero-Cost Publication Recovery:** Once `pending == 0`, `REPLAY` mode recovers scoring and `market-view-latest.json` with `0` provider GETs.

---

## 6. Queued December 7 Batch Verification

Verified directly from `D:\al-research\p28-worktree\.local-data\nse-market-expansion\market-view-latest.json`:
- **Captured with valid `2026-12-07` OHLCV close:** `250`
- **Eligible Pending (`2026-12-07` Batch 2):** `247`
- **Quarantined Identity Exclusions:** `3` (`NSE_EQ|INE00HZ01011`, `NSE_EQ|INE00M901018`, `NSE_EQ|INE0CJD01029`)
- **Duplicate Overlap (Captured ∩ Pending):** `0`

---

## 7. Regression Tests & Actual Execution Results

Added [test_collection_reliability_remediation.py](file:///D:/al-research/p28-worktree/.campaign-worktree/tests/unit/test_collection_reliability_remediation.py):
- `test_interrupted_batch_preserves_daily_attempt_and_resumes`
- `test_quota_exhaustion_blocks_fourth_run_without_bypass`
- `test_duplicate_prevention_excludes_observed_and_quarantined`
- `test_recovery_replay_uses_zero_api_calls_when_complete`
- `test_incomplete_session_not_marked_complete_before_market_close`

Executed together with `test_nse_market_operational.py`:
- **`pytest tests/unit/test_collection_reliability_remediation.py tests/unit/test_nse_market_operational.py -q --tb=short` → `16 passed in 4.90s`** (`0` failed, `0` skipped).

---

## 8. Exact Remaining Blockers

1. **Daily Attempt Limit on `2026-12-08` (`EXPANDED_DAILY_ATTEMPT_LIMIT`):** `3 / 3` runs consumed on `quota_day = 2026-12-08`; resets on `2026-12-09`.
2. **`2026-12-07` Batch 2 (`247` eligible) & `2026-12-08` (`497` eligible):** Pending `2026-12-09` execution.
3. **Transient NTP Clock Jitter:** `0c673b26de914331a420b1311a88a9a3` observed `DAILY_INDEPENDENT_CLOCK_UNAVAILABLE` (`NTP_OFFSET_OR_DISTANCE_REJECTED`) at `23:48 IST` (safely rejected before `.started.json` reservation).
