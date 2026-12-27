# AlphaLens — Component Verification Matrix (22 December 2026)

| Component | Status | Evidence | Remaining Work |
| :--- | :--- | :--- | :--- |
| **PostgreSQL** | **VERIFIED WORKING** | `127.0.0.1:15430 Listen` (PID `17476`), `owned_postgres_running: true`, `LastTaskResult: 0` via `AlphaLens-Local-Postgres`. | Verify survival across next reboot/logon. |
| **FastAPI** | **VERIFIED WORKING** | `127.0.0.1:8041 Listen` (PID `23940`), `/api/v1/health` → `HTTP 200` (`ALIVE`), zero duplicates. | Verify survival across next reboot/logon. |
| **Dashboard** | **VERIFIED WORKING** | `/nse-market` → `HTTP 200`; `tsc -b && vite build` passed (`2,721` modules, `2.33s`). | None for UI build. |
| **Windows startup automation** | **PARTIAL** | `AlphaLens-Local-Postgres` & `AlphaLens-Local-API` work via Task Scheduler without Antigravity. | Verify post-reboot `AtLogOn` cold start; `InteractiveToken` requires signed-in session. |
| **NSE collection** | **PARTIAL** | `providers.sqlite3`: `23,588` attempts (`23,586` `SUCCEEDED`); `2026-12-21` has `250` valid OHLCV. | `0` clean `.done.json` completions since Dec 14 (`267014`, `NTP_PACKET_REJECTED`, calendar refresh). |
| **Market data completeness** | **PARTIAL** | `2026-12-04` (`497/497`), `2026-12-07` (`497/497`), `2026-12-08` (`496/497`), `2026-12-11` (`496/497`), `2026-12-15` (`250`), `2026-12-18` (`0`), `2026-12-21` (`250`). | Complete missing sessions & retry `NSE_EQ|INE077P01034` (`2026-12-08`). |
| **Daily settlement** | **PARTIAL** | `AlphaLens-Daily-Settlement-V2` runs cleanly (`LastTaskResult: 0` on Dec 21). | Correctly exited early (`MARKET_DATA_PENDING_OR_UNAVAILABLE`) waiting for complete data. |
| **Post-settlement automation** | **NOT VERIFIED** *(Unproven in Prod)* | Unit tests pass (`53 passed` suite includes `test_post_settlement_automation.py`). | `post_settlement_receipts/` and `ops_logs/` are missing (`0` production executions). |
| **20 ML models** | **VERIFIED WORKING** | `20/20` `.joblib` models load cleanly; SHA-256 hashes unchanged since Dec 8. | Forward statistical acceptance (`0/20` accepted). |
| **Stock recommendations** | **VERIFIED WORKING** | `multi_model_execution_results.json` scores `497` securities across `H=1/5/10/20` (as of `2026-12-07`). | Fresh inference pending newer complete NSE session. |
| **Top 5/10/15/20 rankings** | **VERIFIED WORKING** | Top 5/10/15/20 & `BUY`/`WATCH`/`AVOID` verified across all 4 horizons (`test_ai_recommendations.py` passed). | Refresh after newer complete session. |
| **Forward tracker** | **VERIFIED WORKING** *(Logic)* | `/forward-performance` → `200 OK`; Dec 7 `H=1` gross mean independently reproduced (`-1.2109% == -1.2109%`). | Accumulate new snapshots after `2026-12-07`. |
| **XAI** | **PARTIAL** | `/xai-failure-analysis` → `200 OK` (`20` models, `15` evaluated, `10` losing). | `shap` not installed (`shap_available: False`); automatic refresh pending settlement. |
| **Backtesting** | **VERIFIED WORKING** | Chronological walk-forward backtests with costs completed and documented. | Negative `HYBRID` excess returns remain an honest research result. |
| **Research acceptance** | **TIME-GATED** | `0/20` models accepted (`0/126` dates, `0/1,000` outcomes; `601` quarantined with `0` credit). | Accumulate 126 trading dates & 1,000 qualified outcomes/model. |
| **Profitability evidence** | **BLOCKED** *(Unproven / Negative)* | `HYBRID` backtests `-20.14%` to `-33.49%` vs `-11.32%`; Dec 7 `H=1` Top-5 `-1.6344%` net vs `-0.3140%`. | Not proven profitable. |
| **Seven-day unattended operation** | **BLOCKED** | Not yet proven across 7 consecutive unattended days; `InteractiveToken` & sleep interruptions remain. | Complete 7-day verification plan below. |
| **Private deployment/security** | **VERIFIED WORKING** | Localhost-only (`127.0.0.1`), `401` unauthenticated, `403` non-loopback, no public exposure. | Commercial licensing required for any non-private use. |
