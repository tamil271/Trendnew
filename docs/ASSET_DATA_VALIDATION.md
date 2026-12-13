# Asset Data Validation & Traceability

1. **Traceable Provenance:** Every instrument exposes `data_provider` and `last_synced_at`; every quote exposes `data_source`, `provider_timestamp`, `fetched_at`, `data_age_seconds`, `is_delayed`, and `freshness_status` (`FRESH`, `DELAYED`, `STALE`, `UNAVAILABLE`).
2. **Failure Safety:** Provider HTTP errors or empty payloads log a `failed` entry in `asset_sync_logs` and never insert fake/fallback records.
3. **No Silent Overwrites:** `_upsert_instrument` preserves existing `isin`, `figi`, `issuer`, `sector`, and `metadata_json` keys when a partial response omits them.
