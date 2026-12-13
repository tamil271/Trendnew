# User Workflows — Reference & Target Platform

## 1. Reference Platform Observable Workflows (Verified)
1. **Discovery & Onboarding:**
   - Visitor lands on `truetrendview.com` → views live TradingView ticker tape → reads ZEM AI value proposition → inspects `/features` and `/how` → compares `/pricing` (INR plans) → clicks `/signup` (`app.truetrendview.com/signup`).
2. **ZEM AI Chart Analysis Workflow (Publicly Described):**
   - **Step 1 (Input):** User either uploads a chart screenshot OR selects a market symbol (e.g., `NIFTY 50`) and timeframe (e.g., `15 min`).
   - **Step 2 (Processing):** ZEM AI processes structure, momentum, liquidity, and risk.
   - **Step 3 (Output):** User reviews structured output cards: Insight Summary, Market Bias, Confidence Level, and Risk Environment.

---

## 2. Target Platform Core User Workflows (Our Independent Design)

### 2.1 Global Market Discovery & Session Monitoring
- User opens **Global Markets** → sees live exchange status (Open / Closed / Pre-Market / Post-Market), exchange-local time, user-local time, next open/close countdown, and upcoming holidays across NSE, BSE, NYSE, NASDAQ, LSE, TSE, HKEX, SSE, and 24/7 Crypto.

### 2.2 Evidence-Based AI & Quantitative Chart Analysis
- User navigates to **AI Analysis** → selects an instrument & timeframe (or uploads a chart screenshot) → chooses analysis depth (`Standard` / `Deep Multi-Timeframe`).
- Backend runs **deterministic engines** (Market Structure BOS/CHoCH, Smart Money FVG/Order Blocks/Liquidity Pools, Momentum, Volatility, Risk) and optionally invokes a Vision/LLM provider for contextual synthesis.
- User receives a **19-section structured report** where every conclusion (Bullish / Bearish / Neutral / Mixed / Insufficient data) cites exact numeric evidence (e.g., `RSI(14) = 62.4`, `Bullish FVG at 24,180–24,215`).

### 2.3 Screening, Watchlists & Alerts
- User filters instruments in **Screeners** (price, volume, RSI, sector, exchange, P/E, expense ratio) → saves screener → adds symbols to **Watchlists** → sets **Alerts** (price threshold, % change, RSI cross, volume spike) → receives in-app notifications.

### 2.4 Portfolio, Risk & Backtesting
- User creates a **Portfolio** → logs Buy/Sell transactions → inspects average cost, realized/unrealized P&L, asset/sector/country/currency allocation, and risk metrics.
- User opens **Backtesting** → defines entry/exit rules (e.g., EMA crossover + RSI filter), stop-loss, take-profit, commission, and slippage → runs historical simulation → reviews equity curve, Sharpe ratio, profit factor, win rate, and max drawdown.

### 2.5 Research Workspace & Export
- User saves any AI analysis report or chart screenshot to **Research** → attaches markdown notes → compares instruments side-by-side → exports to **CSV** or **PDF**.
