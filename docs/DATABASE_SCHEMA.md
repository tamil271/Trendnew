# Database Schema Proposal

All 30 required entities are modeled using SQLAlchemy 2.0 ORM (`backend/app/models/`) with explicit foreign keys, composite indexes, unique constraints, and UTC timestamps. Compatible with PostgreSQL (production) and SQLite (local dev/testing).

## Entity Groups

### 1. Identity, Access & Preferences
- **`users`** (`id`, `email`, `hashed_password`, `full_name`, `role`, `is_active`, `is_verified`, `created_at`, `updated_at`)
- **`user_settings`** (`id`, `user_id` FK, `theme`, `default_timezone`, `default_currency`, `default_timeframe`, `preferences_json`)
- **`subscriptions`** (`id`, `user_id` FK, `plan_code`, `status`, `provider`, `current_period_start`, `current_period_end`)
- **`audit_logs`** (`id`, `user_id` FK nullable, `action`, `resource_type`, `resource_id`, `ip_address`, `metadata_json`, `created_at`)
- **`notifications`** (`id`, `user_id` FK, `title`, `message`, `channel`, `is_read`, `created_at`)

### 2. Global Markets & Reference Data
- **`exchanges`** (`id`, `code`, `name`, `country`, `timezone`, `currency`, `open_time`, `close_time`, `pre_market_open`, `post_market_close`)
- **`asset_classes`** (`id`, `code`, `name`, `description`)
- **`instruments`** (`id`, `symbol`, `name`, `exchange_id` FK, `asset_class_id` FK, `base_currency`, `quote_currency`, `sector`, `country`, `is_active`, `metadata_json`)
- **`market_sessions`** (`id`, `exchange_id` FK, `session_date`, `status`, `open_utc`, `close_utc`, `pre_market_utc`, `post_market_utc`)
- **`market_holidays`** (`id`, `exchange_id` FK, `holiday_date`, `name`, `is_full_day`, `early_close_time`)
- **`market_data`** (`id`, `instrument_id` FK, `price`, `change_pct`, `volume`, `market_cap`, `data_source`, `is_delayed`, `delay_minutes`, `fetched_at`)
- **`historical_candles`** (`id`, `instrument_id` FK, `timeframe`, `timestamp_utc`, `open`, `high`, `low`, `close`, `volume`, `data_source`) — indexed on `(instrument_id, timeframe, timestamp_utc)`
- **`technical_indicators`** (`id`, `instrument_id` FK, `timeframe`, `timestamp_utc`, `indicator_name`, `values_json`)

### 3. AI Market Intelligence
- **`uploaded_files`** (`id`, `user_id` FK, `filename`, `content_type`, `size_bytes`, `storage_path`, `sha256`, `created_at`)
- **`ai_analyses`** (`id`, `user_id` FK, `instrument_id` FK nullable, `uploaded_file_id` FK nullable, `timeframe`, `analysis_depth`, `status`, `overall_bias`, `data_source`, `created_at`)
- **`analysis_evidences`** (`id`, `analysis_id` FK, `category`, `label`, `summary`, `metrics_json`)
- **`analysis_reports`** (`id`, `analysis_id` FK, `report_json` — full 19-section structured report, `created_at`)

### 4. Watchlists & Portfolios
- **`watchlists`** (`id`, `user_id` FK, `name`, `description`, `created_at`)
- **`watchlist_items`** (`id`, `watchlist_id` FK, `instrument_id` FK, `asset_group`, `notes`, `created_at`)
- **`portfolios`** (`id`, `user_id` FK, `name`, `base_currency`, `benchmark_symbol`, `created_at`)
- **`portfolio_holdings`** (`id`, `portfolio_id` FK, `instrument_id` FK, `quantity`, `avg_cost`, `realized_pnl`, `updated_at`)
- **`portfolio_transactions`** (`id`, `portfolio_id` FK, `instrument_id` FK, `tx_type`, `quantity`, `price`, `fees`, `executed_at`, `notes`)

### 5. Screeners, Alerts, Backtesting, Calendar & Research
- **`screeners`** (`id`, `user_id` FK, `name`, `description`, `created_at`)
- **`screener_filters`** (`id`, `screener_id` FK, `field`, `operator`, `value_json`)
- **`alerts`** (`id`, `user_id` FK, `instrument_id` FK, `condition_type`, `threshold_json`, `channels_json`, `is_active`, `last_triggered_at`)
- **`alert_executions`** (`id`, `alert_id` FK, `triggered_at`, `observed_value`, `message`, `delivery_status`)
- **`backtests`** (`id`, `user_id` FK, `instrument_id` FK, `timeframe`, `strategy_name`, `config_json`, `metrics_json`, `equity_curve_json`, `created_at`)
- **`backtest_trades`** (`id`, `backtest_id` FK, `side`, `entry_time`, `exit_time`, `entry_price`, `exit_price`, `quantity`, `pnl`, `fees`)
- **`economic_events`** (`id`, `title`, `country`, `currency`, `impact`, `event_time_utc`, `actual`, `forecast`, `previous`, `source`)
- **`research_notes`** (`id`, `user_id` FK, `instrument_id` FK nullable, `analysis_id` FK nullable, `uploaded_file_id` FK nullable, `title`, `content_md`, `tags_json`, `updated_at`)
