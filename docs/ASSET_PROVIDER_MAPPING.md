# Asset Provider Mapping

| Asset Category | Primary Provider | Identifier Used | Dynamic Sync Endpoint | Limitations |
| :--- | :--- | :--- | :--- | :--- |
| **Cryptocurrency** | CoinGecko (`/coins/markets`) | `coingecko_id` | `POST /api/v1/markets/assets/sync?category=crypto` | Top coins paginated; public rate limit ~30/min |
| **US Treasury Bonds & Bills** | US Treasury Fiscal Data (`/auctions_query`) | `cusip` (`UST-<cusip>`) | `POST /api/v1/markets/assets/sync?category=bonds` | Covers US sovereign Bills/Notes/Bonds/TIPS/FRN |
| **Equities, ETFs, Mutual Funds, Indices, Forex, Commodities** | Yahoo Finance (`/v1/finance/search`) | `symbol` | `GET /api/v1/markets/assets/discover?q=...` | ISIN/FIGI enrichment limited on public endpoint; full global exchange master requires TwelveData/Finnhub/OpenFIGI key |
| **Corporate & Non-US Sovereign Bonds** | Unconfigured | N/A | Requires licensed feed | Not fabricated |
