from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.core.database import get_db
from app.engines.data_quality import validate_candles_quality
from app.engines.decision_engine import evaluate_structured_decision
from app.engines.indicators import compute_all_indicators, compute_risk_metrics
from app.engines.structure import analyze_market_structure
from app.models import DecisionAssessment, Instrument, User
from app.providers.market_data import market_data_router

router = APIRouter(prefix="/decisions", tags=["Decision Intelligence"])


@router.post("/{symbol}/analyze")
async def analyze_decision(
    symbol: str,
    mode: str = Query(default="investment", pattern="^(investment|trading)$"),
    timeframe: str = Query(default="1d"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    inst = db.query(Instrument).filter(Instrument.symbol == symbol).first()
    if not inst:
        raise HTTPException(status_code=404, detail="Instrument not found")

    quote = await market_data_router.get_quote(db, inst)
    candles_res = await market_data_router.get_candles(db, inst, timeframe=timeframe, limit=250)
    candles = candles_res.get("candles", [])

    dq = validate_candles_quality(candles)
    ind = compute_all_indicators(candles)
    struct = analyze_market_structure(candles)
    rm = compute_risk_metrics(candles)
    cur_price = quote.price if quote.available else (ind.get("last_close") if ind.get("sufficient") else None)

    assessment = evaluate_structured_decision(
        symbol=inst.symbol,
        asset_class=inst.asset_class.code if inst.asset_class else "equities",
        mode=mode,
        price=cur_price,
        indicators=ind,
        structure=struct,
        risk_metrics=rm,
        data_quality=dq,
        data_source=candles_res.get("data_source", quote.data_source),
    )

    rec = DecisionAssessment(
        user_id=user.id,
        instrument_id=inst.id,
        symbol=inst.symbol,
        mode=mode,
        classification=assessment["classification"],
        model_version=assessment["model_version"],
        data_quality_status=dq["quality_status"],
        confidence_status=assessment["confidence_status"],
        assessment_json=assessment,
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return {"id": rec.id, **assessment}


@router.get("/{symbol}/history")
def get_decision_history(symbol: str, db: Session = Depends(get_db)):
    rows = (
        db.query(DecisionAssessment)
        .filter(DecisionAssessment.symbol == symbol)
        .order_by(DecisionAssessment.created_at.desc())
        .limit(25)
        .all()
    )
    return [
        {
            "id": r.id,
            "symbol": r.symbol,
            "mode": r.mode,
            "classification": r.classification,
            "model_version": r.model_version,
            "data_quality_status": r.data_quality_status,
            "confidence_status": r.confidence_status,
            "created_at": r.created_at.isoformat(),
            "assessment": r.assessment_json,
        }
        for r in rows
    ]
