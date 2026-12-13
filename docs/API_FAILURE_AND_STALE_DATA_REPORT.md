# API Failure & Stale Data Report

## Observed Behaviour on Failure / Unconfigured Feeds
1. **Missing Keys (`TwelveData`, `Finnhub`, `AlphaVantage`, `Polygon`, `FMP`):** Explicitly reported as `Disconnected` in `GET /api/v1/monitoring/health`; never fabricated.
2. **Unavailable Instruments (`IN10Y`):** Returns `available: false`, `data_source: "unconfigured"`, `freshness_status: "UNAVAILABLE"`.
3. **Fallback to Cached DB (`MarketData`):** When live providers fail, `market_data_router` falls back to last persisted `MarketData` row labeled `"{source} (cached)"` and `is_delayed: True` — **however**, `compute_freshness` is not re-run on that cached `MarketData.fetched_at` row, so `freshness_status` defaults to `"UNAVAILABLE"` instead of `"STALE"`!
4. **Mutual Funds (`VFIAX`):** Yahoo returns prior EOD NAV (~22,000s old), correctly flagged `STALE`.
