# AI Analysis Data Validation Audit

## Verification
- **Data Inputs:** `ai_service.py` and `asset_intelligence.py` pull live/cached OHLCV candles from `market_data_router.get_candles` and compute all indicators (`RSI`, `MACD`, `ADX`, `ATR`, `Bollinger`, `Ichimoku`, `OBV`, `BOS/CHoCH`, `FVG/OB/Liquidity`, `VaR/Sortino/Sharpe`) deterministically in Python.
- **Timestamp & Source Attribution:** Every 19-section report and Universal Asset Intelligence response includes `analysis_timestamp`, `fetched_at`, `data_source`, `is_delayed`, and `freshness_status`.
- **Stale / Missing Data Handling:**
  - If `candle_count < 20`, `overall_bias` is strictly `"Insufficient data"` and Decision Intelligence returns `"AVOID / INSUFFICIENT DATA"` — never fabricated Buy/Hold/Sell calls.
  - Added explicit `freshness_warnings` in `asset_intelligence.py` when `freshness_status` is `STALE` or `UNAVAILABLE`.
