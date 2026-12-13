# Recommended Fixes & Priority Sequence

## Priority Order (Pending User Approval)
1. **P0 (CRITICAL):** Remove hardcoded `pe_ratio`, `market_cap_bn`, `expense_ratio`, `aum_bn` from `backend/app/services/seed_service.py` (or label as `"Unavailable (requires licensed fundamental feed)"` until fetched from Yahoo `quoteSummary`/FMP/Finnhub).
2. **P1 (HIGH):** Wire live Economic Calendar provider (e.g. Finnhub/TradingEconomics when key configured, or clearly label static `Reference Macro Schedule` in UI) and fix `MarketData` cached-row fallback in `market_data.py` to compute `data_age_seconds` & `freshness_status="STALE"` properly.
3. **P1 (HIGH):** Connect frontend `DashboardView` / `AssetIntelligenceView` to `WS /api/v1/markets/ws/quotes/{symbol}` with reconnect + fallback to REST polling, and surface WebSocket + Data Audit metrics in `SettingsView`.
4. **P2 (MEDIUM):** Persist fetched OHLCV candles to `historical_candles` table, normalize legacy `'active'` → `'Active'` in `instruments`, and add background alert-evaluation worker.
5. **P3 (LOW):** Move `PROBE_SYMBOLS` in `monitoring.py` to dynamic DB query (1 active symbol per asset class).
