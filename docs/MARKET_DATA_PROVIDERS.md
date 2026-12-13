# Market Data Providers Evaluation & Integration Design

## 1. Provider Evaluation Matrix

| Provider | Asset Coverage | Historical Depth | Real-Time / Delayed | Free Tier / Licensing Notes |
| :--- | :--- | :--- | :--- | :--- |
| **CoinGecko** | Crypto (10,000+ coins) | Multi-year OHLC & market cap | Near real-time (1–5m cache) | Public/Demo API key; attribution required |
| **Twelve Data** | Global Equities (US, India NSE/BSE, EU, Asia), Forex, Crypto, ETFs | 20+ years | Real-time & 15m delayed depending on exchange | Free tier (800 req/day, 8/min); commercial plan for redistribution |
| **Finnhub** | US/Global Equities, Forex, Crypto, Economic Calendar | 10+ years | Real-time US (IEX), delayed global | Free tier (60 req/min); commercial license for display |
| **Polygon.io** | US Equities, Options, Forex, Crypto, Indices | 15+ years tick/bar | Real-time (paid), 15m delayed (starter) | Strict redistribution rules |
| **Alpha Vantage** | US/Global Equities, Forex, Crypto, Commodities, Macro | 20+ years | 15m delayed / EOD | Free tier (25 req/day); premium for higher limits |
| **Financial Modeling Prep (FMP)** | Global Equities, ETFs, Fundamentals, Bonds/Treasury | 30+ years financials | Real-time/15m delayed | Free tier (250 req/day) |

## 2. Unified Provider Abstraction (`MarketDataProvider`)
All providers implement a single Python abstract interface:
- `get_quote(symbol, exchange) -> QuoteResult` (includes `price`, `source`, `is_delayed`, `delay_minutes`, `fetched_at`)
- `get_candles(symbol, timeframe, limit) -> list[Candle]`
- `search_instruments(query, asset_class) -> list[InstrumentInfo]`

### Strict Data Integrity Rules
1. **No Fabricated Live Prices:** If no provider is configured or a provider request fails/times out, the API returns an explicit `unavailable` / `provider_error` status with empty state guidance—never random or hardcoded live prices.
2. **Freshness & Delay Labeling:** Every quote and candle response carries `data_source`, `fetched_at` (UTC ISO-8601), `is_delayed`, and `delay_minutes`.
3. **Resilient Fallback Chain:** Configured providers are tried in priority order with Redis/in-memory TTL caching and rate-limit awareness.
