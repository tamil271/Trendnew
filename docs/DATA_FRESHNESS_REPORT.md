# Data Freshness Report

## Timestamp Pipeline
Every quote now carries timezone-aware UTC timestamps:
- `provider_timestamp`: Upstream `regularMarketTime` (Yahoo Finance) or `last_updated_at` (CoinGecko).
- `fetched_at`: Backend UTC received timestamp.
- `data_age_seconds`: `Current UTC Time - provider_timestamp`.
- `freshness_status`: `FRESH` (`<120s` and `is_delayed=False`), `DELAYED` (`is_delayed=True` or `120s..3599s`), `STALE` (`>=3600s`), `UNAVAILABLE`.

## Observed Measurements (`2026-12-01T19:14:40Z`)
| Symbol | Provider | Provider Timestamp | Backend Received | Data Age | Classification |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `BTC-USD` | CoinGecko | `last_updated_at` | `19:14:38.41Z` | `64.4s` | **FRESH** (Healthy) |
| `NVDA` | Yahoo Finance | `regularMarketTime` | `19:14:37.68Z` | `0.7s` (delayed feed) | **DELAYED** |
| `US10Y` | Yahoo Finance | `regularMarketTime` | `19:14:38.02Z` | `903.0s` | **DELAYED** |
| `VFIAX` | Yahoo Finance | Prior EOD NAV | `19:14:40.03Z` | `22003.0s` | **STALE** (Expected EOD mutual fund) |
| `IN10Y` | Unconfigured | `null` | `null` | `null` | **UNAVAILABLE** |
