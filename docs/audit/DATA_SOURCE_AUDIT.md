# Data Source Audit

- **Active Keyless Sources:**
  - `CoinGecko` (Crypto spot, market cap, 24h volume, OHLC, `/coins/markets`)
  - `Yahoo Finance` (Equities, ETFs, US Treasury yields, FX, Commodities, Indices, Mutual Funds, News)
  - `US Treasury Fiscal Data` (US Sovereign Bills, Notes, Bonds, TIPS, FRNs with CUSIP, maturity, coupon)
  - `Frankfurter (ECB)` (29 ECB reference FX pairs)
- **Keyed / Optional Sources (Disconnected until `.env` keys added):**
  - `TwelveData`, `Finnhub`, `AlphaVantage`, `Polygon`, `FMP`, `OpenAI`, `Gemini`.
- **Static Reference Data:**
  - 12 `exchanges`, 9–10 `asset_classes`, 11 `market_holidays` (2026), 6 `economic_events` (`Reference Macro Schedule`).
  - Zero fabricated prices or analyst targets.
