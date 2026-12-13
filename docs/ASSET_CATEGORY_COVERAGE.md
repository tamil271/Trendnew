# Asset Category Coverage Audit

| Category | Prices & OHLCV | Asset Master Sync | Fundamentals / Specifics | Missing / Licensed-Only |
| :--- | :--- | :--- | :--- | :--- |
| **Stocks & IPOs** | Yahoo Finance (15m delayed) | Yahoo Finance Search (`28` synced) | **Static `pe_ratio` / `market_cap_bn` on bootstrap rows** | Financial statements (Income/Balance/Cashflow), Insider/13F, Earnings Calendar |
| **ETFs & Funds** | Yahoo Finance (15m delayed / EOD) | Yahoo Finance Search | **Static `expense_ratio` / `aum_bn` on bootstrap rows** | Live ETF holdings, Tracking error, NAV premium/discount |
| **Bonds** | Yahoo Finance (`^TNX`, `^IRX` only) | US Treasury Fiscal Data (`25` Bills/Notes/Bonds) | Deterministic YTM, Duration, Convexity, Rate Shocks | Corporate bonds, International sovereign yields (`IN10Y`) |
| **Crypto** | CoinGecko (Near-RT ~28–64s) | CoinGecko `/coins/markets` (`40` synced) | Market cap, 24h vol, volatility | Circulating/Max supply, On-chain metrics |
| **Forex** | Yahoo Finance (15m delayed) | Bootstrap + Yahoo Search | Pip size, volatility | Central bank policy rate feed |
| **Indices & Commodities** | Yahoo Finance (15m delayed) | Bootstrap + Yahoo Search | OHLCV, volatility, structure | Index constituents, Options chains/Greeks |
| **News & Calendar** | Yahoo Finance News (RT) | On-demand | Publisher & timestamp attribution | Live Economic Calendar API (currently 6 static seed rows) |
