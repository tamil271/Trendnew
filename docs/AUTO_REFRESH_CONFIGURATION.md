# Auto-Refresh Configuration (`frontend/src/lib/refreshConfig.ts`)

| Category | Interval | Rationale |
| :--- | :--- | :--- |
| `crypto`, `forex` | `45s` | 24/7 continuous trading; aligns with CoinGecko 45s quote cache |
| `equities`, `etfs`, `indices`, `commodities`, `options_futures` | `90s` | Yahoo Finance 15m delayed feed; avoids rate limits |
| `bonds`, `money_market`, `mutual_funds` | `300s` (5m) | Lower-frequency yield / EOD NAV instruments |
| `news` | `120s` (2m) | Headline publication cadence |
| `calendar` | `600s` (10m) | Event-driven macro schedule |
| **Background Tab (`document.hidden`)** | **Paused (`false`)** | Stops polling when tab is inactive; revalidates on focus (`refetchOnWindowFocus: true`) |
