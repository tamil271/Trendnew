from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.database import get_db
from app.engines.risk import calculate_position_size
from app.models import AIAnalysis, Instrument, User
from app.providers.market_data import market_data_router
from app.services.ai_service import build_19_section_report, persist_analysis, save_chart_upload

router = APIRouter(prefix="/analysis", tags=["AI Market Intelligence"])

ALLOWED_IMAGE_TYPES = {"image/png", "image/jpeg", "image/webp"}


class RunAnalysisRequest(BaseModel):
    symbol: str
    timeframe: str = "1d"
    depth: str = "standard"
    candles_override: list[dict] | None = None


class PositionSizeRequest(BaseModel):
    account_size: float
    risk_pct: float
    entry_price: float
    stop_price: float


@router.post("/run")
async def run_analysis(payload: RunAnalysisRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    inst = db.query(Instrument).filter(Instrument.symbol == payload.symbol).first()
    if not inst:
        raise HTTPException(status_code=404, detail="Instrument not found")

    if payload.candles_override:
        candles = payload.candles_override
        data_source = "User-Provided OHLCV"
        is_delayed = False
        fetched_at = None
    else:
        candle_res = await market_data_router.get_candles(db, inst, timeframe=payload.timeframe, limit=150)
        candles = candle_res.get("candles", [])
        data_source = candle_res.get("data_source", "unconfigured")
        is_delayed = candle_res.get("is_delayed", True)
        fetched_at = candle_res.get("fetched_at")

    inst_info = {
        "symbol": inst.symbol,
        "name": inst.name,
        "exchange": inst.exchange.code if inst.exchange else "N/A",
        "asset_class": inst.asset_class.code if inst.asset_class else "N/A",
    }
    bias, report_dict, evidences = build_19_section_report(
        instrument_info=inst_info,
        timeframe=payload.timeframe,
        candles=candles,
        data_source=data_source,
        is_delayed=is_delayed,
        fetched_at=fetched_at,
    )
    rec = persist_analysis(
        db=db,
        user_id=user.id,
        instrument=inst,
        uploaded_file=None,
        symbol_label=inst.symbol,
        timeframe=payload.timeframe,
        depth=payload.depth,
        overall_bias=bias,
        data_source=data_source,
        report_dict=report_dict,
        evidences=evidences,
    )
    return {
        "id": rec.id,
        "overall_bias": rec.overall_bias,
        "created_at": rec.created_at.isoformat(),
        "report": report_dict,
        "evidences": evidences,
    }


@router.post("/upload-chart")
async def upload_chart_analysis(
    file: UploadFile = File(...),
    symbol: str = Form(default=""),
    timeframe: str = Form(default="1h"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    if file.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(status_code=400, detail="Only PNG, JPEG, or WEBP chart images are supported.")
    content = await file.read()
    if len(content) > settings.MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="Uploaded file exceeds 5 MB limit.")

    uploaded = save_chart_upload(db, user.id, file.filename or "chart.png", file.content_type, content)
    inst = db.query(Instrument).filter(Instrument.symbol == symbol).first() if symbol else None
    candles = []
    data_source = "Chart Screenshot Upload"
    fetched_at = None
    if inst:
        candle_res = await market_data_router.get_candles(db, inst, timeframe=timeframe, limit=150)
        candles = candle_res.get("candles", [])
        if candles:
            data_source = f"Chart Upload + {candle_res.get('data_source')}"
            fetched_at = candle_res.get("fetched_at")

    note = f"Chart screenshot '{uploaded.filename}' ({uploaded.size_bytes} bytes, SHA-256 {uploaded.sha256[:12]}) attached for review."
    if not settings.OPENAI_API_KEY and not settings.GEMINI_API_KEY:
        note += " Vision LLM key not configured; quantitative metrics reflect available OHLCV data."

    inst_info = {
        "symbol": inst.symbol if inst else (symbol or "CHART_IMAGE"),
        "name": inst.name if inst else "Uploaded Chart Screenshot",
        "exchange": inst.exchange.code if inst and inst.exchange else "N/A",
        "asset_class": inst.asset_class.code if inst and inst.asset_class else "N/A",
    }
    bias, report_dict, evidences = build_19_section_report(
        instrument_info=inst_info,
        timeframe=timeframe,
        candles=candles,
        data_source=data_source,
        is_delayed=True,
        fetched_at=fetched_at,
        chart_upload_note=note,
    )
    rec = persist_analysis(
        db=db,
        user_id=user.id,
        instrument=inst,
        uploaded_file=uploaded,
        symbol_label=inst_info["symbol"],
        timeframe=timeframe,
        depth="chart_upload",
        overall_bias=bias,
        data_source=data_source,
        report_dict=report_dict,
        evidences=evidences,
    )
    return {
        "id": rec.id,
        "uploaded_file_id": uploaded.id,
        "overall_bias": rec.overall_bias,
        "report": report_dict,
        "evidences": evidences,
    }


@router.get("/history")
def analysis_history(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(AIAnalysis).filter(AIAnalysis.user_id == user.id).order_by(AIAnalysis.created_at.desc()).limit(50).all()
    return [
        {
            "id": r.id,
            "symbol": r.symbol_label,
            "timeframe": r.timeframe,
            "depth": r.analysis_depth,
            "overall_bias": r.overall_bias,
            "data_source": r.data_source,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@router.get("/{analysis_id}")
def get_analysis_detail(analysis_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rec = db.query(AIAnalysis).filter(AIAnalysis.id == analysis_id, AIAnalysis.user_id == user.id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Analysis not found")
    return {
        "id": rec.id,
        "symbol": rec.symbol_label,
        "timeframe": rec.timeframe,
        "overall_bias": rec.overall_bias,
        "data_source": rec.data_source,
        "created_at": rec.created_at.isoformat(),
        "report": rec.report.report_json if rec.report else {},
        "evidences": [
            {"category": e.category, "label": e.label, "summary": e.summary, "metrics": e.metrics_json}
            for e in rec.evidences
        ],
    }


@router.post("/position-size")
def position_size_calculator(payload: PositionSizeRequest):
    return calculate_position_size(payload.account_size, payload.risk_pct, payload.entry_price, payload.stop_price)
