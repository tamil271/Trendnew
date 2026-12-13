# Dynamic Asset Synchronization Implementation

## Backend (`backend/app/services/asset_sync_service.py` & `backend/app/api/markets.py`)
1. `_upsert_instrument(...)`: Normalizes `exchange_code`, `asset_class_code`, `data_provider`, and `last_synced_at`, deduplicating on `Instrument.symbol` and never overwriting existing valid fields (`isin`, `sector`, `issuer`) with `None` or empty values.
2. `sync_coingecko_assets(db, page, per_page)`: Paginated crypto master + spot quote sync.
3. `sync_us_treasury_bonds(db, page_size)`: Dynamic US Treasury Bill/Note/Bond sync with real CUSIP, maturity date, and coupon rate.
4. `discover_and_sync_yahoo(db, query, quotes_count)`: Live search & upsert across equities, ETFs, mutual funds, indices, forex, and commodities.

## Frontend (`DashboardView.tsx` & `MarketsView.tsx`)
- Replaced hardcoded Dashboard symbol array with `GET /api/v1/markets/instruments?limit=6`.
- Added search by symbol/name/ISIN, country & exchange filters, pagination (`limit=20`), loading/empty/error states, `data_provider` + `last_synced_at` columns, and **Sync Live Assets / Discover** button.
