# API Integration Audit

**Audit Timestamp (UTC):** `2026-12-01T19:50:35Z`

| Provider | Endpoint | Method | Categories | Auth | Status | Rate Limit / Delay | Used by Frontend? |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **CoinGecko** | `/api/v3/simple/price`, `/coins/{id}/ohlc`, `/coins/markets` | `GET` | Crypto | Public | **Working (HTTP 200)** | ~30 req/min; Near-RT (~28–64s age) | Yes (`Dashboard`, `Markets`, `AssetIntelligence`) |
| **Yahoo Finance** | `/v8/finance/chart/{sym}` | `GET` | Equities, ETFs, US Bonds, FX, Commodities, Indices, Futures, Mutual Funds | Public | **Working (HTTP 200)** | Unofficial limit; 15m delayed (EOD Mutual Funds) | Yes |
| **Yahoo Finance Search/News** | `/v1/finance/search` | `GET` | Asset Discovery & Financial News | Public | **Working (HTTP 200)** | Unofficial limit; RT news | Yes (`MarketsView`, `GlobalNewsView`, `AssetIntelligence`) |
| **US Treasury Fiscal Data** | `/v1/accounting/od/auctions_query` | `GET` | US Treasury Bills, Notes, Bonds | Public | **Working (HTTP 200)** | Public; Event-driven (auctions) | Yes (via `POST /assets/sync` & Scheduler) |
| **TwelveData** | `/quote`, `/time_series` | `GET` | Equities, ETFs, FX, Crypto | API Key | **Disconnected (No Key)** | 8/min, 800/day | Fallback only |
| **Finnhub** | `/api/v1/quote` | `GET` | Equities, FX, Crypto | API Key | **Disconnected (No Key)** | 60/min | Fallback only |
| **AlphaVantage** | `/query?function=GLOBAL_QUOTE` | `GET` | Equities, FX, Commodities | API Key | **Disconnected (No Key)** | 25/day | Fallback only |
