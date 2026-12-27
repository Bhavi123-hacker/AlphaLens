# AlphaLens — Week 01 Live Research Baseline Report (`2026-12-09`)

**Period:** Day 1 of 30 (`2026-12-09` Baseline)  
**Frozen System:** `20` `.joblib` models, `2,296` passing pytest tests, `0` accepted models (`126`-date / `1,000`-outcome gate active).

---

## 1. Data Collection Reliability
- **2026-12-04 & 2026-12-07:** `497/497` eligible securities complete (`0` invalid OHLC, `0` duplicate sessions, `3/3` identity exclusions quarantined).
- **2026-12-08:** `496/497` eligible captured; `NSE_EQ|INE077P01034` (`PUBLICATION_PENDING_OR_SINGLE_SESSION_INCOMPLETE`) queued for `2026-12-10` retry within quota.

---

## 2. Recommendation Performance (`H=1`, `2026-12-07` → `2026-12-08`)

*Research Candidates and Actual BUY-Only Recommendations are reported strictly separately.*

### A. Top-Ranked Research Candidates (`H=1`, `n=15` matured)
| Portfolio | Valid / Selected | Dir. Acc | Hit Rate (95% Wilson CI) | Avg Gross | Avg Net | Median Net | Bench Net (`496` stocks) | Excess Net | Max DD |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|
| **Top 5** | 5 / 5 | 20.0% | 20.0% `[3.62%, 62.45%]` | -1.2109% | -1.6344% | -1.4980% | -0.3140% | -1.3204% | N/A (`1` session) |
| **Top 10** | 10 / 10 | 50.0% | 40.0% `[16.82%, 68.73%]` | -0.0452% | -0.4707% | -0.8395% | -0.3140% | -0.1567% | N/A (`1` session) |
| **Top 15** | 15 / 15 | 40.0% | 33.3% `[15.18%, 58.29%]` | -0.2013% | -0.6266% | -1.1287% | -0.3140% | -0.3126% | N/A (`1` session) |

### B. Actual BUY-Only Recommendations (`H=1`)
| Portfolio | Valid / Selected | Status |
|---|---|---|
| **Top 5 / 10 / 15** | 0 / 0 | `0` `BUY CANDIDATE` signals issued on `2026-12-07` at `H=1` (never padded with `AVOID`). |

### C. Pending Horizons (`H=5, 10, 20`)
- `H=5, 10, 20` (`15` research candidates each; `BUY_ONLY`: `0` at `H=5`, `1` at `H=10`, `1` at `H=20`): **`PENDING`** (`AWAITING_FUTURE_TRADING_SESSIONS`).

---

## 3. XAI Failure Analysis Summary (`H=1`, `n=10` Losing Predictions)
- **Outcomes:** `5` `CORRECT_PROFITABLE`, `1` `CORRECT_DIR_POOR_NET`, `9` `INCORRECT_DIRECTION`.
- **Hypothesis Categories:** `Market-wide sell-off` (`8`, benchmark `-0.31%`), `Poor calibration` (`1`), `Volatility shock` (`1`).
- **Condition Sample-Size Warnings:** `Overbought RSI (rsi_14 >= 65)` has `n = 3 < 5` (`INSUFFICIENT SAMPLE`). No causal claims are made.

---

## 4. Forward Acceptance Progress
- **Accepted Models:** **`0 / 20`** (`126` independent trading dates and `1,000` qualified outcomes per model required).
- **Quarantined Legacy Records:** `601` preserved with `0` forward acceptance credit.
- **Conclusion:** Single-day `H=1` results do **not** prove profitability; 30-day live evidence accumulation continues cleanly under frozen rules.
