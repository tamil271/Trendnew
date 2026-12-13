# API Health Audit

**Generated At (UTC):** `2026-12-01T19:14:40Z`

## Summary Counts
- **Total Providers Discovered:** 5 active adapters in `MarketDataRouter` (`CoinGecko`, `Yahoo Finance`, `TwelveData`, `Finnhub`, `AlphaVantage`) + 2 config-only (`Polygon`, `FMP`) + 2 AI (`OpenAI`, `Gemini`).
- **Working Providers:** 2 (`CoinGecko`, `Yahoo Finance` + News).
- **Failed Providers:** 0 (0 HTTP/transport errors on configured public feeds).
- **Disconnected (Missing Credentials):** 3 (`TwelveData`, `Finnhub`, `AlphaVantage`).
- **Unverified (No Credentials):** 2 (`Polygon`, `FMP`).

## Asset Category Verification (Live Probe `POST /api/v1/monitoring/refresh`)
| Asset Category | Probe Symbol | Provider | Status | Data Age (s) |
| :--- | :--- | :--- | :--- | :--- |
| Equities | `NVDA` | Yahoo Finance | **Delayed** | `0.7s` (since `regularMarketTime`) |
| ETFs | `SPY` | Yahoo Finance | **Delayed** | `2.9s` |
| Bonds | `US10Y` | Yahoo Finance | **Delayed** | `903.0s` (~15m) |
| Crypto | `BTC-USD` | CoinGecko | **Healthy** | `64.4s` |
| Forex | `EURUSD` | Yahoo Finance | **Delayed** | `37.6s` |
| Commodities | `XAUUSD` | Yahoo Finance | **Delayed** | `602.7s` (~10m) |
| Indices | `^GSPC` | Yahoo Finance | **Delayed** | `1.6s` |
| Options & Futures | `ES1!` | Yahoo Finance | **Delayed** | `602.7s` |
| Money Market | `US3M-TBILL` | Yahoo Finance | **Delayed** | `904.9s` |
| Mutual Funds | `VFIAX` | Yahoo Finance | **Stale** (EOD NAV) | `22003.0s` (~6.1h) |

**Known Gap:** `IN10Y` (India 10-Year G-Sec) has no Yahoo Finance ticker and returns `Unavailable` unless TwelveData/licensed India fixed-income feed is configured.
