# Testing Strategy

## 1. Backend Automated Tests (`pytest`)
- **Auth & RBAC:** Registration, login, invalid credentials, token validation, user isolation (User A cannot access User B's portfolio/watchlist).
- **Database & Models:** Relational integrity across all 30 entities.
- **Exchange Calendar & Timezones:** Market open/closed/pre/post-market transitions, holiday overrides, IANA timezone conversions (IST, EST/EDT, GMT/BST, JST, HKT).
- **Quant & Analytical Engines:** Deterministic verification of RSI, MACD, ATR, Bollinger Bands, BOS/CHoCH, FVG, Order Blocks, Risk/Position Sizing using synthetic OHLCV fixtures.
- **Backtester:** Look-ahead bias prevention, commission/slippage deduction, equity curve, Sharpe ratio, max drawdown.
- **Portfolio & Alerts:** Average cost basis, realized/unrealized P&L on partial sells, alert trigger evaluation.
- **AI Report Validation:** 19-section schema completeness, valid bias labels, empty/insufficient data handling.

## 2. Frontend Automated & Responsive Verification
- TypeScript typecheck (`tsc --noEmit`) & Vite production build (`npm run build`).
- Component/unit tests (Vitest) + responsive layout verification at `360px`, `390px`, `768px`, `1024px`, `1440px`, and `1920px`.

## 3. Rules
- Synthetic fixtures are strictly isolated to `backend/tests/` and never used as fake live market data in production.
