# AlphaLens — AI/ML Project Presentation Outline (10 Slides)

1. **Title & Scope:** AlphaLens v1.2 — Private Localhost NSE Quantitative Research & AI/ML Stock Recommendation Engine (`127.0.0.1:8041/nse-market`).
2. **System Architecture:** FastAPI + PostgreSQL 17.11 (`15430`) + SQLite Discovery (`7,911` securities) + React/Vite UI + `workers/nse_market` ML/Data pipeline.
3. **Data Engineering & Freshness Audit:** `497/497` complete on `2026-12-04`; `250/497` Batch 1 captured on `2026-12-07` (`3` quarantined ISINs; quota-compliant Batch 2 queued for `2026-12-09`; zero synthetic prices).
4. **Zero-Leakage Feature & Label Pipeline:** `46,877` samples (`100` sessions), `12` technical/volatility features, `70/30` chronological split + `h + 5` purge/embargo.
5. **Multi-Model & Multi-Horizon Results (`20` Models):** `H=5` leads (`HistGB` AUC `0.5647`, Rank IC `0.1229`; `Ridge` R² `0.0088`, Rank IC `0.1004`).
6. **Ensemble & Probability Calibration:** 3-classifier ensemble + pairwise diversity + chronological Platt scaling (`H=5` ECE `0.0277 -> 0.0094`).
7. **Explainable AI (XAI):** Permutation importance + Ridge standardized weights highlight `ma_dist_20`, `atr_14_rel`, `momentum_ratio`, `rsi_14`.
8. **Risk-Aware Decision Desk & Position Sizing:** `BUY CANDIDATE / WATCH / AVOID / INSUFFICIENT DATA`, `HIGH_VOL_CHOPPY` regime suppression, ATR stops/targets, and `/position-scenario` integration (`200 OK` / `422` validation).
9. **Honest Backtest & Governance:** `HYBRID` vs `UNIVERSE_EQUAL_WEIGHT` (`-20.14%` to `-33.49%` vs `-11.32%`), `601` quarantined legacy records preserved, `0` accepted models pending `126`-date prospective validation.
10. **Live Demo & Future Work:** Interactive dashboard walkthrough + remaining time-gated prospective tracking (`126` dates / `1,000` outcomes).
