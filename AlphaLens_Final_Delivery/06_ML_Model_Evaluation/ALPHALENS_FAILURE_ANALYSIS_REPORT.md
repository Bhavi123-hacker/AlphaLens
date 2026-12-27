# AlphaLens — Prediction Failure Analysis Report

**Report Date:** 2026-12-09 (17:29 IST)  
**Matured Horizon Evaluated:** `H=1` (`2026-12-07` → `2026-12-08`, `15` Top-15 research candidates)  
**Unmatured Horizons:** `H=5, 10, 20` (`PENDING`, excluded from failure labeling)

---

## 1. Outcome Classification Breakdown (`H=1`)

| Classification | Count | Definition |
|---|---:|---|
| `CORRECT_PROFITABLE` | 5 | `gross_return_pct > 0` and `net_return_pct > 0` |
| `CORRECT_DIR_POOR_NET` | 1 | `gross_return_pct > 0` but `net_return_pct <= 0` after `IndianEquityCostEngine` costs |
| `INCORRECT_DIRECTION` | 9 | `gross_return_pct <= 0` and `net_return_pct <= 0` |
| `PENDING` (`H=5/10/20`) | 15 / horizon | Awaiting future trading sessions |

---

## 2. Hypothesis Failure Category Distribution (`n = 10` Losing Predictions)

| Hypothesis Category | Count | Supporting Evidence Summary |
|---|---:|---|
| **Market-wide sell-off** | 8 | Equal-weighted NSE universe benchmark net return was **`-0.31%`** (`496` stocks) over the same `2026-12-07` → `2026-12-08` window. |
| **Poor calibration** | 1 | Positive gross return eroded below zero by statutory + slippage transaction costs. |
| **Volatility shock** | 1 | Elevated pre-entry volatility (`vol_20 >= 0.025` or `atr_14_rel >= 0.035`). |

*Note: All categories are diagnostic hypotheses, not established causal proofs.*

---

## 3. Condition-Wise Failure Patterns (95% Wilson Confidence Intervals)

| Condition | Sample (`n`) | Sufficient (`>= 5`) | Failure Rate | 95% Wilson CI | Mean Net Return |
|---|---:|---|---:|---|---:|
| High Volatility (`vol_20 >= 0.025`) | 7 | Yes | 71.4% | `[35.89%, 91.78%]` | -0.59% |
| Low Volatility (`vol_20 < 0.025`) | 8 | Yes | 62.5% | `[30.57%, 86.32%]` | -0.66% |
| Overbought RSI (`rsi_14 >= 65`) | 3 | **No (`< 5`)** | 100.0% | `[43.85%, 100.00%]` | -1.76% |
| Neutral/Oversold RSI (`rsi_14 < 65`) | 12 | Yes | 58.3% | `[31.95%, 80.67%]` | -0.34% |
