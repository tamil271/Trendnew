# Database & Cache Synchronization Audit

**Audit Timestamp (UTC):** `2026-12-01T19:50:35Z`

## Observed Database State (`backend/meridian.db`)
- **`instruments`:** `130` rows (`CoinGecko`: 40, `US Treasury Fiscal Data`: 25, `Yahoo Finance`: 28, `bootstrap_reference`: 37).
- **`asset_status` Inconsistency:** `80` rows have lowercase `'active'` (legacy) and `50` rows have `'Active'`. Both work in `/instruments` (`in_(["Active", "active", "Verified"])`), but should be normalized to `'Active'`.
- **`market_data`:** `65` persisted latest-quote snapshots.
- **`historical_candles`:** `0` rows (candles are not persisted to DB after provider fetch; only cached in memory for 120s).
- **`economic_events`:** `6` static rows (`Reference Macro Schedule`).
- **`asset_sync_logs`:** `21` successful sync runs (`CoinGecko`: 4, `US Treasury Fiscal Data`: 4, `Yahoo Finance`: 13).
- **Redis:** Not running in local SQLite dev mode (`REDIS_URL=""`); in-memory `TTLCache` is active (`45s` quotes, `120s` candles).
