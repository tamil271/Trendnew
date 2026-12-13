# Hardcoded Data Report

**Audit Timestamp (UTC):** `2026-12-01T19:50:35Z`  
**Total Hardcoded Findings:** **9** (0 fake live prices; 0 mock API responses in production)

| # | File & Line | Data Field | Category | Classification | Impact |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `backend/app/services/seed_service.py:36-46` | `pe_ratio`, `market_cap_bn` in `INSTRUMENTS` | Equities | **Static / Hardcoded** | **CRITICAL** — Static valuation ratios (`NVDA` P/E `52.0`, `AAPL` P/E `33.2`) served by `EquityAdapter` as if current. |
| 2 | `backend/app/services/seed_service.py:48-52` | `expense_ratio`, `aum_bn` in `INSTRUMENTS` | ETFs | **Static / Hardcoded** | **MEDIUM** — Static fund AUM/expense ratios never refreshed from an ETF API. |
| 3 | `backend/app/services/seed_service.py:80-82` | `coupon_rate_pct`, `years_to_maturity` on `US10Y`, `US02Y`, `IN10Y` | Bonds | **Static / Hardcoded** | **MEDIUM** — Static benchmark bond terms (unlike `UST-*` rows synced dynamically from US Treasury). |
| 4 | `backend/app/services/seed_service.py:134-144` | 6 `EconomicEvent` rows (`source="Reference Macro Schedule"`) | Economic Calendar | **Static / Hardcoded** | **HIGH** — Macro calendar is static seed data; no live calendar API connected. |
| 5 | `backend/app/services/seed_service.py:118-130` | 11 `MarketHoliday` rows (2026) | Exchange Calendar | **Static Reference** | **LOW** — Annual exchange holiday table; requires yearly update or calendar API. |
| 6 | `backend/app/api/monitoring.py:11-22` | `PROBE_SYMBOLS` (10 symbols) | Monitoring | **Static Config** | **LOW** — Health check probe targets. |
| 7 | `frontend/src/views/AssetIntelligenceView.tsx:26` | `etfPeers = "SPY,QQQ,NIFTYBEES.NS"` | ETFs UI | **Static Input Default** | **LOW** — Default text in ETF comparison input box. |
| 8 | `frontend/src/store/useAppStore.ts:59` | `selectedSymbol: "BTC-USD"` | UI State | **Static UI Default** | **LOW** — Initial symbol before user selection. |
| 9 | `frontend/src/views/WorkspaceViews.tsx:101,171` | `"BTC-USD"` / `"AAPL"` input defaults | Watchlist / Portfolio UI | **Static Input Default** | **LOW** — Form input initial values only. |
