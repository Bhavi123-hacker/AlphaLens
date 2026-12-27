# AlphaLens — Probability Calibration Research Report

**Evaluation Date:** 2026-12-08  
**Scope:** Isolated, read-only calibration audit of the 3-classifier ensemble probabilities across `H=1, 5, 10, 20` on the out-of-sample partition (`2026-10-14` to `2026-12-07`). Production `.joblib` models and thresholds were **not** modified.

---

## 1. Full Out-of-Sample Calibration Summary

| Horizon | N Test | Full OOS ECE (10 bins) | Full OOS Brier | Primary Probability Concentration |
|---|---:|---:|---:|---|
| H=1 | 13,128 | **0.0160** | **0.2406** | `[0.3, 0.5]` (`13,095 / 13,128` samples) |
| H=5 | 11,128 | 0.0203 | 0.2442 | `[0.3, 0.6]` (`11,084 / 11,128` samples) |
| H=10 | 8,628 | 0.0775 | 0.2550 | `[0.3, 0.6]` (`8,599 / 8,628` samples) |
| H=20 | 3,666 | 0.0926 | 0.2625 | `[0.3, 0.6]` (`3,665 / 3,666` samples) |

---

## 2. Chronological Holdout Calibration Experiment (Platt Scaling vs Isotonic Regression)

To prevent temporal leakage, calibrators were fit on the **first 50%** of OOS sessions and evaluated strictly on the **second 50%** of OOS sessions:

| Horizon | N Fit | N Eval | Raw Brier | Raw ECE | Platt Brier | Platt ECE | Isotonic Brier | Isotonic ECE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| H=1 | 7,164 | 5,964 | **0.2418** | **0.0108** | 0.2424 | 0.0182 | 0.2424 | 0.0212 |
| H=5 | 7,156 | 3,972 | 0.2440 | 0.0277 | **0.2439** | **0.0094** | 0.2445 | 0.0109 |
| H=10 | 7,143 | 1,485 | **0.2434** | **0.0299** | 0.2520 | 0.0912 | 0.2526 | 0.0912 |

*Note: At `H=20`, insufficient non-overlapping second-half OOS sessions existed after the `h+5` embargo for a separate chronological holdout split.*

---

## 3. H=5 Reliability Diagram Bins (Full OOS)

| Probability Bin | Count | Mean Predicted Prob | Empirical Positive Rate |
|---|---:|---:|---:|
| `[0.2, 0.3]` | 10 | 0.2843 | 0.1000 |
| `[0.3, 0.4]` | 4,351 | 0.3746 | 0.3912 |
| `[0.4, 0.5]` | 5,681 | 0.4374 | 0.4622 |
| `[0.5, 0.6]` | 1,052 | 0.5327 | 0.5409 |
| `[0.6, 0.7]` | 34 | 0.6156 | 0.6765 |

**Conclusion:** `H=5` probabilities are monotonic across populated bins and benefit from chronological Platt scaling (`ECE: 0.0277 -> 0.0094`), whereas `H=1` is already well-calibrated uncalibrated (`ECE = 0.0108`) and `H=10` suffers from base-rate shift across the late-OOS window.
