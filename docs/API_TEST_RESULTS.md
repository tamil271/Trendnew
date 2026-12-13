# API & Freshness Test Results

**Test Run Timestamp (UTC):** `2026-12-01T19:13:13Z`  
**Command:** `cd backend; .\.venv\Scripts\python.exe -m pytest tests -v`  
**Result:** **8 passed, 0 failed in 5.20s**

## Test Cases Passed
1. `tests/test_api_freshness.py::test_compute_freshness_classifications` — Verifies `FRESH`, `DELAYED`, `STALE`, and `UNKNOWN` thresholds.
2. `tests/test_api_freshness.py::test_ttl_cache_expiration` — Verifies TTL cache expiration after 1s.
3. `tests/test_api_freshness.py::test_health_monitor_and_monitoring_endpoint` — Verifies `HealthMonitor` latency/error tracking and `GET /api/v1/monitoring/health`.
4. `tests/test_platform.py::test_health_and_markets` — Verifies `/health` and global exchange overview.
5. `tests/test_platform.py::test_exchange_calendar_timezone_and_holiday` — Verifies IANA timezone & holiday overrides.
6. `tests/test_platform.py::test_quant_engines_and_backtester` — Verifies RSI, ATR, structure, SMC, position sizing, and backtester.
7. `tests/test_platform.py::test_auth_isolation_analysis_portfolio_alerts_research` — Verifies JWT auth, user isolation, 19-section AI report, portfolio P&L, and CSV export.
8. `tests/test_platform.py::test_universal_asset_intelligence_and_bond_etf_adapters` — Verifies Bond YTM/Duration/Convexity, Risk VaR/Sortino, ETF comparison, and Universal Asset Intelligence across 8 instruments.

## Frontend Build Verification
- **Command:** `cd frontend; npm run build`
- **Result:** `tsc -b && vite build` succeeded in `3.57s` (`dist/assets/index-CCdi0dMy.js 514.23 kB`).
