# Feature Implementation Matrix

| Feature | Existing Status | Problem / Gap | Required Work | Priority |
| :--- | :--- | :--- | :--- | :--- |
| **Asset Discovery & Master** | Implemented (`instruments`, `asset_sync_logs`) | Single `provider_id` column; no multi-provider identifier mapping table | Add `instrument_identifiers` table | **HIGH** |
| **Provider Integrations** | CoinGecko, Yahoo, US Treasury, Frankfurter active; keyed providers ready | Keyed providers (`TwelveData`, `Finnhub`, `FMP`, `Polygon`) unconfigured | Preserve explicit `Disconnected` / `UNAVAILABLE` handling | **MEDIUM** |
| **Data Quality & Freshness** | Freshness envelope (`FRESH`/`DELAYED`/`CACHED`/`STALE`/`UNAVAILABLE`) implemented | No OHLCV anomaly/integrity validator (invalid OHLC, gaps, duplicates) | Build `data_quality.py` validator | **HIGH** |
| **Technical Analysis** | Deterministic RSI, MACD, ADX, ATR, BB, Ichimoku, OBV, Fib, BOS/CHoCH, FVG/OB | Complete | Preserve & test | **LOW** |
| **Decision Intelligence** | Basic Investment/Trading split in `asset_adapters.py` | No persisted `decision_assessments` history, no multi-dimension weighted scoring or conflict detector | Build `decision_engine.py` + DB history + API | **CRITICAL** |
| **AI Research Assistant** | 19-section static report & chart upload | No context-aware interactive Q&A assistant (`POST /api/v1/ai/research`) | Build grounded Q&A service, endpoint & UI | **HIGH** |
| **Portfolio & Backtesting** | Multi-portfolio P&L, allocations, look-ahead-free backtester | No portfolio stress-test endpoint/UI | Add `/portfolios/{id}/stress-test` | **MEDIUM** |
| **Learning Center** | Glossary in Asset Intelligence | No dedicated Learning Center view | Add `LearnView` | **LOW** |
