from datetime import datetime, timezone
from typing import Any


MODEL_VERSION = "v2.0-deterministic"


def evaluate_structured_decision(
    symbol: str,
    asset_class: str,
    mode: str,
    price: float | None,
    indicators: dict[str, Any],
    structure: dict[str, Any],
    risk_metrics: dict[str, Any],
    data_quality: dict[str, Any],
    data_source: str,
) -> dict[str, Any]:
    """Transparent, deterministic Decision Intelligence engine with conflict detection."""
    now_iso = datetime.now(timezone.utc).isoformat()
    supporting: list[str] = []
    contradicting: list[str] = []
    missing: list[str] = []

    if asset_class == "equities":
        missing.append("Audited quarterly financial statements & analyst consensus (requires licensed fundamental feed).")

    if not indicators.get("sufficient") or price is None or data_quality.get("quality_status") == "INVALID":
        missing.append("Sufficient valid OHLCV historical bars.")
        return {
            "symbol": symbol,
            "mode": mode,
            "classification": "INSUFFICIENT EVIDENCE",
            "model_version": MODEL_VERSION,
            "confidence_status": "Confidence not yet calibrated",
            "data_quality": data_quality,
            "data_freshness": data_source,
            "analysis_timestamp": now_iso,
            "scores": {"trend": None, "momentum": None, "risk": None, "data_quality": 0},
            "supporting_evidence": supporting,
            "contradicting_evidence": contradicting,
            "missing_data": missing,
            "conflict_detected": False,
            "assumptions": ["No calibrated out-of-sample probability model is active."],
            "invalidation_conditions": ["Await valid provider OHLCV feed."],
        }

    sma200 = indicators.get("sma_200") or indicators.get("ema_50")
    rsi = indicators.get("rsi_14")
    macd = indicators.get("macd")
    macd_sig = indicators.get("macd_signal")
    adx = indicators.get("adx_14")
    atr = indicators.get("atr_14") or 0.0
    max_dd = risk_metrics.get("max_drawdown_pct", 0.0)
    sharpe = risk_metrics.get("sharpe_ratio", 0.0)
    struct_trend = structure.get("trend", "Neutral")

    # Dimension scores (-2 to +2)
    trend_score = 0
    if sma200 is not None:
        if price > sma200:
            trend_score += 1
            supporting.append(f"Price ({price:.2f}) trades above long-term average ({sma200:.2f}).")
        else:
            trend_score -= 1
            contradicting.append(f"Price ({price:.2f}) trades below long-term average ({sma200:.2f}).")
    if struct_trend == "Bullish":
        trend_score += 1
        supporting.append("Market structure shows Higher Highs & Higher Lows.")
    elif struct_trend == "Bearish":
        trend_score -= 1
        contradicting.append("Market structure shows Lower Highs & Lower Lows.")

    mom_score = 0
    if rsi is not None:
        if 50 < rsi < 70:
            mom_score += 1
            supporting.append(f"RSI(14) at {rsi:.1f} reflects constructive bullish momentum.")
        elif rsi >= 70:
            contradicting.append(f"RSI(14) at {rsi:.1f} is overbought (>=70), raising pullback risk.")
        elif rsi <= 30:
            supporting.append(f"RSI(14) at {rsi:.1f} is oversold (<=30); mean-reversion bounce possible.")
        else:
            mom_score -= 1
            contradicting.append(f"RSI(14) at {rsi:.1f} (<50) reflects weak momentum.")
    if macd is not None and macd_sig is not None:
        if macd > macd_sig:
            mom_score += 1
            supporting.append("MACD line is above its signal line.")
        else:
            mom_score -= 1
            contradicting.append("MACD line is below its signal line.")

    risk_score = 1 if (max_dd < 20.0 and sharpe >= 0.5) else (-1 if max_dd > 35.0 or sharpe < 0 else 0)
    if max_dd > 25.0:
        contradicting.append(f"Elevated lookback max drawdown ({max_dd:.1f}%).")
    if adx is not None and adx < 18.0:
        contradicting.append(f"Subdued trend strength (ADX={adx:.1f} < 18): choppy/ranging regime.")

    conflict_detected = (trend_score > 0 and mom_score < 0) or (trend_score < 0 and mom_score > 0)

    if mode == "investment":
        composite = trend_score + risk_score
        if composite >= 2 and not conflict_detected:
            classification = "BUY / ACCUMULATE"
        elif composite <= -2:
            classification = "SELL / REDUCE"
        elif conflict_detected:
            classification = "WAIT"
        elif risk_score < 0 and trend_score <= 0:
            classification = "AVOID"
        else:
            classification = "HOLD"
    else:
        composite = mom_score + (1 if struct_trend == "Bullish" else (-1 if struct_trend == "Bearish" else 0))
        if adx is not None and adx < 18.0:
            classification = "WAIT"
        elif composite >= 2 and not conflict_detected:
            classification = "BUY / ACCUMULATE"
        elif composite <= -2:
            classification = "SELL / REDUCE"
        elif conflict_detected:
            classification = "WAIT"
        else:
            classification = "HOLD"

    dq_score = 100 if data_quality.get("quality_status") == "VALID" else 70

    return {
        "symbol": symbol,
        "mode": mode,
        "classification": classification,
        "model_version": MODEL_VERSION,
        "confidence_status": "Confidence not yet calibrated",
        "data_quality": data_quality,
        "data_freshness": data_source,
        "analysis_timestamp": now_iso,
        "scores": {
            "trend": trend_score,
            "momentum": mom_score,
            "risk": risk_score,
            "data_quality": dq_score,
        },
        "supporting_evidence": supporting,
        "contradicting_evidence": contradicting,
        "missing_data": missing,
        "conflict_detected": conflict_detected,
        "assumptions": [
            "Deterministic technical & statistical evaluation on available OHLCV history.",
            "Analytical classification only; not personalized investment advice.",
        ],
        "invalidation_conditions": [
            f"Close below {round(price - 1.5 * atr, 4)} invalidates short-term bullish structure." if atr > 0 else "Structure break invalidates current bias.",
        ],
    }
