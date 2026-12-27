# AlphaLens — Forward Tracking & XAI Verification (2026-12-22)

## 1. Forward Performance Tracker (`GET /api/v1/nse-market/forward-performance` → `HTTP 200`)
- **Immutable Snapshot:** `docs/ml/forward_tracking/snapshots/2026-12-07.json` preserved (`1` snapshot; zero overwrites).
- **Independent Dec 7 `H=1` (`2026-12-07` → `2026-12-08`) Recalculation:**
  - `NSE_EQ|INE001E01012`: `377.85` → `380.55` (`+0.7146%` gross)
  - `NSE_EQ|INE002L01015`: `54.40` → `53.82` (`-1.0662%` gross)
  - `NSE_EQ|INE004A01022`: `689.60` → `676.20` (`-1.9432%` gross)
  - `NSE_EQ|INE006Z01016`: `204.00` → `198.52` (`-2.6863%` gross)
  - `NSE_EQ|INE007A01025`: `3940.40` → `3898.10` (`-1.0735%` gross)
  - **Mean Gross Return:** **`-1.2109%`** == stored **`-1.2109%`** (exact match).
  - **Stored Net Return:** **`-1.6344%`** vs equal-weight benchmark **`-0.3140%`** (`496` stocks); `BUY_ONLY`: **`0`** (never padded).
- **`H=5`, `H=10`, `H=20`:** Remain `PENDING` (`0` evaluated sessions).
- **Post-Settlement Hook Fix:** `scripts/daily_settlement_workflow.py` now persists `post_settlement_research` back to `daily_settlement_receipt_<session>.json`. Zero production `post_settlement_receipt_*.json` files exist yet (awaiting tonight's `23:30 IST` settlement after a complete session).

## 2. Explainable AI & Failure Analysis (`GET /api/v1/nse-market/xai-failure-analysis` → `HTTP 200`)
- **`models_loaded`:** `20` | **`shap_available`:** `False` (uses exact standardized linear attribution for `Ridge`/`LogisticRegression`, cross-sectional median occlusion for `HistGB`/`RandomForest`, and OOS permutation importance).
- **`matured_evaluated_count`:** `15` | **`matured_losing_count`:** `10`.
- **Diagnostic Hypotheses (not proven causes):** `Market-wide sell-off`: `8`, `Poor calibration`: `1`, `Volatility shock`: `1`.
