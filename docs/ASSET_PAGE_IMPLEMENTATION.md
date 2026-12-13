# Universal Asset Page Implementation Plan & Status

## Backend
1. `backend/app/services/seed_service.py`: Add `mutual_funds` asset class and sample funds (`VFIAX`, `PPFAS-FLEXI.NS`).
2. `backend/app/providers/market_data.py`: Support extended timeframes (`1m`..`max`), rich quote metadata (`previous_close`, `day_high`, `day_low`, `open`, `fifty_two_week_high`, `fifty_two_week_low`), and Yahoo Finance news headlines.
3. `backend/app/engines/indicators.py`: Add Ichimoku, OBV, Fibonacci levels, and `compute_risk_metrics` (Max Drawdown, Sharpe, Sortino, 95% VaR, 95% CVaR).
4. `backend/app/engines/asset_adapters.py`: Implement `UniversalAssetEngine` with all 9 specialized adapters, Investment vs Trading decision intelligence, Bond math, ETF comparison, and Beginner glossary.
5. `backend/app/api/asset_intelligence.py`: Expose `/api/v1/assets/{symbol}/intelligence`, `/api/v1/assets/etf/compare`, `/api/v1/assets/bond/simulate`.

## Frontend
1. `frontend/src/views/AssetIntelligenceView.tsx`: Complete 12-section Universal Asset Intelligence workspace with Beginner/Professional mode toggle, Investment/Trading decision tabs, interactive Lightweight Chart with indicator overlays & timeframes (`1m`..`max`), Risk/Position-Sizing calculator, ETF comparator, Bond simulator, News, and Glossary.
2. Navigation wiring in `App.tsx`, `DashboardView.tsx`, `MarketsView.tsx`, and `WorkspaceViews.tsx` so clicking any instrument opens its Asset Intelligence page.
