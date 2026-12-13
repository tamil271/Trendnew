# Existing System Audit — TrendNew

**Audit Date (UTC):** `2026-12-04T18:35:00Z`

## 1. Backend Architecture (`backend/app/`)
- **Runtime & Framework:** Python 3.13.16 (venv), FastAPI 0.165+, SQLAlchemy 2.1+, Pydantic 2.14+, Uvicorn.
- **Database:** SQLite (`backend/meridian.db`) for local dev/testing; PostgreSQL + Redis configured via `docker-compose.yml` & `.env.example`.
- **Models (`app/models/`):** 31 tables across `identity.py`, `market.py`, `intelligence.py`, `portfolio.py`, `research.py`.
  - *Gap:* No dedicated `instrument_identifiers` table for multi-provider identifier mapping; no dedicated `decision_assessments` history table.
- **Providers (`app/providers/market_data.py`):** CoinGecko (Crypto), Yahoo Finance v8/Search (Equities, ETFs, US Yields, FX, Commodities, Indices, Mutual Funds, News), US Treasury Fiscal Data (Bills/Notes/Bonds), Frankfurter ECB (29 FX pairs). Keyed adapters (`TwelveData`, `Finnhub`, `AlphaVantage`) exist and report `Disconnected` when keys are unset.
- **Engines (`app/engines/`):** `indicators.py`, `structure.py`, `smart_money.py`, `risk.py`, `backtester.py`, `asset_adapters.py`.
  - *Gap:* No dedicated OHLCV `data_quality.py` validator (invalid OHLC, duplicate timestamps, suspicious jumps); Decision Intelligence is embedded inside `asset_adapters.py` without persisted history or conflict-aware multi-dimension scoring.

## 2. Frontend Architecture (`frontend/src/`)
- **Stack:** React 19, TypeScript 5.7, Vite 6, Tailwind CSS v4, TanStack Query v5, Zustand v5, TradingView Lightweight Charts v4.2.
- **Implemented & Live:** Dashboard, Universal Asset Intelligence (Beginner/Pro modes, Investment/Trading tabs, 14 timeframes), Global Markets, Dynamic Asset Tables with batch background quotes, Screeners, Watchlists, Portfolio P&L, Backtesting, Global Financial News, Economic & Earnings Calendar, Alerts, Research Notes + CSV export, Settings & System Health (API Monitoring + Admin Discovery).
  - *Gap:* No interactive AI Research Q&A Assistant; no Learning Center view; no Portfolio stress-testing UI.
