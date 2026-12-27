# AlphaLens — Midnight IST Quota Reservation Incident Analysis

**Audit Date:** 2026-12-09 (00:05 IST)  
**Incident Run ID:** `98112dbd790f4251a242d21b75f63c4e`  
**Production Behavior:** Unchanged (audit-only; all provider limits preserved).

---

## 1. Executive Finding: `98112dbd790f4251` Was **NOT** a Zero-Request Run

1. **Timezone Consistency (`Asia/Kolkata`):**
   - `workers/providers/daily_clock.py` (`_checked_receipt`, lines 83–89) computes `session_date` using `ZoneInfo("Asia/Kolkata")` and enforces `lower.astimezone(ist).date() == local.astimezone(ist).date() == upper.astimezone(ist).date()`.
   - `workers/nse_market/operational.py` (line 283) anchors `quota_day` to `clock["session_date"]` (IST) when writing `<run_id>.started.json`.
   - Run `98112dbd790f4251` started at `2026-12-07T18:30:45.754735+00:00`, which is **`2026-12-08 00:00:45 IST`**. Assigning `quota_day = "2026-12-08"` was timezone-accurate.
2. **Actual Provider Requests Made (`providers.sqlite3` Proof):**
   - Although `98112dbd790f4251.done.json` recorded `"source_requests_last_run": null` and `"error_code": "PROVIDER_CLOCK_OR_BACKOFF_GUARD"` (because `operational.py` catches `ValueError` at line 373 without recording `meter.calls`), querying `D:\al-research\p28-runtime\provider-state\providers.sqlite3` across the run's execution window (`2026-12-07T18:30:45Z` to `18:59:10Z`) proves **`9` actual provider requests were executed** (`8` `SUCCEEDED`, `1` `FAILED`).
   - Therefore, **refunding `98112dbd790f4251` would violate provider-limit safety**.

---

## 2. State & Accounting Distinction

| Run Classification | `.started.json` Written? | `reserved_requests` | `source_requests_last_run` in `.done.json` | Counts Against `max_runs_per_day = 3`? |
|---|---|---:|---|---|
| **Preflight-Rejected Run** (`EXPANDED_DAILY_ATTEMPT_LIMIT`, `DAILY_INDEPENDENT_CLOCK_UNAVAILABLE`, `DAILY_IST_DATE_BOUNDS_DISAGREE`) | **No** | `0` | `0` | **No** |
| **Completed Run** (`CAPTURED` / `REPLAY`) | **Yes** | `600` | Actual `outcome["api_calls"]` | **Yes** |
| **Failed Run (Post-Reservation)** | **Yes** | `600` | `null` (gap: `meter.calls` not persisted on exception) | **Yes** (must remain counted unless `meter.calls == 0` is provably persisted) |
| **Crashed Run** (`.started.json` without `.done.json`) | **Yes** | `600` | N/A (no `.done.json`) | **Yes** (prevents crash-loop quota bypass) |

---

## 3. Safe Zero-Request Reconciliation Rule (Design Recommendation Only)

Production quota behavior was **not** modified. Any future reconciliation of a failed run's `reserved_requests` is safe **only if all 3 invariants hold**:
1. `operational.py` persists `source_requests_last_run = meter.calls` in `.done.json` inside the `except` block (immutable audit trail).
2. A failed run's `.done.json` proves **`source_requests_last_run == 0`** AND **`providers.sqlite3` confirms `0` attempts** during `[started_at, completed_at]`.
3. Crashed runs (missing `.done.json`) and any failed run with `source_requests_last_run > 0` or `null` are **never** refunded.

---

## 4. Regression Tests & Execution Results

Added [test_midnight_quota_safety.py](file:///D:/al-research/p28-worktree/.campaign-worktree/tests/unit/test_midnight_quota_safety.py):
- `test_run_starting_before_midnight_ist_and_finishing_after_midnight_ist`: Verifies a run starting at `23:59:50 IST` (`18:29:50Z`) and finishing after midnight anchors `quota_day` to `2026-12-07` (`Asia/Kolkata`), never UTC and never double-charged.
- `test_ist_midnight_straddle_in_clock_bounds_rejected_at_preflight`: Verifies `daily_clock._checked_receipt` rejects `23:59:59 IST`–`00:00:01 IST` straddles with `DAILY_IST_DATE_BOUNDS_DISAGREE`.
- `test_crash_recovery_preserves_started_reservation_and_counts_against_quota`: Verifies a crashed `.started.json` preserves its `600` reservation and `1/3` slot, while a preflight-rejected 4th run writes no `.started.json`.

Executed with `test_collection_reliability_remediation.py` and `test_nse_market_operational.py`:
- **`pytest tests/unit/test_midnight_quota_safety.py tests/unit/test_collection_reliability_remediation.py tests/unit/test_nse_market_operational.py -q --tb=short` → `19 passed in 6.94s`** (`0` failed, `0` skipped).
