# AlphaLens — Final Remaining Work (2026-12-22)

**As of:** `2026-12-22 21:44 IST`

## 1. Pending Live Operational Execution (Not Code Defects)
1. **Tonight's Collector Run (`AlphaLens-Private-NSE-Market-Research`, started `21:43:25 IST`):** Confirm clean `.done.json` and `497/497` valid OHLCV completion.
2. **Tonight's Settlement & Post-Settlement Hook (`23:30 IST`):** Confirm `daily_settlement_receipt_2026-12-22.json` includes `post_settlement_research`, creates `docs/ml/forward_tracking/post_settlement_receipt_<session>.json`, creates a new snapshot, updates `evaluations/latest.json`, refreshes XAI, and writes a `DAY_NN` log.
3. **Full Pytest Suite Clean Run (Uninterrupted):** Re-run full `pytest tests -q --tb=short` while the laptop is awake (previous run stalled at ~51% / `tests/unit` interrupted by 3h40m sleep).
4. **Seven-Day Unattended Test:** Complete 7 consecutive days of evidence with the laptop signed in and plugged into AC power.
5. **Post-Reboot Logon Verification:** Verify `AlphaLens-Local-Postgres` and `AlphaLens-Local-API` auto-start after an actual Windows reboot/logon without Antigravity.
6. **`AlphaLens-Private-EOD-Watchlist`:** Optional operator decision on `DAILY_DATE_CHANGED_OR_CLOCK_ROLLBACK` / `scheduler_enabled: false`.

## 2. Time-Gated Research & External Limits
- `126` independent prospective trading dates (`0/126`) and `1,000` qualified outcomes per model (`0/1,000`; `601` legacy outcomes quarantined with `ZERO_OBSERVATIONS_CONTRIBUTED`).
- Profitability remains **not proven** (`HYBRID` backtests `-20.14%` to `-33.49%`; Dec 7 `H=1` Top-5 `-1.6344%` net vs `-0.3140%` benchmark).
- Private localhost research only (commercial NSE/Upstox redistribution license required for public/commercial use).
