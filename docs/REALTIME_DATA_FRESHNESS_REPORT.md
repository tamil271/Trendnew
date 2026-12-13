# Real-Time Data Freshness Report

**Audit Timestamp (UTC):** `2026-12-01T19:50:35Z`

## Live Measured Probes
| Symbol | Provider | Provider Timestamp | Backend Received | Data Age | Freshness Label | Frontend Auto-Refresh |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `BTC-USD` | CoinGecko | `2026-12-01T19:50:07Z` | `19:50:35Z` | `28.6s` | **Near-Real-Time (`FRESH`)** | `60s` TanStack Query polling |
| `NVDA` | Yahoo Finance | `2026-12-01T19:50:33Z` | `19:50:35Z` | `2.2s` (15m delayed feed) | **Delayed (`DELAYED`)** | `60s` TanStack Query polling |
| `VFIAX` | Yahoo Finance | Prior EOD NAV | `19:14:40Z` | `22003.0s` | **Historical / EOD (`STALE`)** | `60s` polling |
| `IN10Y` | Unconfigured | `null` | `19:50:35Z` | `null` | **Unavailable (`UNAVAILABLE`)** | N/A |

## Key Findings
- **Frontend Polling:** Works via `refetchInterval: 60_000` (quotes/intelligence) and `120_000` (candles), plus `refetchOnWindowFocus: true`.
- **WebSocket Gap:** Backend `WS /api/v1/markets/ws/quotes/{symbol}` exists, but **no frontend component subscribes to it** yet; all UI updates rely on REST polling.
- **Candle Cache:** `historical_candles` DB table has `0` rows; candles live only in the `120s` in-memory `TTLCache`.
