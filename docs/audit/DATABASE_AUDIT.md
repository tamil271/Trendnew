# Database Audit

- **Engine:** SQLite (`backend/meridian.db`) locally; PostgreSQL 16 via `docker-compose.yml`.
- **Existing Tables:** 31 SQLAlchemy models with foreign keys and unique constraints (`uq_candle_inst_tf_ts`, `uq_exchange_session_date`, `uq_exchange_holiday_date`, `uq_watchlist_instrument`, `uq_portfolio_instrument`).
- **Findings:**
  - `instruments` has `130` rows across CoinGecko, US Treasury, Yahoo Finance, and bootstrap reference.
  - Missing `instrument_identifiers` table for multi-provider identifier mapping.
  - Missing `decision_assessments` table for persisting Investment/Trading decision history without rewriting past assessments.
