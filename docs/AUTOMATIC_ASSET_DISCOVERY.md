# Automatic New Asset Discovery

## 1. Provider Coverage & Refresh Schedules
- **Incremental Discovery (`DISCOVERY_INCREMENTAL_MINUTES=60`):**
  - **CoinGecko (`/coins/markets`):** Discovers top/newly ranked cryptocurrencies.
  - **US Treasury Fiscal Data (`/auctions_query`):** Discovers newly auctioned US Treasury Bills, Notes, Bonds, TIPS, and FRNs with CUSIP, maturity, and coupon.
  - **Yahoo Finance (`/v1/finance/search`):** Discovers newly indexed ETFs, equities, mutual funds, and indices.
- **Daily Full Reconciliation (24h):** Reconciles multi-page crypto, US Treasury auctions, and major ETF/equity families.
- **Retry Policy:** Failed jobs retry up to 2 times with exponential backoff (`discovery_scheduler.py`) and record `retry_count` and `error_message` in `asset_sync_logs`.
- **Limitations:** Real-time IPO/corporate-bond/ISIN-level exchange feeds (e.g., Polygon/Finnhub/OpenFIGI) require licensed API credentials; unconfigured feeds never create fabricated records.

## 2. Asset Lifecycle States
`Discovered` → `Pending verification` → `Verified` → `Active` → `Suspended` / `Delisted` / `Expired`.
Delisted and expired assets have `is_active=False` so they are excluded from default search while preserving all historical candles, analyses, and portfolio transactions.

## 3. Admin Discovery Monitoring
Available under **Settings → Admin → Asset Discovery Monitoring** (`/api/v1/monitoring/discovery`, `/discovery/run`, `/discovery/status/{symbol}`).
