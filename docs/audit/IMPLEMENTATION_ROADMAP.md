# Implementation Roadmap

- **Phase 0 (Completed):** System, Feature, Data Source, API, Database, and Security audits (`docs/audit/*`).
- **Phase 1 — Data Foundation:** Add `InstrumentIdentifier` model + `data_quality.py` OHLCV validation engine.
- **Phase 2 & 3 — Decision Intelligence Engine:** Build `decision_engine.py` (Investment vs Trading modes, multi-dimension scoring, conflict detection, uncalibrated confidence, `DecisionAssessment` history) + `/api/v1/decisions/*` endpoints.
- **Phase 4 — AI Research Assistant:** Build grounded `POST /api/v1/ai/research` + `GET /api/v1/ai/research/history` + interactive Q&A UI.
- **Phase 5 — Portfolio Stress Testing & Learning Center:** Add `POST /api/v1/portfolios/{id}/stress-test` + `LearnView` in frontend.
- **Phase 6 — Verification & Documentation:** Full `pytest` suite, `tsc -b && vite build`, live server verification, and organized final docs (`docs/architecture/`, `docs/data/`, `docs/quant/`, `docs/api/`, `docs/operations/`, `docs/testing/`).
