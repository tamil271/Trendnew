# API Documentation (REST & WebSocket)

Base URL: `/api/v1`  
Authentication: Bearer JWT (`Authorization: Bearer <access_token>`)

## 1. Auth & Users
- `POST /api/v1/auth/register` — Create account (returns user + verification token info in dev)
- `POST /api/v1/auth/login` — Authenticate and receive JWT access/refresh tokens
- `POST /api/v1/auth/verify-email` — Verify email token
- `POST /api/v1/auth/password-reset/request` & `/confirm` — Password reset flow
- `GET /api/v1/users/me` & `PATCH /api/v1/users/me/settings` — Profile & preferences

## 2. Global Markets & Data
- `GET /api/v1/markets/overview` — Live timezone-aware exchange statuses (open/closed/pre/post/holidays)
- `GET /api/v1/instruments` — Search/filter instruments by `asset_class`, `exchange`, `q`
- `GET /api/v1/instruments/{symbol}/quote` — Latest quote with source attribution, freshness timestamp, and `is_delayed` flag
- `GET /api/v1/instruments/{symbol}/candles` — Historical OHLCV candles (`timeframe`, `limit`)
- `WS /api/v1/ws/quotes/{symbol}` — Streaming quote updates when live provider is connected

## 3. Analytical & AI Intelligence Engine
- `POST /api/v1/analysis/run` — Run deterministic + AI analysis for `{symbol, timeframe, depth}`
- `POST /api/v1/analysis/upload-chart` — Upload chart screenshot (`multipart/form-data`) + optional symbol/timeframe for Vision + structured report
- `GET /api/v1/analysis/history` — List saved user analyses
- `GET /api/v1/analysis/{id}` — Retrieve full 19-section `AnalysisReport` + `AnalysisEvidence`

## 4. Screeners, Watchlists & Portfolios
- `POST /api/v1/screeners/query` — Execute dynamic multi-filter screen
- `GET/POST/DELETE /api/v1/screeners` — Manage saved screeners
- `GET/POST/DELETE /api/v1/watchlists` & `/watchlists/{id}/items` — Manage watchlists & items
- `GET/POST /api/v1/portfolios` — List/create portfolios
- `POST /api/v1/portfolios/{id}/transactions` — Record Buy/Sell transaction (updates holdings & realized/unrealized P&L)
- `GET /api/v1/portfolios/{id}/summary` — Valuation, P&L, asset/sector/country/currency allocations

## 5. Backtesting, Calendar, Alerts & Research
- `POST /api/v1/backtests/run` & `GET /api/v1/backtests` — Execute & retrieve look-ahead-free backtests
- `GET /api/v1/calendar/events` — Economic & earnings calendar converted to user timezone
- `GET/POST/DELETE /api/v1/alerts` & `POST /api/v1/alerts/evaluate` — Alert rules & evaluation
- `GET/POST/PATCH/DELETE /api/v1/research/notes` — Research workspace notes + `GET /api/v1/research/export/{format}` (`csv` / `pdf`)
