# Page-Level API Fetching Audit (Before & Target)

**Audit Timestamp (UTC):** `2026-12-01T20:03:00Z`

| Page / View | Before State | Target State |
| :--- | :--- | :--- |
| **Global Markets (`MarketsView overview`)** | Fetched `/markets/overview` only (no index prices, no news widget). | Parallel auto-fetch of `/markets/overview`, key global indices batch quotes, and `/markets/news?category=macro`. |
| **Asset Catalogues (`Stocks`, `ETFs`, `Crypto`, `Forex`, `Bonds`, `Indices`, `Commodities`, `Mutual Funds`)** | Fetched `/markets/instruments` metadata only; prices required manual click on `Quote`. | Auto-fetch `/markets/instruments` + background `POST /markets/quotes/batch` for visible 20 symbols with provider-aware refresh & freshness badges. |
| **Dashboard (`DashboardView`)** | Fetched `overview`, `quote` + WS, `candles`, `featured-instruments`. | Add parallel `Global News` snapshot widget + visibility-aware refresh intervals. |
| **Asset Intelligence (`AssetIntelligenceView`)** | Fetched `/assets/{symbol}/intelligence` via 60s REST poll. | Wire `useQuoteSocket(selectedSymbol)` for live WS updates + explicit `Updating` / `Live` / `Delayed` / `Stale` / `Unavailable` badges. |
| **News & Calendars (`GlobalNewsView`, `CalendarView`)** | `GlobalNewsView` 120s poll; `CalendarView` no `refetchOnWindowFocus`. | Visibility-aware `120s` (news) / `600s` (calendar) auto-revalidation. |
| **QueryClient (`main.tsx`)** | `refetchOnWindowFocus: false`, no `staleTime`. | `staleTime: 30_000`, `refetchOnWindowFocus: true`, exponential backoff retry, tab-visibility pause. |
