# AlphaLens — End-to-End Execution Evidence (2026-12-22)

**Captured:** `2026-12-22 21:44 IST`

## 1. Live Services & Sleep/Wake Survival
- `127.0.0.1:15430` (`Listen`, PID `17476`, `AlphaLens-Local-Postgres`, `LastResult: 0`) — verified at `17:25 IST` and **still listening at `21:43:47 IST`** after 3h40m sleep/wake.
- `127.0.0.1:8041` (`Listen`, PID `23940`, `AlphaLens-Local-API`, `LastResult: 0`) — `/api/v1/health` `HTTP 200`, `/nse-market` `HTTP 200` — **still listening at `21:43:47 IST`**.

## 2. Live API Endpoints Verified (Authenticated ASGI on `127.0.0.1`)
- `GET /api/v1/health` → `HTTP 200` (`len=621`, `"backend":"ALIVE"`)
- `GET /api/v1/nse-market/models` → `HTTP 200` (`20` models)
- `GET /api/v1/nse-market/models/rankings?horizon=5` → `HTTP 200` (`as_of_session: 2026-12-07`, `staleness_days: 15`, `is_stale: True`, `top_5: 5`, `top_10: 10`, `top_20: 20`)
- `GET /api/v1/nse-market/position-scenario` (`INE001E01012` stale `>7d`) → `HTTP 422` (`PERSONAL_RECORD_VALIDATION_FAILED`, fail-closed)
- `GET /api/v1/nse-market/position-scenario` (`INVALID`) → `HTTP 422` (`INVALID_REQUEST`)
- `GET /api/v1/nse-market/forward-performance` → `HTTP 200` (`len=58597`)
- `GET /api/v1/nse-market/xai-failure-analysis` → `HTTP 200` (`len=659419`)

## 3. Tests & Frontend Build Executed on `2026-12-22`
- **Targeted Regression Suite (`9` unit files):** **`53 passed in 12.08s`** (`0` failed).
- **Frontend Build (`apps/web`: `tsc -b && vite build`):** **PASS (`2,721` modules, `2.33s`)**.
- **Full `pytest tests -q --tb=short`:** Reached `~51%` (`~1,180+` passed, `0` failures) before hanging >12m and was cancelled.
- **`pytest tests/unit -q --tb=short`:** Reached `~20%` (`1` failure observed before sleep/wake interruption at `3h40m`) and was cancelled. *(Honest disclosure: full suite did not complete cleanly in this session.)*

## 4. Tonight's Live Collector Execution (`2026-12-22 21:43:25 IST`)
- `AlphaLens-Private-NSE-Market-Research`: **`State=Running`**, `LastRun=22-12-2026 21:43:25` (`LastResult=2147946720` prior to launch).
- Completion `.done.json`, `23:30 IST` settlement, and `post_settlement_research.py` production receipt are **PENDING** completion of tonight's live run.
