# AI Data Validation Report

## Audit Findings
1. **Underlying Inputs:** `ai_service.py` and `asset_adapters.py` pass real OHLCV candles from `market_data_router.get_candles` into deterministic Python engines (`indicators.py`, `structure.py`, `smart_money.py`, `risk.py`).
2. **Traceability & Timestamps:** Every 19-section report and Asset Intelligence response includes `analysis_timestamp`, `data_source`, `fetched_at`, `is_delayed`, and `freshness_status`.
3. **Insufficient / Stale Data Protection:**
   - When `candle_count < 20`, `overall_bias` is `"Insufficient data"` and Decision Intelligence returns `"AVOID / INSUFFICIENT DATA"`.
   - `freshness_warnings` triggers when `freshness_status` is `STALE` or `UNAVAILABLE`.
4. **Remaining Risk:** On `bootstrap_reference` equity rows (`NVDA`, `AAPL`, `RELIANCE.NS`), `EquityAdapter` displays static `pe_ratio` and `market_cap_bn` from `seed_service.py` without labeling them as static bootstrap metadata.
