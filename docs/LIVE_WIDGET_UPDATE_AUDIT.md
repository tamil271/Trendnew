# Live Widget Update Audit

## Verified Behaviour
1. **Immediate Render + Background Revalidation:** Opening any asset page (`Stocks`, `ETFs`, `Crypto`, `Forex`, `Bonds`, etc.) renders the Asset Master table immediately with `cached_quote` (labeled `CACHED`) while `POST /markets/quotes/batch` fetches fresh/delayed provider quotes in the background (labeled `UPDATING` → `FRESH` / `DELAYED` / `STALE` / `UNAVAILABLE`).
2. **Independent Widget Isolation:** Each widget on `Dashboard`, `Global Markets`, and `Asset Intelligence` uses its own TanStack Query key (`overview`, `overview-indices-quotes`, `overview-macro-news`, `batch-quotes`, `asset-intelligence`). A failure in one widget does not block others.
3. **WebSocket Streaming:** `useQuoteSocket(selectedSymbol)` connects to `WS /api/v1/markets/ws/quotes/{symbol}` via Vite's `ws: true` proxy, receiving 15s quote frames + `heartbeat_utc` with automatic exponential-backoff reconnection.
