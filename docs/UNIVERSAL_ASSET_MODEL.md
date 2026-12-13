# Universal Asset Model

## Architecture: Shared Core + Specialized Adapters

```text
UniversalAssetEngine
 ├── EquityAdapter        (stocks: valuation, financial quality, dividends, company profile)
 ├── ETFAdapter           (ETFs: expense ratio, AUM, tracking error, NAV/premium, comparison)
 ├── BondAdapter          (bonds: YTM, current yield, duration, convexity, rate shocks)
 ├── CryptoAdapter        (crypto: spot, market cap, dominance context, 24/7 volatility)
 ├── ForexAdapter         (forex: pip size, currency strength/session, macro drivers)
 ├── CommodityAdapter     (commodities: contract unit, supply/demand drivers, seasonality)
 ├── IndexAdapter         (indices: benchmark constituents context, macro breadth)
 ├── DerivativeAdapter    (futures & options: contract multiplier, basis, Greeks/OI notes)
 └── MutualFundAdapter    (mutual funds: NAV, expense ratio, category, long-term compounding)
```

Each adapter defines:
1. `relevant_sections`: Which domain panels apply (prevents showing equity P/E on a bond or bond duration on an ETF).
2. `compute_specifics(instrument, candles, quote)`: Deterministic calculations and provider-sourced fields.
3. `beginner_guide(instrument)`: Plain-English explanation of what the asset is, what moves its price, and key risks.
