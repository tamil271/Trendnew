# Data Source Inventory

**Audit Timestamp (UTC):** `2026-12-01T19:50:35Z`

## 1. Active & Configured Data Sources
| Source | Type | Categories | Auth | Status | Storage / Cache |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **CoinGecko REST** (`/simple/price`, `/coins/{id}/ohlc`, `/coins/markets`) | External API | Crypto | Public | **Active** | `45s` quote / `120s` candle `TTLCache` + `market_data` / `instruments` DB |
| **Yahoo Finance REST** (`/v8/finance/chart`, `/v1/finance/search`) | External API | Equities, ETFs, Bonds (US yields), Forex, Commodities, Indices, Futures, Mutual Funds, News | Public | **Active** | `45s` quote / `120s` candle `TTLCache` + `market_data` / `instruments` DB |
| **US Treasury Fiscal Data** (`/auctions_query`) | External API | US Treasury Bills, Notes, Bonds, TIPS, FRNs | Public | **Active** | `instruments` DB (`25` records) |
| **TwelveData / Finnhub / AlphaVantage / Polygon / FMP** | External API | Global Equities, Fundamentals, Earnings | API Key | **Disconnected** (Keys unset) | N/A |
| **OpenAI / Gemini** | External AI | Chart Vision & Narrative | API Key | **Disconnected** (Deterministic engine active) | `ai_analyses` / `analysis_reports` DB |
| **Bootstrap Reference Seed** (`seed_service.py`) | Static DB Seed | Exchanges (12), Asset Classes (10), `bootstrap_reference` Instruments (37), Holidays (11), Macro Events (6) | Internal | **Static** | SQLite `meridian.db` |
