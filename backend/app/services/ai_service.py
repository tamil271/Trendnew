from datetime import datetime, timezone
import hashlib
import os
from typing import Any
from sqlalchemy.orm import Session
from app.core.config import get_settings
from app.engines.indicators import compute_all_indicators
from app.engines.risk import evaluate_risk_intelligence
from app.engines.smart_money import analyze_smart_money
from app.engines.structure import analyze_market_structure
from app.models import AIAnalysis, AnalysisEvidence, AnalysisReport, Instrument, UploadedFile


ALLOWED_LABELS = {"Bullish", "Bearish", "Neutral", "Mixed", "Insufficient data"}


def _derive_momentum_label(ind: dict) -> tuple[str, str]:
    if not ind.get("sufficient"):
        return "Insufficient data", "Not enough historical bars to compute momentum indicators."
    rsi = ind.get("rsi_14")
    macd = ind.get("macd")
    macd_sig = ind.get("macd_signal")
    ema20 = ind.get("ema_20")
    ema50 = ind.get("ema_50")
    close = ind["last_close"]

    bull_pts = 0
    bear_pts = 0
    reasons = []

    if rsi is not None:
        if rsi > 55:
            bull_pts += 1
            reasons.append(f"RSI(14) at {rsi:.1f} (>55)")
        elif rsi < 45:
            bear_pts += 1
            reasons.append(f"RSI(14) at {rsi:.1f} (<45)")
        else:
            reasons.append(f"RSI(14) neutral at {rsi:.1f}")

    if macd is not None and macd_sig is not None:
        if macd > macd_sig:
            bull_pts += 1
            reasons.append(f"MACD ({macd:.3f}) above signal ({macd_sig:.3f})")
        else:
            bear_pts += 1
            reasons.append(f"MACD ({macd:.3f}) below signal ({macd_sig:.3f})")

    if ema20 is not None and ema50 is not None:
        if close > ema20 > ema50:
            bull_pts += 1
            reasons.append(f"Price ({close:.2f}) > EMA20 ({ema20:.2f}) > EMA50 ({ema50:.2f})")
        elif close < ema20 < ema50:
            bear_pts += 1
            reasons.append(f"Price ({close:.2f}) < EMA20 ({ema20:.2f}) < EMA50 ({ema50:.2f})")

    if bull_pts >= 2 and bear_pts == 0:
        label = "Bullish"
    elif bear_pts >= 2 and bull_pts == 0:
        label = "Bearish"
    elif bull_pts > 0 and bear_pts > 0:
        label = "Mixed"
    else:
        label = "Neutral"
    return label, "; ".join(reasons)


