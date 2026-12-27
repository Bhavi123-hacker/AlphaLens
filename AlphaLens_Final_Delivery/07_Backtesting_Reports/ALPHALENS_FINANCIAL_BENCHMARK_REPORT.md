# AlphaLens — Financial Benchmark & Risk-Adjusted Performance Report

**Audit Date:** 2026-12-08  
**Backtest Period (`docs/ml/portfolio_backtest_results.json`):** `2026-07-02` to `2026-11-04` (`85` sessions, `₹100,000.0` starting capital).  
**Prospective Regime Snapshot (`docs/ml/multi_model_execution_results.json`):** `2026-12-04` (`497` scored securities).

---

## 1. Strategy vs Benchmark Comparison (`2026-07-02` to `2026-11-04`)

| Strategy | Top-K | Horizon | Cost Model | Final Equity (₹) | Total Net Return | Max Drawdown | Sharpe Ratio | Win Rate | Profit Factor |
|---|---:|---|---|---:|---:|---:|---:|---:|---:|
| HYBRID | 5 | T+5 | 0.0 bps | 74,402.30 | -25.60% | 25.60% | -4.95 | 31.2% | 0.15 |
| HYBRID | 5 | T+5 | 20.0 bps | 72,012.82 | -27.99% | 27.99% | -5.46 | 25.0% | 0.12 |
| HYBRID | 5 | T+5 | 30.8 bps | 70,752.61 | -29.25% | 29.25% | -5.74 | 25.0% | 0.11 |
| HYBRID | 10 | T+5 | 30.8 bps | 75,294.04 | -24.71% | 24.71% | -6.10 | 25.0% | 0.09 |
| HYBRID | 20 | T+5 | 30.8 bps | 79,864.93 | -20.14% | 20.14% | -5.83 | 25.0% | 0.14 |
| HYBRID | 10 | T+1 | 30.8 bps | 66,512.53 | -33.49% | 33.49% | -5.23 | 38.1% | 0.45 |
| HYBRID | 10 | T+10 | 30.8 bps | 78,835.81 | -21.16% | 21.16% | -5.01 | 12.5% | 0.06 |
| TECHNICAL_ONLY | 10 | T+5 | 30.8 bps | 87,013.35 | -12.99% | 13.18% | -2.90 | 37.5% | 0.34 |
| MOMENTUM_ONLY | 10 | T+5 | 30.8 bps | 76,319.41 | -23.68% | 23.68% | -7.28 | 12.5% | 0.08 |
| RANDOM | 10 | T+5 | 30.8 bps | 89,332.33 | -10.67% | 12.27% | -3.18 | 43.8% | 0.38 |
| **UNIVERSE_EQUAL_WEIGHT** | **500** | **T+5** | **30.8 bps** | **88,679.74** | **-11.32%** | **11.32%** | **-4.56** | **25.0%** | **0.19** |

---

## 2. Honest Scientific Assessment

1. **No False Profitability Claim:** Across the `2026-07-02` to `2026-11-04` evaluation window, the `HYBRID` strategy (`-20.14%` to `-33.49%`) **underperformed** both the `UNIVERSE_EQUAL_WEIGHT` benchmark (`-11.32%`) and `RANDOM` (`-10.67%`), with negative Sharpe ratios (`-4.95` to `-6.10`) and realistic transaction-cost drag (`30.8 bps`).
2. **Market Regime Context (`2026-12-04`):** The regime detector classifies the current NSE universe as `HIGH_VOL_CHOPPY` (`trend_score = 0.0432`, `volatility_percentile = 100.0`, `breadth_ratio = 0.3903`, `recommended_equity_exposure = 0.3`), explaining why unhedged long-only top-K concentration amplified drawdowns.
3. **Governance Decision:** Because out-of-sample backtests show negative net expectancy and prospective tracking has not yet reached `126` trading dates / `1,000` outcomes per model, all 20 models remain strictly **experimental** (`0` independently accepted models).
