def calculate_position_size(account_size: float, risk_pct: float, entry_price: float, stop_price: float) -> dict:
    risk_amount = account_size * (risk_pct / 100.0)
    stop_distance = abs(entry_price - stop_price)
    if stop_distance <= 0:
        return {"error": "Stop price must differ from entry price", "units": 0.0, "risk_amount": round(risk_amount, 2)}
    units = risk_amount / stop_distance
    position_value = units * entry_price
    return {
        "account_size": round(account_size, 2),
        "risk_pct": risk_pct,
        "risk_amount": round(risk_amount, 2),
        "stop_distance": round(stop_distance, 4),
        "units": round(units, 4),
        "position_value": round(position_value, 2),
    }


def evaluate_risk_intelligence(indicators: dict, structure: dict) -> dict:
    if not indicators.get("sufficient"):
        return {
            "risk_environment": "Elevated (Insufficient Data)",
            "warnings": ["Insufficient historical candles for reliable risk sizing."],
            "no_trade_warning": True,
            "late_entry_warning": False,
            "suggested_stop_distance": None,
            "invalidation_levels": {},
        }

    close = indicators["last_close"]
    atr = indicators["atr_14"]
    adx = indicators.get("adx_14")
    ema20 = indicators.get("ema_20")
    rsi = indicators.get("rsi_14")

    warnings = []
    no_trade = False
    late_entry = False

    if adx is not None and adx < 18.0:
        warnings.append(f"Low trend strength (ADX={adx:.1f} < 18): choppy/ranging conditions increase whipsaw risk.")
        no_trade = True

    if ema20 is not None and atr > 0:
        dist_atr = abs(close - ema20) / atr
        if dist_atr > 2.0:
            warnings.append(f"Extended price ({dist_atr:.2f}x ATR from EMA20): late-entry chasing risk.")
            late_entry = True

    if rsi is not None and (rsi >= 75.0 or rsi <= 25.0):
        warnings.append(f"Momentum extreme (RSI={rsi:.1f}): mean-reversion pullback risk.")

    stop_dist = round(1.5 * atr, 4)
    supports = structure.get("support_levels") or []
    resistances = structure.get("resistance_levels") or []

    return {
        "risk_environment": "High Risk / Chop" if no_trade else ("Extended / Caution" if late_entry else "Normal / Controlled"),
        "warnings": warnings,
        "no_trade_warning": no_trade,
        "late_entry_warning": late_entry,
        "suggested_stop_distance": stop_dist,
        "bullish_invalidation": supports[0] if supports else round(close - stop_dist, 4),
        "bearish_invalidation": resistances[-1] if resistances else round(close + stop_dist, 4),
    }
