# AlphaLens — Seven-Day Operational Verification Plan

**Start Condition:** Laptop kept signed in (locked is fine), plugged into AC power, and awake during `20:00–00:30 IST`. Do **not** alter Windows power settings, quotas, cooldowns, or ML models.

| Day | Required Evidence to Record | Pass Criteria |
| :- | :--- | :--- |
| **Day 1** | `15430`/`8041` listeners, collector `.done.json`, `23:30` settlement receipt | Both services up without Antigravity; `497/497` valid OHLCV; `post_settlement_receipts/` + new snapshot + `DAY_NN` log created. |
| **Day 2** | Collector `.done.json`, settlement receipt, `evaluations/latest.json` | Zero `267014` / `NTP_PACKET_REJECTED` failures; `H=1` forward evaluation updated from Day 1 snapshot. |
| **Day 3** | Provider DB reconciliation, `ops_logs/`, `AlphaLens-Private-EOD-Watchlist` | `request_accounting` reconciles with `providers.sqlite3`; Watchlist exits `0` (or documented clock reason). |
| **Day 4** | Process check (no duplicates/stalls), disk free space (`>= 8.0 GiB`) | Single clean run per trigger; zero unclosed `.started.json` runs; PostgreSQL + FastAPI remain healthy. |
| **Day 5** | `H=5` maturity check (if Day 1 `H=5` reached), XAI refresh | Exact 5-session trading calendar alignment; XAI refreshes from stored prediction-time features. |
| **Day 6** | Reboot/logon cold-start check (manual operator check) | `AlphaLens-Local-Postgres` exits `0` and `AlphaLens-Local-API` binds `8041` (`200 ALIVE`) without Antigravity. |
| **Day 7** | Weekly report check, final 7-day summary | `7` consecutive valid logs/receipts, `0` fabricated prices, `601` quarantined outcomes untouched, `20` model hashes unchanged. |

**Rollback / Stop Rule:** If any collector run hangs >60 min without new `providers.sqlite3` attempts or file writes, stop and inspect before intervening; never delete `.started.json` receipts or alter quota reservations.
