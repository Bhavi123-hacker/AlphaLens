# AlphaLens — Clock Preflight Remediation Report (2026-12-23)

**Report Timestamp:** `2026-12-23 10:39 IST`

---

## 1. Minimal Safe Fix Implemented (`.campaign-worktree`)
- **File Modified:** `workers/nse_market/operational.py`
  - Added `_guard_with_bounded_retry()` (`PREFLIGHT_CLOCK_MAX_ATTEMPTS = 3`, `PREFLIGHT_CLOCK_RETRY_SLEEP_SECONDS = 32.0`, `PREFLIGHT_CLOCK_DEADLINE_SECONDS = 90.0`).
  - Retries **only** on transient post-wake failures (`NTP_PACKET_REJECTED`, `NTP_TRANSPORT_TIMEOUT`, `NTP_DNS_RESOLUTION_FAILED`, `NTP_TRANSPORT_OS_ERROR`, `NTP_PROBE_DEADLINE_EXCEEDED`, `NTP_THREE_VALID_SAMPLES_REQUIRED`) and **only** when `collect or scheduled` is True, **before** any quota reservation (`.started.json`) or provider request (`Meter`).
  - **Never** retries genuine clock disagreement (`NTP_SOURCES_DISAGREE`, `NTP_SOURCE_INTERVALS_DO_NOT_OVERLAP`), offset violations (`NTP_OFFSET_OR_DISTANCE_REJECTED`), or clock discontinuities (`NTP_SAMPLE_CLOCK_DISCONTINUITY`, `CLOCK_CONTINUITY_*`).
  - Preserves **100%** of `quote_clock.py` limits (`MAX_RTT=0.100`, `MAX_WIDTH=0.100`, `MAX_DISAGREEMENT=0.020`, `3` samples × `2` independent sources).
  - Records `result["clock_preflight_retries"]` for full auditability.
- **Note on Live Scheduled Collector Path:** `D:\al-research\p28-worktree\workers\nse_market\operational.py` (used by `run-nse-collector-isolated.cmd`) was **not** modified without explicit operator approval.

## 2. Regression Tests Added & Executed
- **New Test File:** `tests/unit/test_preflight_clock_retry.py` (covers valid clock no-retry, all 6 transient reasons recovering, all 5 non-retryable reasons failing immediately, retry exhaustion, deadline exhaustion, and zero quota/request consumption on preflight failure).
- **Command Result:** `12` clock/operational/preflight/quota/accounting test files → **`179 passed in 35.00s` (`0` failed)**.
- **Full Suite Prior Baseline (`2026-12-23 10:34 IST`):** `2,299 passed, 20 skipped, 0 failed` (`PYTEST_EXIT_CODE=0`).
