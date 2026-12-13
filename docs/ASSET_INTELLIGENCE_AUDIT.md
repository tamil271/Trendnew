# Universal Asset Intelligence — Codebase Audit

## 1. Existing Reusable Components
- **Backend Models & Seeding:** `backend/app/models/market.py` (`Exchange`, `AssetClass`, `Instrument`, `MarketData`, `HistoricalCandle`), `backend/app/services/seed_service.py` (seeds 12 exchanges and 45+ instruments across 9 asset classes; needs `mutual_funds` added).
- **Market Data Router:** `backend/app/providers/market_data.py` (CoinGecko, TwelveData, Finnhub, AlphaVantage, Yahoo Finance v8 chart API; needs extended timeframes `1m`..`max`, 52-week high/low, prev close, bid/ask, market cap, and real news fetching).
- **Exchange Calendar:** `backend/app/services/calendar_service.py` (timezone-aware `OPEN`/`CLOSED`/`PRE_MARKET`/`POST_MARKET`/`HOLIDAY`/`WEEKEND` status).
- **Quant & Risk Engines:** `backend/app/engines/indicators.py`, `structure.py`, `smart_money.py`, `risk.py` (needs Sortino, VaR, Expected Shortfall, Max Drawdown, Sharpe, Ichimoku, OBV, Fibonacci retracements).
- **Frontend:** `CandlestickChart.tsx` (Lightweight Charts), `useAppStore.ts`, `MarketsView.tsx`, `ScreenerView`, `WatchlistsView`, `PortfolioView`.

## 2. Gaps Addressed by This Feature
- No single unified asset detail page existed when clicking an instrument.
- No separate Investment Mode vs Trading Mode decision intelligence.
- No dedicated Bond analytics (YTM, Duration, Convexity, Rate Shock) or ETF comparison adapter.
- No Beginner vs Professional display mode toggle with metric explanations.
