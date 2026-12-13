# TrendNew — Centralized Financial Reference Platform Report

**Report Date (UTC):** `2026-12-01T19:46:30Z`

## 1. Information Architecture Alignment
All core modules of **TrendNew** are unified without duplicate implementations:
- **Global Market Overview:** Timezone-aware exchange sessions, local/user time, next open/close, and holiday calendars (`Global Markets`).
- **Dynamic Asset Master & Discovery:** Automatic incremental & daily reconciliation (`CoinGecko`, `US Treasury Fiscal Data`, `Yahoo Finance`), lifecycle states (`Discovered` → `Pending verification` → `Verified` → `Active` → `Suspended` / `Delisted` / `Expired`), ISIN/FIGI/Exchange+Symbol deduplication, and paginated search (`Stocks`, `ETFs`, `Mutual Funds`, `Bonds`, `Crypto`, `Forex`, `Indices`, `Commodities`, `Options & Futures`, `Screeners`).
- **Universal Asset Intelligence:** Single unified detail workspace (`Asset Intelligence`) with Beginner & Professional modes, separate Investment vs Trading Decision Intelligence, Interactive Multi-Timeframe Chart (`1m`..`max`), Equity/ETF/Bond/Crypto adapters, Risk Intelligence (Sharpe, Sortino, Max Drawdown, 95% VaR/CVaR, Position Sizer), News, Peers, and Glossary.
- **Global Financial News:** `GET /api/v1/markets/news` + `GlobalNewsView` with category filters (`all`, `equities`, `macro`, `crypto`, `commodities`) and publisher/timestamp attribution.
- **Economic & Earnings Calendar:** Timezone-converted macro schedule + explicit licensed-feed disclosure for corporate earnings.
- **Portfolio Research, Watchlists, Backtesting, Alerts, Research & Insights:** Full user-isolated persistence and CSV export.
- **Data Provider & API Monitoring:** `Settings & Monitoring` featuring live **API Monitoring** (`Healthy`, `Delayed`, `Stale`, `Degraded`, `Disconnected`, `Unverified`) and **Admin Asset Discovery Monitoring**.

## 2. Verification Summary
- **Backend Automated Tests (`pytest`):** **10 passed in 6.92s** (`test_platform.py`, `test_api_freshness.py`, `test_asset_sync.py`, `test_asset_discovery.py`).
- **Frontend Build (`tsc -b && vite build`):** Built cleanly in `5.79s` (`dist/assets/index-CRxK0qf7.js 528.35 kB`).
- **Data Integrity:** Zero fabricated prices, analyst targets, or earnings dates; explicit `data_source`, `provider_timestamp`, `fetched_at`, `data_age_seconds`, and `freshness_status` across all feeds.
