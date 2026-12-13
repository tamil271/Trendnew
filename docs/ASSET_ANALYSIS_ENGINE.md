# Universal Asset Analysis Engine

## 1. Buy / Hold / Sell Decision Intelligence
Classifications: `BUY-LEANING`, `HOLD-LEANING`, `SELL-LEANING`, `NEUTRAL`, `AVOID / INSUFFICIENT DATA`.

### Two Separate Modes (Never Mixed)
1. **Investment Mode (Long-Term):** Evaluates long-term trend (price vs SMA200/EMA200), annualized historical volatility, max drawdown, valuation/yield context (where available from real metadata), and structural support.
2. **Trading Mode (Short-Term):** Evaluates short-term market structure (BOS/CHoCH), momentum (RSI, MACD, Stochastic, ADX), ATR-based stop distance, late-entry extension, and liquidity sweeps.

## 2. Risk & Quantitative Calculations
- **Indicators:** RSI(14), MACD(12,26,9), SMA(20,50,200), EMA(20,50,200), Bollinger Bands(20,2), ADX(14), ATR(14), Stochastic(14,3,3), VWAP, Ichimoku Cloud (Tenkan 9, Kijun 26, Senkou A/B), OBV, Fibonacci Retracements (23.6%, 38.2%, 50%, 61.8%, 78.6%).
- **Risk Metrics:** Annualized Historical Volatility, Maximum Drawdown (%), Sharpe Ratio, Sortino Ratio, Historical 95% Value at Risk (VaR), Expected Shortfall (CVaR 95%).
- **Bond Math:** Current Yield, Yield to Maturity (numerical solver), Macaulay Duration, Modified Duration, Convexity, and +/-100 bps & +/-200 bps interest rate shock price impact.
