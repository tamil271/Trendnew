from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.engines.asset_adapters import build_adapter_section
from app.engines.data_quality import validate_candles_quality
from app.engines.decision_engine import evaluate_structured_decision
from app.engines.indicators import compute_all_indicators, compute_risk_metrics
from app.engines.structure import analyze_market_structure
from app.models import Instrument
from app.providers.market_data import market_data_router

router = APIRouter(prefix="/ai", tags=["AI Market Research Assistant"])


class AIResearchRequest(BaseModel):
    symbol: str
    question: str = Field(min_length=2, max_length=500)
    mode: str = Field(default="beginner", pattern="^(beginner|pro)$")
    timeframe: str = "1d"


@router.post("/research")
async def ask_ai_research(payload: AIResearchRequest, db: Session = Depends(get_db)):
    inst = db.query(Instrument).filter(Instrument.symbol == payload.symbol).first()
    if not inst:
        raise HTTPException(status_code=404, detail="Instrument not found")

    quote = await market_data_router.get_quote(db, inst)
    candles_res = await market_data_router.get_candles(db, inst, timeframe=payload.timeframe, limit=180)
    candles = candles_res.get("candles", [])
    news = await market_data_router.fetch_asset_news(inst.symbol, inst.name)

    dq = validate_candles_quality(candles)
    ind = compute_all_indicators(candles)
    struct = analyze_market_structure(candles)
    rm = compute_risk_metrics(candles)
    cur_price = quote.price if quote.available else (ind.get("last_close") if ind.get("sufficient") else None)
    ac_code = inst.asset_class.code if inst.asset_class else "equities"

    inv_dec = evaluate_structured_decision(inst.symbol, ac_code, "investment", cur_price, ind, struct, rm, dq, candles_res.get("data_source", quote.data_source))
    trd_dec = evaluate_structured_decision(inst.symbol, ac_code, "trading", cur_price, ind, struct, rm, dq, candles_res.get("data_source", quote.data_source))
    adapter = build_adapter_section(ac_code, inst.symbol, inst.name, inst.metadata_json or {}, cur_price, rm)

    q_lower = payload.question.lower()
    sections: list[str] = []
    citations: list[str] = [
        f"Quote Source: {quote.data_source} ({quote.freshness_status}, fetched {quote.fetched_at or 'N/A'})",
        f"Candles Source: {candles_res.get('data_source')} ({len(candles)} bars, quality {dq['quality_status']})",
    ]

    if cur_price is not None:
        sections.append(f"**{inst.name} ({inst.symbol})** is currently at **{cur_price} {inst.quote_currency}** ({quote.change_pct or 0:+.2f}%).")
    else:
        sections.append(f"Live price for **{inst.symbol}** is currently **Unavailable** from configured providers.")

    if any(k in q_lower for k in ("risk", "drawdown", "var", "volat")):
        if rm.get("sufficient"):
            sections.append(
                f"Observed annualized volatility is **{rm['hist_volatility_pct']}%**, max drawdown is **{rm['max_drawdown_pct']}%**, "
                f"Sharpe is **{rm['sharpe_ratio']}**, Sortino is **{rm['sortino_ratio']}**, and 95% daily VaR is **{rm['var_95_daily_pct']}%**."
            )
        else:
            sections.append("Insufficient historical bars to compute volatility, drawdown, and VaR.")

    if any(k in q_lower for k in ("bond", "duration", "rate", "yield")) and ac_code == "bonds" and "bond_analytics" in adapter:
        ba = adapter["bond_analytics"]
        sections.append(
            f"Modeled YTM is **{ba['yield_to_maturity_pct']}%**, Modified Duration is **{ba['modified_duration_years']} yrs**, "
            f"and Convexity is **{ba['convexity']}**. A +100 bps rate rise is estimated to move the bond price by ~-{ba['modified_duration_years']:.2f}%."
        )

    if any(k in q_lower for k in ("rsi", "macd", "trend", "technical", "rising", "falling", "conflict")):
        if ind.get("sufficient"):
            sections.append(
                f"Market structure is **{struct.get('trend')}**; RSI(14) is **{ind.get('rsi_14')}**; "
                f"MACD is **{ind.get('macd')}** vs signal **{ind.get('macd_signal')}**; ADX(14) is **{ind.get('adx_14')}**."
            )
        if inv_dec["conflict_detected"] or trd_dec["conflict_detected"]:
            sections.append("Note: A signal conflict was detected between trend direction and short-term momentum.")

    if any(k in q_lower for k in ("health", "valuation", "fundamental", "expensive", "cheap")):
        sections.append(
            "Verified fundamental statements and analyst consensus targets require a licensed fundamental feed (e.g., FMP/Finnhub/SEC EDGAR) and are currently marked **Unavailable** rather than fabricated."
        )

    if news:
        sections.append(f"Latest headline: \"{news[0]['title']}\" ({news[0]['publisher']}).")
        citations.append(f"News: {news[0]['publisher']} ({news[0].get('published_at') or 'N/A'})")

    if payload.mode == "beginner":
        sections.append(adapter.get("beginner_explanation", ""))
        sections.append(f"Summary Assessment — Investment Mode: **{inv_dec['classification']}** | Trading Mode: **{trd_dec['classification']}** (educational analysis only).")
    else:
        sections.append(
            f"Investment Mode: **{inv_dec['classification']}** (Supporting: {len(inv_dec['supporting_evidence'])}, Contradicting: {len(inv_dec['contradicting_evidence'])}) | "
            f"Trading Mode: **{trd_dec['classification']}** | Model: `{inv_dec['model_version']}` ({inv_dec['confidence_status']})."
        )

    return {
        "symbol": inst.symbol,
        "mode": payload.mode,
        "question": payload.question,
        "answered_at": datetime.now(timezone.utc).isoformat(),
        "answer": "\n\n".join(s for s in sections if s),
        "citations": citations,
        "missing_data": sorted(set(inv_dec["missing_data"] + trd_dec["missing_data"])),
    }
