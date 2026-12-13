# AI Market Intelligence Engine Design

## 1. Core Principle: Deterministic First, Explainable AI Second
LLMs never compute technical indicators or market structure geometry. All numerical calculations are executed deterministically in Python (`backend/app/engines/`), and the AI layer synthesizes verified numerical evidence (and optional chart screenshot vision) into a structured, 19-section report.

## 2. Deterministic Sub-Engines
1. **Market Structure Engine (`structure.py`):**
   - Swing High / Swing Low detection (configurable N-bar fractal pivots).
   - Sequence classification: `HH`, `HL`, `LH`, `LL`.
   - **BOS (Break of Structure):** Close beyond prior swing in trend direction.
   - **CHoCH (Change of Character):** Close beyond prior counter-trend swing.
   - Support & Resistance clustering via pivot density.
2. **Smart Money Engine (`smart_money.py`):**
   - **Fair Value Gaps (FVG):** 3-candle imbalance where `candle[i-1].high < candle[i+1].low` (bullish) or `candle[i-1].low > candle[i+1].high` (bearish), tracked for mitigation.
   - **Order Blocks (OB):** Last opposing candle prior to an impulsive BOS/FVG move.
   - **Liquidity Pools & Sweeps:** Equal highs/lows within tolerance (`0.15%`) and wick-beyond-close-inside sweeps.
   - **Premium / Discount Zones:** Equilibrium (`50%`) of the active dealing range.
3. **Momentum Engine (`indicators.py`):** RSI(14), MACD(12,26,9), Stochastic(14,3,3), ADX(14), CCI(20), ROC(12), EMA(20/50/200), SMA(20/50/200), VWAP.
4. **Volatility Engine (`indicators.py`):** ATR(14), Bollinger Bands(20, 2.0), StdDev(20), Historical Volatility (annualized), Volatility Regime (`Low` / `Normal` / `High` / `Squeeze Breakout`).
5. **Risk Intelligence (`risk.py`):** Volatility-adjusted stop distance (`1.5x ATR`), R:R ratio, position sizing calculator, no-trade warnings (e.g., `ADX < 18` chop or `Insufficient data`), late-entry warnings (price extended > `2.0x ATR` from EMA20).

## 3. 19-Section Structured Report Output
Every report outputs:
1. Instrument Information | 2. Exchange & Asset Class | 3. Analysis Timestamp | 4. Data Source & Freshness | 5. Selected Timeframe | 6. Market Structure | 7. Trend Direction | 8. Momentum | 9. Volatility | 10. Liquidity | 11. Support & Resistance | 12. Smart Money Observations | 13. Technical Indicator Results | 14. Bullish Scenario | 15. Bearish Scenario | 16. Neutral Scenario | 17. Risk Factors | 18. Invalidating Conditions | 19. Overall Analytical Summary.

Labels are strictly one of: `Bullish`, `Bearish`, `Neutral`, `Mixed`, `Insufficient data`.
