# Asset Data Requirements & Reliability Policy

## 1. Data Sources
- **Crypto:** CoinGecko public/demo API (spot, 24h change, volume, market cap, OHLC).
- **Equities, ETFs, Indices, Forex, Commodities, Bonds, Futures, Mutual Funds:** Yahoo Finance v8 Chart & News endpoints (real delayed quotes, 52-week high/low, prev close, OHLCV across `1m`..`max`) + optional TwelveData / Finnhub / AlphaVantage API keys.

## 2. Strict Non-Fabrication Rules
- Never fabricate live prices, analyst consensus ratings, or financial statements.
- When a provider does not supply a field (e.g. Level 2 order book depth, insider transactions, or SEC XBRL statements without a paid key), explicitly mark it as `"Unavailable (requires licensed feed)"`.
- Always display `data_source`, `fetched_at` UTC timestamp, and `is_delayed` / `delay_minutes`.
- Never generate arbitrary scenario probabilities (e.g. "45% / 30% / 25%"); explicitly state when no validated out-of-sample probability model is available and show qualitative confidence backed by deterministic indicator counts.
