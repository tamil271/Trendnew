# Product Requirements Document (PRD)

## 1. Vision & Scope
Build **Meridian Terminal** (an independent Global AI Market Intelligence Platform) that delivers institutional-grade market discovery, real-time/historical charting, deterministic technical & smart-money analysis, evidence-backed AI chart reports, portfolio & risk management, backtesting, screeners, alerts, economic calendar, and a research workspace.

**Disclaimer:** Analytical and educational software only. Does not provide personalized investment advice, brokerage execution, or guaranteed-profit predictions.

---

## 2. Core Functional Modules
1. **Global Market Coverage (10 Modules):**
   - Equities (NSE, BSE, NYSE, NASDAQ, LSE, TSE, HKEX, SSE)
   - ETFs (US, India, Global, Sector, Index, Bond, Commodity, Dividend)
   - Cryptocurrency (BTC, ETH, SOL, XRP, etc.)
   - Forex (Majors, Minors, Exotics, Currency Strength, Economic Calendar)
   - Commodities (Gold, Silver, Crude Oil, Natural Gas, Copper)
   - Indices (NIFTY 50, BANK NIFTY, SENSEX, S&P 500, NASDAQ 100, Dow Jones, FTSE 100, DAX, Nikkei 225)
   - Bonds & Fixed Income (Government, Corporate, Treasuries, Yield Curves)
   - Options & Futures (Chains, Greeks, OI, IV, Basis)
   - Money Market (T-Bills, Short-term rates, MMFs)
   - Global Market Overview (Timezone-aware open/closed/pre/post-market sessions, holidays)
2. **AI Market Intelligence Engine:**
   - Chart screenshot upload + Instrument/Timeframe analysis + Multi-timeframe comparison.
   - Deterministic engines: Market Structure (BOS, CHoCH, HH/HL/LH/LL), Smart Money (FVG, Order Blocks, Liquidity Pools/Sweeps, Breaker/Mitigation Blocks, Premium/Discount), Momentum (RSI, MACD, Stochastic, ADX, CCI, ROC, EMA/SMA, VWAP), Volatility (ATR, Bollinger, StdDev, HV, Regimes), Price Action, and Risk Intelligence.
   - **19-Section Structured Report** with explicit labels (`Bullish`, `Bearish`, `Neutral`, `Mixed`, `Insufficient data`) and numeric evidence.
3. **User Productivity & Quant Tools:**
   - Market Screener (custom filters + saved presets)
   - Watchlists (multiple lists, asset grouping, notes, alerts)
   - Portfolio Management (multi-portfolio, buy/sell ledger, realized/unrealized P&L, allocations)
   - Backtesting Engine (look-ahead-free, slippage/commission, Sharpe, max drawdown, equity curve)
   - Economic Calendar (timezone-converted macro & earnings events)
   - Alert Engine (price, % move, indicator, volume spike)
   - Research Workspace (notes, saved reports, screenshot attachments, CSV/PDF export)

---

## 3. Non-Functional Requirements
- **Data Integrity:** Never fabricate live prices; label delayed data, show timestamps and source attribution, and show clean empty states when provider credentials are missing.
- **Security:** JWT + bcrypt/argon2 auth, RBAC, rate limiting, input validation, audit logging, no secrets in frontend.
- **Responsiveness:** Full usability at `360px`, `390px`, `768px`, `1024px`, `1440px`, and `1920px`.
