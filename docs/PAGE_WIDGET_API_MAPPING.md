# Page-to-Widget API Mapping

| Page | Widget(s) | Endpoint(s) | Auto-Refresh |
| :--- | :--- | :--- | :--- |
| **Dashboard** | Active Quote + WS, Chart, Global Sessions, Latest News | `WS /markets/ws/quotes/{sym}`, `GET /markets/instruments/{sym}/quote`, `/candles`, `/markets/overview`, `/markets/news` | WS 15s / REST 60s–120s |
| **Global Markets** | Global Indices Strip, Exchange Sessions Table, Macro Headlines | `POST /markets/quotes/batch`, `GET /markets/overview`, `GET /markets/news?category=macro` | 90s / 120s |
| **Stocks / ETFs / Crypto / Forex / Bonds / Indices / Commodities / Mutual Funds** | Dynamic Asset Table + Live/Delayed Row Quotes | `GET /markets/instruments?paginated=true` + `POST /markets/quotes/batch` | Category-aware (`45s` / `90s` / `300s`) |
| **Asset Intelligence** | Header + WS, Chart, Decision Intelligence, Adapter, Technicals, Risk, News, Peers | `GET /assets/{sym}/intelligence` + `WS /markets/ws/quotes/{sym}` | WS 15s / REST 90s |
| **Global Financial News** | Category News Feed | `GET /markets/news?category={cat}` | 120s |
| **Economic & Earnings Calendar** | Macro Events / Earnings Notice | `GET /calendar/events` | 600s |
| **Settings & Monitoring** | API Health + Discovery Monitoring | `GET /monitoring/health`, `GET /monitoring/discovery` | 30s / 60s |
