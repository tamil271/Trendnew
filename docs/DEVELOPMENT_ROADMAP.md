# Development Roadmap

- **Phase 0 — REA:** Reference reconnaissance & documentation (`docs/REA_*.md`, `FEATURE_ANALYSIS.md`, `USER_WORKFLOWS.md`, `COMPETITIVE_GAP_ANALYSIS.md`, `TECHNICAL_FINDINGS.md`).
- **Phase 1 — Product Architecture:** Requirements, system architecture, 30-entity DB schema, API spec, provider evaluation, AI design.
- **Phase 2 — Core Backend & Database:** FastAPI scaffold, 30 SQLAlchemy models, Alembic/init, Auth & RBAC, Audit logs, Exchange Calendar engine.
- **Phase 3 — Market Data Integration:** Unified provider interface, CoinGecko/TwelveData/Finnhub/AlphaVantage/Polygon/FMP adapters, Global Market Overview & 10 asset class endpoints.
- **Phase 4 — Quant & AI Intelligence Engine:** Indicators, Market Structure (BOS/CHoCH), Smart Money (FVG/OB/Liquidity), Risk Intelligence, Chart Upload Vision + 19-section Report generator.
- **Phase 5 — User Productivity & Backtesting:** Screeners, Watchlists, Portfolios, Backtesting Engine, Economic Calendar, Alerts, Research Workspace & CSV/PDF export.
- **Phase 6 — Frontend Institutional Terminal:** React + TypeScript + Tailwind + Radix + Lightweight Charts with all 19 navigation views, dark/light themes, and responsive layouts.
- **Phase 7 — Testing, Hardening & Deployment:** `pytest` suite, `tsc` + `vite build`, Docker Compose, Nginx config, and final verification.
