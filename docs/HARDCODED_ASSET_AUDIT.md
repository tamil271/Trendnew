# Hardcoded Asset Catalogue Audit

**Audit Date (UTC):** `2026-12-01T19:28:00Z`

## 1. Identified Hardcoded & Static Asset References

| File & Line | Asset Category | Current Source | Classification | Recommended Correction |
| :--- | :--- | :--- | :--- | :--- |
| `backend/app/services/seed_service.py:34-92` | All 10 categories (`INSTRUMENTS` tuple list) | Static Python list (47 items) with hardcoded `pe_ratio`, `market_cap_bn`, `expense_ratio`, `aum_bn` | **Static / Hardcoded** | Replace static fundamental guesses with dynamic provider synchronization (`asset_sync_service.py`) storing `data_provider` & `last_synced_at`. |
| `frontend/src/views/DashboardView.tsx:42` | Mixed (`BTC-USD`, `ETH-USD`, `AAPL`, `RELIANCE.NS`, `EURUSD`, `XAUUSD`) | Hardcoded array in JSX | **Static / Hardcoded** | Fetch top active instruments dynamically from `GET /api/v1/markets/instruments?limit=6`. |
| `frontend/src/views/AssetIntelligenceView.tsx:26` | ETFs (`"SPY,QQQ,NIFTYBEES.NS"`) | Hardcoded default input string | **Static default** | Populate default comparison peers dynamically from `/api/v1/markets/instruments?asset_class=etfs&limit=3`. |
| `backend/app/api/monitoring.py:11-22` | Monitoring probe list (`PROBE_SYMBOLS`) | Static list of 10 probe symbols | **Static probe config** | Keep as configurable health probe targets or query 1 active instrument per asset class from DB. |
| `backend/app/providers/market_data.py:86-102` | Forex, Commodities, Bonds (`YAHOO_SYMBOL_MAP`) | Static symbol translation map | **Provider mapping** | Preserve as symbol-normalization mapping while storing `provider_id` directly on `Instrument`. |
| `frontend/src/views/MarketsView.tsx:100-190` | All asset tables | DB query without pagination, country filter, ISIN search, or live discovery | **DB-backed (Incomplete)** | Add pagination (`limit`/`offset`/`total`), `country` & `exchange` filters, ISIN search, and live provider discovery/sync. |
| `backend/app/models/market.py:42-60` | `Instrument` schema | Missing `isin`, `figi`, `provider_id`, `industry`, `issuer`, `bond_maturity`, `coupon_rate`, `asset_status`, `data_provider`, `last_synced_at` | **Schema gap** | Extend `Instrument` model + add `AssetSyncLog` table. |

## 2. Unsupported / Licensed-Feed-Dependent Categories
- **Corporate Bonds & Non-US Sovereign Bonds (e.g. `IN10Y`):** No free keyless global bond master API is available; US Treasury securities are dynamically synced via the public **U.S. Treasury Fiscal Data API**, while corporate/international bonds require licensed feeds (e.g., OpenFIGI/Refinitiv/Bloomberg/TwelveData).
- **Options Chains & Level-2 Order Books:** Require licensed OPRA/NSE derivatives feeds.
