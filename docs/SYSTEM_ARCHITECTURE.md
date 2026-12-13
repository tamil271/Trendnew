# System Architecture & Module Dependency Map

## 1. High-Level Architecture

```mermaid
flowchart TD
    FE["React + TypeScript + Vite Frontend\n(Tailwind, Radix UI, Lightweight Charts, TanStack Query, Zustand)"]
    API["FastAPI Backend\n(REST + WebSocket + Auth + Rate Limiter)"]
    QUANT["Deterministic Quant & SMC Engine\n(Structure, Smart Money, Momentum, Volatility, Risk, Backtester)"]
    AI["AI Orchestration Layer\n(Model Provider Abstraction: OpenAI / Gemini / Local Vision + Evidence Validator)"]
    MDP["Provider-Independent Market Data Layer\n(CoinGecko, Twelve Data, Finnhub, Polygon, Alpha Vantage, FMP)"]
    CAL["Exchange Calendar & Timezone Engine\n(IANA ZoneInfo, Sessions, Holidays)"]
    DB["PostgreSQL / SQLite (Dev/Test)\n+ Alembic Migrations"]
    CACHE["Redis / In-Memory TTL Cache"]
    OBJ["Object / File Storage\n(Uploaded Chart Screenshots & Exports)"]

    FE -->|HTTPS / WSS| API
    API --> QUANT
    API --> AI
    AI --> QUANT
    API --> MDP
    API --> CAL
    API --> DB
    API --> CACHE
    API --> OBJ
```

## 2. Module Dependency Map (Implementation Order)

1. **Core Infrastructure (`backend/app/core/`):** Config, security (JWT/password hashing), database session, rate limiting, logging.
2. **Database Models (`backend/app/models/`):** 30 relational entities with foreign keys, indexes, and Alembic migrations.
3. **Auth & User Settings (`backend/app/api/auth.py`, `users.py`):** Registration, login, email verification token flow, password reset, RBAC, audit logs.
4. **Exchange Calendar (`backend/app/services/calendar_service.py`):** Timezone-aware market sessions, pre/post-market, holiday rules.
5. **Market Data Providers (`backend/app/providers/`):** Unified `MarketDataProvider` interface + adapters (CoinGecko public/free tier, Twelve Data, Finnhub, Polygon, Alpha Vantage, FMP) with explicit freshness & attribution.
6. **Quant & Analytical Engine (`backend/app/engines/`):**
   - `indicators.py` (RSI, MACD, Stochastic, ADX, CCI, ROC, EMA, SMA, VWAP, ATR, Bollinger, StdDev, HV)
   - `structure.py` (Swing pivots, HH/HL/LH/LL, BOS, CHoCH, S/R)
   - `smart_money.py` (Liquidity pools/sweeps, Order Blocks, FVG, Breaker/Mitigation, Premium/Discount)
   - `risk.py` (R:R, volatility stop, position sizing, drawdown, no-trade/late-entry warnings)
   - `backtester.py` (Look-ahead-free bar-by-bar simulation, slippage, fees, Sharpe, equity curve)
7. **AI Intelligence Engine (`backend/app/services/ai_service.py`):** Combines deterministic engine outputs + optional Vision/LLM chart interpretation into the 19-section evidence-backed `AnalysisReport`.
8. **User Tools (`backend/app/api/`):** Screeners, Watchlists, Portfolios, Alerts, Economic Calendar, Research Notes, File Uploads, Exports.
9. **Frontend (`frontend/`):** Institutional terminal UI with 19 navigation views, responsive breakpoints, dark/light themes, Lightweight Charts, and interactive workflows.
