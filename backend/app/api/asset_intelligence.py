from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.engines.asset_adapters import (
    BEGINNER_GLOSSARY,
    build_adapter_section,
    compute_bond_analytics,
    evaluate_decision_intelligence,
)
from app.engines.data_quality import validate_candles_quality
from app.engines.decision_engine import evaluate_structured_decision
from app.engines.indicators import compute_all_indicators, compute_risk_metrics
from app.engines.smart_money import analyze_smart_money
from app.engines.structure import analyze_market_structure
from app.models import Instrument, MarketHoliday
from app.providers.market_data import market_data_router
from app.services.calendar_service import compute_exchange_status

router = APIRouter(prefix="/assets", tags=["Universal Asset Intelligence"])


class BondSimulateRequest(BaseModel):
    face_value: float = Field(default=1000.0, gt=0)
    coupon_rate_pct: float = Field(default=4.25, ge=0)
    years_to_maturity: float = Field(default=10.0, gt=0)
    market_price: float = Field(default=980.0, gt=0)
    coupon_frequency: int = Field(default=2, ge=1, le=12)


@router.get("/{symbol}/intelligence")
async def get_universal_asset_intelligence(
    symbol: str,
    timeframe: str = Query(default="1d"),
    timezone: str = Query(default="UTC"),
    db: Session = Depends(get_db),
):
    inst = db.query(Instrument).filter(Instrument.symbol == symbol).first()
    if not inst:
        raise HTTPException(status_code=404, detail="Instrument not found")

    quote = await market_data_router.get_quote(db, inst)
    candles_res = await market_data_router.get_candles(db, inst, timeframe=timeframe, limit=250)
    candles = candles_res.get("candles", [])

    # Exchange session status
    holidays = db.query(MarketHoliday).filter(MarketHoliday.exchange_id == inst.exchange_id).all()
    ex_status = compute_exchange_status(inst.exchange, holidays, user_tz_name=timezone)

    # Deterministic technicals, structure, smart money & risk
    data_quality = validate_candles_quality(candles)
    indicators = compute_all_indicators(candles)
    structure = analyze_market_structure(candles)
    smc = analyze_smart_money(candles)
    risk_metrics = compute_risk_metrics(candles)

    cur_price = quote.price if quote.available else (indicators.get("last_close") if indicators.get("sufficient") else None)
    hi_52 = quote.fifty_two_week_high or risk_metrics.get("period_high")
    lo_52 = quote.fifty_two_week_low or risk_metrics.get("period_low")
    dist_hi = round(((cur_price - hi_52) / hi_52) * 100.0, 2) if (cur_price and hi_52) else None
    dist_lo = round(((cur_price - lo_52) / lo_52) * 100.0, 2) if (cur_price and lo_52) else None

    asset_class_code = inst.asset_class.code if inst.asset_class else "equities"
    decision = evaluate_decision_intelligence(
        symbol=inst.symbol,
        asset_class=asset_class_code,
        price=cur_price,
        indicators=indicators,
        structure=structure,
        smc=smc,
        risk_metrics=risk_metrics,
        data_source=candles_res.get("data_source", quote.data_source),
    )

    adapter_section = build_adapter_section(
        asset_class=asset_class_code,
        symbol=inst.symbol,
        name=inst.name,
        metadata=inst.metadata_json or {},
        price=cur_price,
        risk_metrics=risk_metrics,
    )

    news = await market_data_router.fetch_asset_news(inst.symbol, inst.name)

    # Similar peer instruments in the same asset class
    peers = (
        db.query(Instrument)
        .filter(Instrument.asset_class_id == inst.asset_class_id, Instrument.symbol != inst.symbol, Instrument.is_active.is_(True))
        .limit(5)
        .all()
    )

    return {
        "header": {
            "symbol": inst.symbol,
            "name": inst.name,
            "exchange": inst.exchange.code if inst.exchange else "N/A",
            "exchange_name": inst.exchange.name if inst.exchange else "N/A",
            "asset_class": asset_class_code,
            "asset_class_name": inst.asset_class.name if inst.asset_class else asset_class_code,
            "country": inst.country,
            "currency": inst.quote_currency,
            "sector": inst.sector,
            "trading_status": ex_status["status"],
            "is_market_open": ex_status["is_open"],
            "session_label": ex_status["session_label"],
            "exchange_local_time": ex_status["exchange_local_time"],
            "user_local_time": ex_status["user_local_time"],
            "quote": quote.__dict__,
            "fifty_two_week_high": hi_52,
            "fifty_two_week_low": lo_52,
            "pct_from_52w_high": dist_hi,
            "pct_from_52w_low": dist_lo,
        },
        "chart": {
            "timeframe": timeframe,
            "data_source": candles_res.get("data_source"),
            "is_delayed": candles_res.get("is_delayed"),
            "fetched_at": candles_res.get("fetched_at"),
            "candles": candles,
        },
        "decision_intelligence": decision,
        "data_quality": data_quality,
        "freshness_warnings": (
            [f"Data for {inst.symbol} is marked {quote.freshness_status} (age: {quote.data_age_seconds}s). Verify market hours before acting."]
            if quote.freshness_status in ("STALE", "UNAVAILABLE")
            else []
        ),
        "adapter_section": adapter_section,
        "technical_analysis": {
            "indicators": indicators,
            "structure": structure,
            "smart_money": smc,
        },
        "risk_analysis": risk_metrics,
        "institutional_data": {
            "note": "Public ownership, Level-2 order book depth, and options Greeks require licensed institutional feeds.",
            "available_fields": {
                "Market Cap": quote.market_cap or (inst.metadata_json or {}).get("market_cap_bn"),
                "Volume": quote.volume,
                "OBV Trend": indicators.get("obv_trend"),
            },
            "unavailable_fields": [
                "Institutional Ownership % (requires SEC 13F feed)",
                "Short Interest / Short Float (requires FINRA feed)",
                "Options IV & Greeks Chain (requires OPRA/NSE derivatives feed)",
                "Level-2 Order Book Depth (requires direct exchange WebSocket)",
            ],
        },
        "news": news,
        "peers": [{"symbol": p.symbol, "name": p.name, "exchange": p.exchange.code if p.exchange else "", "sector": p.sector} for p in peers],
        "beginner_glossary": BEGINNER_GLOSSARY,
    }


