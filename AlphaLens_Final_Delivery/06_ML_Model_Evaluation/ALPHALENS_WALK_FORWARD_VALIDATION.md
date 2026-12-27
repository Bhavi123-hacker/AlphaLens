# AlphaLens — Chronological Walk-Forward Validation Report

**Evaluation Date:** 2026-12-08  
**Protocol:** 3-fold expanding-window chronological walk-forward validation (in-memory isolated `HistGradientBoostingClassifier` runs) with strict `h + 5` session purge/embargo between training cutoff and test window start.

---

## 1. Walk-Forward Fold Results

| Horizon | Fold | Train Sessions | Test Sessions | N Train | N Test | ROC-AUC | Balanced Acc | Rank IC |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| H=1 | 1 | 39 | 15 | 18,294 | 7,231 | 0.5290 | 0.5045 | 0.0577 |
| H=1 | 2 | 54 | 15 | 25,433 | 7,352 | 0.5176 | 0.5034 | 0.0246 |
| H=1 | 3 | 69 | 15 | 32,760 | 6,939 | 0.5044 | 0.4999 | 0.0054 |
| **H=5** | **1** | **35** | **15** | **16,410** | **7,231** | **0.5574** | **0.5351** | **0.0990** |
| H=5 | 2 | 50 | 15 | 23,491 | 7,352 | 0.5212 | 0.5089 | 0.0176 |
| **H=5** | **3** | **65** | **15** | **30,799** | **6,928** | **0.5494** | **0.5150** | **0.1017** |
| H=10 | 1 | 30 | 15 | 14,057 | 7,231 | 0.5379 | 0.5262 | 0.0616 |
| H=10 | 2 | 45 | 15 | 21,127 | 7,350 | 0.5012 | 0.5070 | -0.0160 |
| H=10 | 3 | 60 | 15 | 28,358 | 6,169 | 0.5564 | 0.5094 | 0.0983 |
| H=20 | 1 | 20 | 15 | 9,358 | 7,231 | 0.5531 | 0.5374 | 0.0872 |
| H=20 | 2 | 35 | 15 | 16,410 | 7,322 | 0.4595 | 0.5001 | -0.0690 |
| H=20 | 3 | 50 | 15 | 23,491 | 1,223 | 0.4913 | 0.5112 | -0.0433 |

---

## 2. Temporal Stability Findings

1. **`H=5` is the most temporally consistent horizon**, achieving positive Rank IC in all 3 chronological folds (`0.0990`, `0.0176`, `0.1017`) and ROC-AUC `> 0.52` in every fold.
2. **`H=20` exhibits regime instability**, swinging from `AUC = 0.5531` (Fold 1) to `0.4595` (Fold 2) as the `25`-session embargo leaves limited independent non-overlapping 20-day blocks.
3. **Zero-Leakage Guarantee:** Every fold enforces `(train_cutoff_idx - 1) + h < test_start_idx`, eliminating forward-return label overlap.
