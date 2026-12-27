# AlphaLens — Clock Preflight Root Cause Report (2026-12-23)

**Report Timestamp:** `2026-12-23 10:39 IST`  
**Repository:** `Bhavi123-hacker/AlphaLens` (`alphalens-master-completion`)

---

## 1. Confirmed Root Causes
1. **Shared Validation Code Path:** Both `AlphaLens-Private-NSE-Market-Research` (`workers/nse_market/operational.py`) and `AlphaLens-Private-EOD-Watchlist` (`workers/providers/daily.py:73`) call the **exact same `daily_clock.guard()` → `quote_clock.recent()`** implementation.
2. **Tight `MAX_RTT = 0.100s` Ceiling vs. Normal Awake RTT:** Live read-only probing (`2026-12-23 10:36 IST`) measured:
   - `time.windows.com`: `rtt = 0.0307–0.0344s` (`lo=0.1240..0.1274`, `hi=0.1802..0.1810`)
   - `time.google.com`: **`rtt = 0.0786–0.0812s`** (**~81% of `MAX_RTT = 0.100s` even when fully awake!**)
3. **Catch-All `NTP_PACKET_REJECTED` & Zero Post-Wake Retries:**
   - In `workers/providers/quote_clock.py:113-126`, `decode()` bundles transient high RTT (`elapsed > 0.100s`) into the same `NTP_PACKET_REJECTED` error as malformed packets, bad nonces, and invalid stratum.
   - `probe()` (`quote_clock.py:180`) retries **only** on `TimeoutError`, never on transient post-wake latency spikes.
   - `operational.py` called `guard()` **once** with zero retry/backoff; `quote_clock.recent()` caches failure for `MAX_AGE = 30.0s` (`automatic_retry_before_cadence: false`).
4. **Evidence From Both Failed Runs & Watchlist Success:**
   - `49a61031c46845fc9810d766f9cc071c` (`2026-12-22 21:44:23 IST`): `DAILY_INDEPENDENT_CLOCK_UNAVAILABLE` (`NTP_PACKET_REJECTED`), `0` provider requests.
   - `04992599c6d94467b2d286069b92fde0` (`2026-12-23 10:17:13 IST`): `DAILY_INDEPENDENT_CLOCK_UNAVAILABLE` (`NTP_PACKET_REJECTED`), `0` provider requests.
   - **5 minutes later (`2026-12-23 10:22:53 IST`)**, `AlphaLens-Private-EOD-Watchlist` ran the same `daily_clock.guard()` and passed cleanly (`INDEPENDENT_DATE_BOUNDS_AGREE`, `time.google.com` RTT `0.077–0.080s`, `2/2` Upstox API calls `SUCCEEDED`).
5. **CRITICAL WORKTREE DEPLOYMENT FINDING:**
   - `D:\al-research\p28-worktree\scripts\windows\run-nse-collector-isolated.cmd` runs from **`D:\al-research\p28-worktree`** (`PYTHONPATH=%CD%;...`), **NOT** `D:\al-research\p28-worktree\.campaign-worktree`!
   - The live scheduled collector currently executes `D:\al-research\p28-worktree\workers\nse_market\operational.py` (`509` lines, bare `clock = guard()` at line `265`). Deploying the `.campaign-worktree` fix to `p28-worktree` requires explicit operator approval.