@router.get("/etf/compare")
async def compare_etfs(symbols: str = Query(default="SPY,QQQ"), db: Session = Depends(get_db)):
    sym_list = [s.strip() for s in symbols.split(",") if s.strip()][:5]
    out = []
    for sym in sym_list:
        inst = db.query(Instrument).filter(Instrument.symbol == sym).first()
        if not inst:
            continue
        quote = await market_data_router.get_quote(db, inst)
        candles_res = await market_data_router.get_candles(db, inst, timeframe="1d", limit=120)
        risk = compute_risk_metrics(candles_res.get("candles", []))
        meta = inst.metadata_json or {}
        out.append({
            "symbol": inst.symbol,
            "name": inst.name,
            "issuer": meta.get("issuer", "N/A"),
            "benchmark": meta.get("benchmark", "N/A"),
            "expense_ratio_pct": meta.get("expense_ratio"),
            "aum_bn": meta.get("aum_bn"),
            "price": quote.price,
            "change_pct": quote.change_pct,
            "hist_volatility_pct": risk.get("hist_volatility_pct"),
            "max_drawdown_pct": risk.get("max_drawdown_pct"),
            "sharpe_ratio": risk.get("sharpe_ratio"),
            "return_total_pct": risk.get("return_total_pct"),
        })
    return {
        "compared": out,
    }


@router.get("/compare/universal")
async def compare_any_assets(symbols: str = Query(default="NVDA,AAPL,BTC-USD"), db: Session = Depends(get_db)):
    """Side-by-side comparison for 2-5 instruments across any supported asset classes."""
    sym_list = [s.strip() for s in symbols.split(",") if s.strip()][:5]
    rows = []
    for sym in sym_list:
        inst = db.query(Instrument).filter(Instrument.symbol == sym).first()
        if not inst:
            continue
        quote = await market_data_router.get_quote(db, inst)
        candles_res = await market_data_router.get_candles(db, inst, timeframe="1d", limit=120)
        candles = candles_res.get("candles", [])
        dq = validate_candles_quality(candles)
        ind = compute_all_indicators(candles)
        struct = analyze_market_structure(candles)
        rm = compute_risk_metrics(candles)
        ac = inst.asset_class.code if inst.asset_class else "equities"
        px = quote.price if quote.available else (ind.get("last_close") if ind.get("sufficient") else None)
        inv = evaluate_structured_decision(inst.symbol, ac, "investment", px, ind, struct, rm, dq, quote.data_source)
        trd = evaluate_structured_decision(inst.symbol, ac, "trading", px, ind, struct, rm, dq, quote.data_source)
        rows.append({
            "symbol": inst.symbol,
            "name": inst.name,
            "asset_class": ac,
            "exchange": inst.exchange.code if inst.exchange else "N/A",
            "currency": inst.quote_currency,
            "price": px,
            "change_pct": quote.change_pct,
            "freshness_status": quote.freshness_status,
            "data_source": quote.data_source,
            "rsi_14": ind.get("rsi_14"),
            "hist_volatility_pct": rm.get("hist_volatility_pct"),
            "max_drawdown_pct": rm.get("max_drawdown_pct"),
            "sharpe_ratio": rm.get("sharpe_ratio"),
            "sortino_ratio": rm.get("sortino_ratio"),
            "investment_assessment": inv["classification"],
            "trading_assessment": trd["classification"],
        })
    return {"compared": rows}


@router.post("/bond/simulate")
def simulate_bond(payload: BondSimulateRequest):
    return compute_bond_analytics(
        face_value=payload.face_value,
        coupon_rate_pct=payload.coupon_rate_pct,
        years_to_maturity=payload.years_to_maturity,
        market_price=payload.market_price,
        coupon_freq=payload.coupon_frequency,
    )
