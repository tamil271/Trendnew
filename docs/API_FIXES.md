# Verified Problems & Fixes Completed

| # | Issue Identified | Fix Applied | File(s) |
| :--- | :--- | :--- | :--- |
| 1 | Missing `provider_timestamp`, `data_age_seconds`, and `freshness_status` on quotes | Added `compute_freshness()`, extracted `regularMarketTime` (Yahoo) & `last_updated_at` (CoinGecko) | `backend/app/providers/market_data.py` |
| 2 | News search returned 0 articles for `BTC-USD` & `RELIANCE.NS` | Added fallback to instrument `name` when `symbol` search returns empty | `backend/app/providers/market_data.py` |
| 3 | No automatic frontend quote refresh | Added `refetchInterval` (60s/120s/30s) & `refetchOnWindowFocus: true` | `DashboardView.tsx`, `AssetIntelligenceView.tsx`, `WorkspaceViews.tsx` |
| 4 | No WebSocket quote stream | Added `WS /api/v1/markets/ws/quotes/{symbol}` with 15s heartbeat | `backend/app/api/markets.py` |
| 5 | No API Health Monitoring Dashboard | Built `HealthMonitor`, `/api/v1/monitoring/health` & `/refresh`, and **Settings → System Health → API Monitoring** UI | `health_monitor.py`, `monitoring.py`, `WorkspaceViews.tsx` |
| 6 | No stale-data warning in Asset Intelligence | Added `freshness_warnings` when `freshness_status` is `STALE`/`UNAVAILABLE` | `backend/app/api/asset_intelligence.py` |

## Remaining Issues / Missing Credentials
- `TWELVE_DATA_API_KEY`, `FINNHUB_API_KEY`, `ALPHA_VANTAGE_API_KEY`, `POLYGON_API_KEY`, `FMP_API_KEY`, `OPENAI_API_KEY`, and `GEMINI_API_KEY` are unset in `.env`.
- `IN10Y` (India 10Y G-Sec) requires a licensed or TwelveData/CCIL feed as Yahoo Finance has no ticker for it.
