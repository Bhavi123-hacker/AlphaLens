# AlphaLens — Daily Stock Price Freshness & Collection Coverage Audit

**Audit Date:** 2026-12-08  
**Cohort Target:** 500 NSE Historical Research Securities (`497` active eligible + `3` identity/delisted exclusions)  
**Latest Observed NSE Trading Session:** `2026-12-07`  
**Per-Stock CSV Evidence:** `AlphaLens_Final_Delivery/10_Data_Collection_Audit/per_stock_freshness_2026-12-08.csv`

---

## 1. Executive Verdict: **PARTIAL (Provider Quota-Bound; Data Integrity 100% Authentic)**

- **2026-12-04 Session:** **497 / 497 (100.0%)** eligible securities captured with genuine OHLCV candles (`3` identity exclusions quarantined: `INE00HZ01011`, `INE00M901018`, `INE0CJD01029`).
- **2026-12-07 Session:** **250 / 497 (50.3%)** eligible securities captured in Batch 1 (`task-11529`, `run_id: cc4cd90b69834ed4827ff06275e64ce3`, `501` API calls, `0` failures).
- **Pending for 2026-12-07 Batch 2:** **247** eligible securities remain queued for `2026-12-09` because all `3 / 3` daily provider quota slots on `2026-12-08` were legitimately consumed.
- **Zero Fabrication Guarantee:** No synthetic prices, forward-filled closes, or fabricated collection receipts exist anywhere in the dataset.

---

## 2. Per-Stock Freshness Summary (`per_stock_freshness_2026-12-08.csv`)

| Metric | Count | Notes |
|---|---:|---|
| Total Historical Cohort | 500 | 497 eligible + 3 excluded |
| Fresh at `2026-12-07` | 250 | Batch 1 (`run_id: cc4cd90b69834ed4827ff06275e64ce3`) |
| Changed vs Prior Close | 497 | Genuine price movement observed across cohort |
| Unchanged (Genuine) | 3 | Quarantined / delisted / reclassified ISINs |
| Not Yet at `2026-12-07` | 250 | 247 eligible Batch 2 + 3 excluded |

---

## 3. Session-Wise Coverage (Last 8 NSE Trading Sessions)

| Session Date | Observed Securities | Eligible Target | Coverage | Status |
|---|---:|---:|---:|---|
| `2026-11-26` | 247 | 497 | 49.7% | Partial historical snapshot |
| `2026-11-27` | 497 | 497 | 100.0% | Complete |
| `2026-11-30` | 497 | 497 | 100.0% | Complete |
| `2026-12-01` | 497 | 497 | 100.0% | Complete |
| `2026-12-02` | 496 | 497 | 99.8% | 1 missing session observation |
| `2026-12-03` | 497 | 497 | 100.0% | Complete |
| `2026-12-04` | 497 | 497 | 100.0% | Complete |
| `2026-12-07` | 250 | 497 | 50.3% | Batch 1 Complete; Batch 2 due 2026-12-09 |

---

## 4. Quarantined Identity Exclusions (3 Securities)

The following 3 securities remain quarantined pending identity/listing resolution and are excluded from ML scoring and recommendation output:
1. `INE00HZ01011`
2. `INE00M901018`
3. `INE0CJD01029`

---

## 5. Operational Fixes Verified During Recovery

1. **Schedule Revision Cache (`workers/nse_market/daily.py`):** Cached post-close schedule revisions under `calendar/revisions/<day>.json`, resolving `EXPANDED_DATED_CALENDAR_REFRESH_REQUIRES_NEW_REVISION`.
2. **Provider Cooldown Respect (`workers/nse_market/engine.py`):** `Meter.get()` sleeps remaining `MAX(retry_at) - time.time()` (up to 60s), resolving `PROVIDER_CLOCK_OR_BACKOFF_GUARD` without bypassing provider limits.