def build_19_section_report(
    instrument_info: dict[str, Any],
    timeframe: str,
    candles: list[dict],
    data_source: str,
    is_delayed: bool,
    fetched_at: str | None,
    chart_upload_note: str | None = None,
) -> tuple[str, dict[str, Any], list[dict[str, Any]]]:
    now_iso = datetime.now(timezone.utc).isoformat()
    indicators = compute_all_indicators(candles)
    structure = analyze_market_structure(candles)
    smc = analyze_smart_money(candles)
    risk = evaluate_risk_intelligence(indicators, structure)
    mom_label, mom_summary = _derive_momentum_label(indicators)

    struct_label = structure.get("trend", "Insufficient data")
    if struct_label not in ALLOWED_LABELS:
        struct_label = "Neutral"

    if not indicators.get("sufficient"):
        overall_bias = "Insufficient data"
    elif struct_label == mom_label and struct_label in ("Bullish", "Bearish"):
        overall_bias = struct_label
    elif struct_label in ("Bullish", "Bearish") and mom_label in ("Bullish", "Bearish") and struct_label != mom_label:
        overall_bias = "Mixed"
    elif struct_label in ("Bullish", "Bearish"):
        overall_bias = struct_label
    else:
        overall_bias = mom_label if mom_label in ALLOWED_LABELS else "Neutral"

    supports = structure.get("support_levels") or []
    resistances = structure.get("resistance_levels") or []
    dealing = smc.get("dealing_range") or {}

    bullish_trigger = resistances[-1] if resistances else (indicators.get("last_close") if indicators.get("sufficient") else None)
    bearish_trigger = supports[0] if supports else (indicators.get("last_close") if indicators.get("sufficient") else None)

    report = {
        "1_instrument_information": {
            "symbol": instrument_info.get("symbol", "UPLOADED_CHART"),
            "name": instrument_info.get("name", "Uploaded Chart Image"),
            "last_price": indicators.get("last_close"),
        },
        "2_exchange_and_asset_class": {
            "exchange": instrument_info.get("exchange", "N/A"),
            "asset_class": instrument_info.get("asset_class", "N/A"),
        },
        "3_analysis_timestamp": now_iso,
        "4_data_source_and_freshness": {
            "data_source": data_source,
            "is_delayed": is_delayed,
            "fetched_at": fetched_at or now_iso,
            "candle_count": len(candles),
        },
        "5_selected_timeframe": timeframe,
        "6_market_structure": {
            "label": struct_label,
            "sequence": structure.get("structure_sequence", []),
            "events": structure.get("events", []),
            "candlestick_patterns": structure.get("patterns", []),
        },
        "7_trend_direction": {
            "label": overall_bias,
            "ema_alignment": {
                "ema_20": indicators.get("ema_20"),
                "ema_50": indicators.get("ema_50"),
                "ema_200": indicators.get("ema_200"),
            },
        },
        "8_momentum": {
            "label": mom_label,
            "summary": mom_summary,
            "rsi_14": indicators.get("rsi_14"),
            "macd": indicators.get("macd"),
            "macd_signal": indicators.get("macd_signal"),
            "stoch_k": indicators.get("stoch_k"),
            "adx_14": indicators.get("adx_14"),
            "cci_20": indicators.get("cci_20"),
            "roc_12": indicators.get("roc_12"),
        },
        "9_volatility": {
            "regime": indicators.get("volatility_regime", "Insufficient data"),
            "atr_14": indicators.get("atr_14"),
            "bb_upper": indicators.get("bb_upper"),
            "bb_middle": indicators.get("bb_middle"),
            "bb_lower": indicators.get("bb_lower"),
            "bb_width_pct": indicators.get("bb_width_pct"),
            "hist_volatility_pct": indicators.get("hist_volatility_pct"),
        },
        "10_liquidity": {
            "liquidity_pools": smc.get("liquidity_pools", []),
            "liquidity_sweeps": smc.get("liquidity_sweeps", []),
            "dealing_range": dealing,
        },
        "11_support_and_resistance": {
            "support_levels": supports,
            "resistance_levels": resistances,
        },
        "12_smart_money_observations": {
            "fair_value_gaps": smc.get("fair_value_gaps", []),
            "order_blocks": smc.get("order_blocks", []),
            "zone": dealing.get("zone", "Unknown"),
        },
        "13_technical_indicator_results": indicators,
        "14_bullish_scenario": (
            f"Sustained acceptance above resistance {bullish_trigger} with RSI > 50 and bullish BOS continuation."
            if bullish_trigger is not None
            else "Insufficient OHLCV data to define a quantitative bullish scenario."
        ),
        "15_bearish_scenario": (
            f"Breakdown below support {bearish_trigger} with bearish CHoCH/BOS and expanding ATR."
            if bearish_trigger is not None
            else "Insufficient OHLCV data to define a quantitative bearish scenario."
        ),
        "16_neutral_scenario": (
            f"Range-bound rotation between {bearish_trigger} and {bullish_trigger} while ADX remains subdued."
            if bullish_trigger is not None and bearish_trigger is not None
            else "Awaiting sufficient market candles or chart context."
        ),
        "17_risk_factors": risk.get("warnings", []),
        "18_invalidating_conditions": {
            "bullish_invalidation": risk.get("bullish_invalidation"),
            "bearish_invalidation": risk.get("bearish_invalidation"),
            "no_trade_warning": risk.get("no_trade_warning"),
            "late_entry_warning": risk.get("late_entry_warning"),
        },
        "19_overall_analytical_summary": (
            f"Analytical Bias: {overall_bias}. Structure is {struct_label}; Momentum is {mom_label}. "
            + (f"{chart_upload_note} " if chart_upload_note else "")
            + "Educational and informational review only — not investment advice."
        ),
    }

    evidences = [
        {
            "category": "Market Structure",
            "label": struct_label,
            "summary": f"Sequence: {structure.get('structure_sequence', [])}; Events: {structure.get('events', [])}",
            "metrics_json": {"supports": supports, "resistances": resistances},
        },
        {
            "category": "Momentum",
            "label": mom_label,
            "summary": mom_summary,
            "metrics_json": {"rsi_14": indicators.get("rsi_14"), "adx_14": indicators.get("adx_14")},
        },
        {
            "category": "Smart Money",
            "label": "Neutral" if not smc.get("liquidity_sweeps") else "Mixed",
            "summary": f"FVGs: {len(smc.get('fair_value_gaps', []))}, OBs: {len(smc.get('order_blocks', []))}, Zone: {dealing.get('zone', 'N/A')}",
            "metrics_json": dealing,
        },
        {
            "category": "Risk Intelligence",
            "label": "Mixed" if risk.get("no_trade_warning") or risk.get("late_entry_warning") else "Neutral",
            "summary": "; ".join(risk.get("warnings") or ["Risk environment within normal ATR bounds."]),
            "metrics_json": {"suggested_stop_distance": risk.get("suggested_stop_distance")},
        },
    ]
    return overall_bias, report, evidences


def persist_analysis(
    db: Session,
    user_id: int,
    instrument: Instrument | None,
    uploaded_file: UploadedFile | None,
    symbol_label: str,
    timeframe: str,
    depth: str,
    overall_bias: str,
    data_source: str,
    report_dict: dict,
    evidences: list[dict],
) -> AIAnalysis:
    analysis = AIAnalysis(
        user_id=user_id,
        instrument_id=instrument.id if instrument else None,
        uploaded_file_id=uploaded_file.id if uploaded_file else None,
        symbol_label=symbol_label,
        timeframe=timeframe,
        analysis_depth=depth,
        status="completed",
        overall_bias=overall_bias,
        data_source=data_source,
    )
    db.add(analysis)
    db.flush()

    for ev in evidences:
        db.add(AnalysisEvidence(analysis_id=analysis.id, **ev))
    db.add(AnalysisReport(analysis_id=analysis.id, report_json=report_dict))
    db.commit()
    db.refresh(analysis)
    return analysis


def save_chart_upload(db: Session, user_id: int, filename: str, content_type: str, content: bytes) -> UploadedFile:
    settings = get_settings()
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    digest = hashlib.sha256(content).hexdigest()
    safe_name = f"{user_id}_{digest[:16]}_{os.path.basename(filename)}"
    path = os.path.join(settings.UPLOAD_DIR, safe_name)
    with open(path, "wb") as f:
        f.write(content)
    rec = UploadedFile(
        user_id=user_id,
        filename=os.path.basename(filename),
        content_type=content_type,
        size_bytes=len(content),
        storage_path=path,
        sha256=digest,
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec
