# AlphaLens — Daily Forward Recommendation Performance Report

**Report Date:** 2026-12-09 (17:26 IST)  
**Repository:** `Bhavi123-hacker/AlphaLens`  
**Branch:** `alphalens-master-completion`  
**Worktree:** `D:\al-research\p28-worktree\.campaign-worktree`  

---

## 1. Architecture Overview

The Daily Forward Recommendation Performance Tracker is an **additive diagnostic research layer** that preserves all existing 20 `.joblib` model artifacts, weights, thresholds, `BUY/WATCH/AVOID` rules, provider quotas, and the `601` quarantined legacy outcomes untouched.

1. **Immutable Snapshots (`workers/nse_market/forward_tracker.py` → `create_immutable_snapshot`):**
   - Persists write-once snapshots under `docs/ml/forward_tracking/snapshots/<session>.json` for `H=1, 5, 10, 20`.
   - Captures `research_candidates_top_15` and `buy_only_candidates` (without padding `BUY_ONLY` with `AVOID`/`WATCH`), signal-day close, scores, model agreement, model/config version, and eligible universe/exclusion provenance.
   - Never overwrites an existing session snapshot (`immutable_preserved = True`) and never reconstructs past predictions from today's rankings.
2. **Forward Evaluator (`evaluate_snapshots`):**
   - Aligns exit dates strictly by trading-session index `sessions[entry_idx + H]` using the authentic NSE session calendar (`H=1, 5, 10, 20`).
   - Uses `adjusted_close` when valid (`> 0`), else authentic unadjusted `close`; missing prices remain `PENDING` or `UNAVAILABLE` with explicit reasons—never interpolated or fabricated.
   - Deduplicates by `(signal_session, horizon_sessions, instrument_key)` so no duplicate outcome credit can occur.
3. **API & Dashboard (`apps/api/src/alphalens_api/nse_market.py`, `apps/web/src/components/ForwardPerformance.tsx`):**
   - `GET /api/v1/nse-market/forward-performance` serves `docs/ml/forward_tracking/evaluations/latest.json` (`200 OK`).
   - `ForwardPerformance.tsx` is mounted in `NseMarket.tsx` with `H=1/5/10/20` selector, `Top-Ranked Research Candidates` vs `Actual BUY-Only Recommendations` toggle, Top 5 / Top 10 / Top 15 table, individual stock outcomes, pending/unavailable status, and explicit diagnostic disclaimers.

---

## 2. Evaluation Formulas

- **Gross Return (%):**
  $$\text{GrossReturn}_{i} = \left(\frac{P_{\text{exit}, i} - P_{\text{entry}, i}}{P_{\text{entry}, i}}\right) \times 100$$
- **Transaction Cost (%):** Computed via `IndianEquityCostEngine.calculate_order` (brokerage, STT, NSE exchange fee, GST, stamp duty, SEBI fee, DP charge on sell, and 7 bps/leg slippage) on a ₹100,000 reference notional (`qty = max(1, int(100000 // P_entry))`).
- **Net Return (%):**
  $$\text{NetReturn}_{i} = \text{GrossReturn}_{i} - \text{CostPct}_{i}$$
- **Equal-Weighted Portfolio Top $K$ ($K \in \{5, 10, 15\}$):** Mean and median of `NetReturn` across valid `EVALUATED` stocks in `subset[:K]`, positive-return hit rate ($\text{NetReturn} > 0$), and excess return $\text{PortfolioNet} - \text{BenchmarkNet}$ against the equal-weighted eligible NSE universe over the exact same `(signal_session, exit_session)` window.

---

## 3. Initial Live Forward Evaluation Results (`2026-12-07` Snapshot)

- **Snapshot Created:** `docs/ml/forward_tracking/snapshots/2026-12-07.json` (`497` eligible universe, `3` identity exclusions).
- **Horizon `H=1` (`2026-12-07` → `2026-12-08`):**
  - **NSE Eligible Universe Benchmark (`496` valid stocks):** Gross `+0.1118%`, Net `-0.3140%`.
  - **Top 5 Research Candidates (`5/5` valid):** Avg Gross `-1.2109%`, Avg Net `-1.6344%`, Median Net `-1.4980%`, Hit Rate `20.0%`, Excess vs Benchmark `-1.3204%`.
  - **Actual `BUY_ONLY` (`Top 5/10/15`):** `0` BUY candidates issued for `H=1` on `2026-12-07` (never padded with `AVOID`).
- **Horizons `H=5, 10, 20`:** `exit_session = None`, status `PENDING` (`AWAITING_FUTURE_TRADING_SESSIONS`).

---

## 4. Verification & Test Results

- **New Unit Tests (`tests/unit/test_forward_performance_tracker.py`):** **`4 passed in 0.23s`** covering next-trading-session alignment, `H=5/10/20` alignment, Top 5/10/15, `BUY_ONLY` non-padding, missing prices (`UNAVAILABLE`), corporate actions (`ADJUSTED_CLOSE`), transaction costs, benchmark alignment, duplicate prevention, immutable snapshots, and no look-ahead (`PENDING`).
- **Complete `pytest` Suite (`pytest tests -q --tb=short`):** **`2,292 passed, 20 skipped, 0 failed`** in **`1,247.82s` (`0:20:47`)**.
- **Frontend Build (`apps/web`):** `npx tsc --noEmit && npm run build` (`tsc -b && vite build`) → **exited `0`, `2,720` modules, built in `2.17s`**.
- **Live API Check:** `GET /api/v1/nse-market/forward-performance` → **`200 OK`**.

---

## 5. Limitations & Governance

1. **Sample Size:** Only `1` trading session (`2026-12-07` → `2026-12-08` at `H=1`) has matured so far. Single-day results do **not** prove profitability.
2. **Time-Gated Model Acceptance:** Independent model acceptance (`126` trading dates and `1,000` qualified outcomes per model) remains **TIME-GATED** (`0` accepted models), and the `601` quarantined legacy outcomes remain untouched.
