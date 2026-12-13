# API Cache & Request Optimization Strategy

1. **Global TanStack Query Policy (`frontend/src/main.tsx`):**
   - `staleTime: 30_000` (30s): Prevents duplicate requests when navigating rapidly between views.
   - `gcTime: 300_000` (5m): Preserves cached view state for instant stale-while-revalidate rendering.
   - `refetchOnWindowFocus: true`: Revalidates stale data immediately when returning to the browser tab.
   - `retry: 2` with exponential backoff (`1s`, `2s`, capped at `10s`).
2. **Backend TTL Cache & Bounded Concurrency (`market_data.py`, `markets.py`):**
   - Quote `TTLCache`: `45s`; Candle `TTLCache`: `120s`.
   - `POST /api/v1/markets/quotes/batch` limits batches to `25` symbols with `asyncio.Semaphore(5)` concurrency.
   - `GET /api/v1/markets/instruments` returns `cached_quote` from `MarketData` DB for instant table rendering while `batchQuotesQ` revalidates in the background.
