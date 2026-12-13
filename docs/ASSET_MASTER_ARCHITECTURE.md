# Asset Master Architecture

## 1. Centralized `Instrument` Schema (`backend/app/models/market.py`)
Every asset across all 10 categories is stored in `instruments` with:
- Core identifiers: `symbol`, `name`, `isin`, `figi`, `provider_id`
- Classification: `exchange_id` (FK), `asset_class_id` (FK), `sector`, `industry`, `country`, `base_currency`, `quote_currency`
- Fixed Income fields: `issuer`, `bond_maturity`, `coupon_rate`
- Traceability: `asset_status`, `data_provider`, `last_synced_at`, `metadata_json`

## 2. Synchronization Audit Trail (`asset_sync_logs`)
`AssetSyncLog` records `provider`, `asset_class`, `status` (`success`/`failed`), `records_created`, `records_updated`, `error_message`, and `synced_at` (UTC).
