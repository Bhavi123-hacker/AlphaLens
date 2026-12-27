# AlphaLens — Remaining Work & Acceptance Checklist (22 December 2026)

## 1. Engineering Completion Remaining
- [x] Fix `start-postgres-p30.cmd` working directory (`D:\al-research\p28-worktree`) and verify PostgreSQL (`15430`) + FastAPI (`8041`) run via Windows Task Scheduler without Antigravity.
- [x] Verify `20/20` `.joblib` models load cleanly with unchanged hashes and `601` quarantined legacy outcomes preserved.
- [x] Verify targeted `pytest` (`53 passed in 11.54s`) and frontend `tsc -b && vite build` (`2,721` modules, `2.33s`).
- [ ] Verify one **uninterrupted** scheduled NSE collection (`20:30` / `21:30` / `22:30 IST`) emitting a successful `.done.json` and reaching `497/497` valid OHLCV.
- [ ] Verify one **production execution** of `AlphaLens-Daily-Settlement-V2` triggering `post_settlement_research.py` (`post_settlement_receipts/`, new snapshot, `evaluations/latest.json`, XAI refresh, `ops_logs/`).
- [ ] Resolve `AlphaLens-Private-EOD-Watchlist` `DAILY_DATE_CHANGED_OR_CLOCK_ROLLBACK` (`LastTaskResult: 1`) when operator approves investigating `p34-runtime`.
- [ ] Verify `AlphaLens-Local-Postgres` + `AlphaLens-Local-API` cold-start across an actual Windows reboot/re-logon.

## 2. Time-Gated Research & Acceptance Requirements (Not Engineering Defects)
- [ ] Accumulate `126` independent prospective trading dates (`0 / 126`).
- [ ] Accumulate `1,000` qualified matured outcomes per model (`0 / 1,000`; `601` legacy outcomes quarantined with `ZERO_OBSERVATIONS_CONTRIBUTED`).
- [ ] Mature `H=5`, `H=10`, and `H=20` snapshots from genuine future NSE sessions.
- [ ] Demonstrate directional accuracy `> 54%` and positive net excess alpha after transaction costs across future market regimes.

## 3. External Restrictions
- [ ] Commercial NSE/Upstox market-data redistribution license (currently private localhost research only).
- [ ] Optional `shap` library installation (currently using exact standardized linear attribution + cross-sectional median occlusion + OOS permutation importance).
