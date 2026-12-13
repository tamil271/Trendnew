# API Integration Audit

All routes are versioned under `/api/v1/`:
- **Auth:** `/auth/register`, `/auth/login`, `/auth/refresh`, `/auth/verify-email`, `/auth/password-reset/*`, `/auth/me`
- **Markets:** `/markets/overview`, `/markets/instruments` (paginated + `cached_quote`), `/markets/quotes/batch`, `/markets/instruments/{sym}/quote`, `/markets/instruments/{sym}/candles`, `/markets/news`, `/markets/assets/sync`, `/markets/assets/discover`, `/markets/assets/sync-logs`, `WS /markets/ws/quotes/{sym}`
- **Universal Asset Intelligence:** `/assets/{sym}/intelligence`, `/assets/etf/compare`, `/assets/bond/simulate`
- **Analysis:** `/analysis/run`, `/analysis/upload-chart`, `/analysis/history`, `/analysis/{id}`, `/analysis/position-size`
- **Workspace:** `/screeners/*`, `/watchlists/*`, `/portfolios/*`, `/backtests/*`, `/calendar/events`, `/alerts/*`, `/research/notes`, `/research/export/csv`
- **Monitoring:** `/monitoring/health`, `/monitoring/refresh`, `/monitoring/discovery`, `/monitoring/discovery/run`, `/monitoring/discovery/status/{sym}`
