# AlphaLens Project Source Manifest

- **Repository**: `https://github.com/Bhavi123-hacker/AlphaLens.git`
- **Branch**: `alphalens-master-completion`
- **HEAD Commit**: `cbd19177a135fdd648dc40aa3df1b43df34c9290`
- **Primary Worktree**: `D:\al-research\p28-worktree\.campaign-worktree`

## Core Modules
- `apps/api/` — FastAPI backend, authentication, NSE market routes, operations health
- `apps/web/` — React + TypeScript + Vite dashboard frontend
- `workers/nse_market/` — EOD collection, calendar verification, 20-model engine, technical analysis, order cost engine, forward cohort & outcomes
- `ml/` — Feature engineering, label generation, training, evaluation
- `backtesting/` — Historical strategy backtesting & transaction-cost simulation
- `decision/` & `portfolio/` — Ranking & risk-aware portfolio research modules
- `scripts/` — Daily pipeline orchestrator, daily settlement workflow, PostgreSQL local cluster helpers
- `tests/` — Automated unit, API, integration, and pipeline test suites
