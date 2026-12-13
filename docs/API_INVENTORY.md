# API Inventory

**Audit Timestamp (UTC):** `2026-12-01T19:14:40Z`

| Provider | Module(s) | Endpoint | Method | Auth | Status | Update Frequency | Rate Limit | Data Delay | Last Successful Update | Error Rate |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **CoinGecko** | Crypto | `api.coingecko.com/api/v3/simple/price`, `/coins/{id}/ohlc` | REST | Public (Optional Demo Key) | **Working** | 45s quote / 120s candle TTL cache | ~30 req/min | Near real-time (~64s age) | `2026-12-01T19:14:38Z` | 0% (0/2) |
| **Yahoo Finance** | Equities, ETFs, Bonds, Forex, Commodities, Indices, Futures, Money Market, Mutual Funds | `query1.finance.yahoo.com/v8/finance/chart/{symbol}` | REST | Public | **Working** | 45s quote / 120s candle TTL cache | Unofficial public limit | Delayed (15m; EOD for Mutual Funds) | `2026-12-01T19:14:40Z` | 0% (0/18) |
| **Yahoo Finance News** | News & Events | `query1.finance.yahoo.com/v1/finance/search` | REST | Public | **Working** | On-demand | Unofficial public limit | Real-time headline indexing | `2026-12-01T19:06:01Z` | 0% |
| **TwelveData** | Equities, ETFs, Forex, Crypto | `api.twelvedata.com/quote`, `/time_series` | REST | API Key (`TWELVE_DATA_API_KEY`) | **Disconnected** (Key Missing) | On-demand + TTL cache | 8 req/min, 800/day | 15m delayed / RT by plan | `null` | N/A |
| **Finnhub** | Equities, Forex, Crypto | `finnhub.io/api/v1/quote` | REST | API Key (`FINNHUB_API_KEY`) | **Disconnected** (Key Missing) | On-demand + TTL cache | 60 req/min | Real-time US (IEX) / Delayed | `null` | N/A |
| **AlphaVantage** | Equities, Forex, Crypto, Commodities | `alphavantage.co/query` | REST | API Key (`ALPHA_VANTAGE_API_KEY`) | **Disconnected** (Key Missing) | On-demand + TTL cache | 25 req/day | 15m delayed / EOD | `null` | N/A |
| **Polygon / FMP** | Reference config | Configured in `.env.example` / `Settings` | REST | API Key | **Unverified** (Key Missing) | N/A | Plan-dependent | Plan-dependent | `null` | N/A |
| **OpenAI / Gemini** | AI Narrative Synthesis | Configured in `Settings` (`AI_PROVIDER`) | REST | API Key | **Disconnected** (Deterministic fallback active) | On-demand | Plan-dependent | N/A | N/A | N/A |
| **Internal WebSocket** | Live Quotes Stream | `WS /api/v1/markets/ws/quotes/{symbol}` | WebSocket | Public | **Working** | 15s push + heartbeat | Internal | Mirrors underlying provider | Added `2026-12-01T19:13Z` | 0% |
