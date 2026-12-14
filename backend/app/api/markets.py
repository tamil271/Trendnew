import asyncio
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.core.database import SessionLocal, get_db
from app.models import AssetClass, AssetSyncLog, Exchange, Instrument, MarketData
from app.providers.market_data import market_data_router
from app.services.asset_sync_service import (
    discover_and_sync_yahoo,
    sync_coingecko_assets,
    sync_frankfurter_forex,
    sync_us_treasury_bonds,
)
from app.services.calendar_service import get_global_market_overview

router = APIRouter(prefix="/markets", tags=["Global Markets"])


@router.get("/overview")
def global_market_overview(timezone: str = Query(default="UTC"), db: Session = Depends(get_db)):
    return {
        "user_timezone": timezone,
        "exchanges": get_global_market_overview(db, user_tz_name=timezone),
    }


@router.get("/pulse")
def global_market_pulse(db: Session = Depends(get_db)):
    """Deterministic Market Pulse, Breadth, Sector/Asset-Class summary, and Top Movers from stored MarketData."""
    rows = (
        db.query(Instrument, MarketData, AssetClass)
        .join(MarketData, MarketData.instrument_id == Instrument.id)
        .join(AssetClass, AssetClass.id == Instrument.asset_class_id)
        .filter(Instrument.is_active.is_(True), MarketData.price.isnot(None), MarketData.change_pct.isnot(None))
        .all()
    )

    advancing = 0
    declining = 0
    unchanged = 0
    movers: list[dict] = []
    by_asset_class: dict[str, list[float]] = {}
    by_sector: dict[str, list[float]] = {}

    for inst, md, ac in rows:
        chg = float(md.change_pct or 0.0)
        if chg > 0.05:
            advancing += 1
        elif chg < -0.05:
            declining += 1
        else:
            unchanged += 1

        by_asset_class.setdefault(ac.code, []).append(chg)
        if inst.sector:
            by_sector.setdefault(inst.sector, []).append(chg)

        movers.append({
            "symbol": inst.symbol,
            "name": inst.name,
            "asset_class": ac.code,
            "currency": inst.quote_currency,
            "price": md.price,
            "change_pct": round(chg, 2),
            "data_source": md.data_source,
            "fetched_at": md.fetched_at.isoformat() if md.fetched_at else None,
        })

    total = len(movers)
    ad_ratio = round(advancing / declining, 2) if declining > 0 else (float(advancing) if advancing > 0 else None)
    avg_chg = round(sum(m["change_pct"] for m in movers) / total, 2) if total > 0 else None
    high_vol_count = sum(1 for m in movers if abs(m["change_pct"]) >= 3.0)

    if total < 3:
        condition = "Insufficient data"
        explanation = "Fewer than 3 instruments have current market quotes in the database."
    elif high_vol_count / total >= 0.4:
        condition = "Volatile"
        explanation = f"{high_vol_count} of {total} tracked investments moved 3% or more."
    elif advancing / total >= 0.65 and (avg_chg or 0) >= 0.5:
        condition = "Strong"
        explanation = f"{advancing} of {total} tracked investments are advancing (avg {avg_chg:+.2f}%)."
    elif advancing > declining and (avg_chg or 0) > 0:
        condition = "Positive"
        explanation = f"More investments are rising ({advancing}) than falling ({declining})."
    elif declining / total >= 0.65 and (avg_chg or 0) <= -0.5:
        condition = "Weak"
        explanation = f"{declining} of {total} tracked investments are declining (avg {avg_chg:+.2f}%)."
    else:
        condition = "Mixed"
        explanation = f"Market breadth is balanced ({advancing} rising, {declining} falling, {unchanged} flat)."

    sorted_desc = sorted(movers, key=lambda x: x["change_pct"], reverse=True)
    top_gainers = [m for m in sorted_desc if m["change_pct"] > 0][:5]
    top_losers = [m for m in reversed(sorted_desc) if m["change_pct"] < 0][:5]

    return {
        "rule_version": "pulse_v1.0",
        "calculated_at": datetime.now(timezone.utc).isoformat(),
        "condition": condition,
        "explanation": explanation,
        "breadth": {
            "total_with_quotes": total,
            "advancing": advancing,
            "declining": declining,
            "unchanged": unchanged,
            "advance_decline_ratio": ad_ratio,
            "avg_change_pct": avg_chg,
        },
        "asset_class_performance": {
            k: round(sum(v) / len(v), 2) for k, v in by_asset_class.items() if v
        },
        "sector_performance": {
            k: round(sum(v) / len(v), 2) for k, v in sorted(by_sector.items(), key=lambda kv: sum(kv[1]) / len(kv[1]), reverse=True)[:8]
        },
        "top_gainers": top_gainers,
        "top_losers": top_losers,
    }


@router.get("/asset-classes")
def list_asset_classes(db: Session = Depends(get_db)):
    rows = db.query(AssetClass).order_by(AssetClass.id).all()
    return [{"code": r.code, "name": r.name, "description": r.description} for r in rows]


@router.get("/instruments")
def list_instruments(
    asset_class: str | None = Query(default=None),
    exchange: str | None = Query(default=None),
    country: str | None = Query(default=None),
    q: str | None = Query(default=None),
    status: str = Query(default="searchable"),
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    paginated: bool = Query(default=False),
    db: Session = Depends(get_db),
):
    query = db.query(Instrument).join(Exchange).join(AssetClass)
    if status == "searchable":
        query = query.filter(Instrument.is_active.is_(True), Instrument.asset_status.in_(["Active", "active", "Verified"]))
    elif status != "all":
        query = query.filter(Instrument.asset_status == status)
    if asset_class:
        query = query.filter(AssetClass.code == asset_class)
    if exchange:
        query = query.filter(Exchange.code == exchange)
    if country:
        query = query.filter(Instrument.country.ilike(f"%{country.strip()}%"))
    if q:
        like = f"%{q.strip()}%"
        query = query.filter(
            (Instrument.symbol.ilike(like))
            | (Instrument.name.ilike(like))
            | (Instrument.isin.ilike(like))
            | (Instrument.provider_id.ilike(like))
        )
    total = query.count()
    rows = query.order_by(Instrument.symbol).offset(offset).limit(limit).all()
    inst_ids = [r.id for r in rows]
    md_map = {
        m.instrument_id: m
        for m in db.query(MarketData).filter(MarketData.instrument_id.in_(inst_ids)).all()
    } if inst_ids else {}
    items = [
        {
            "id": inst.id,
            "symbol": inst.symbol,
            "name": inst.name,
            "exchange": inst.exchange.code,
            "exchange_name": inst.exchange.name,
            "asset_class": inst.asset_class.code,
            "base_currency": inst.base_currency,
            "quote_currency": inst.quote_currency,
            "sector": inst.sector,
            "industry": inst.industry,
            "country": inst.country,
            "isin": inst.isin,
            "figi": inst.figi,
            "provider_id": inst.provider_id,
            "issuer": inst.issuer,
            "bond_maturity": inst.bond_maturity,
            "coupon_rate": inst.coupon_rate,
            "asset_status": inst.asset_status,
            "data_provider": inst.data_provider,
            "last_synced_at": inst.last_synced_at.isoformat() if inst.last_synced_at else None,
            "metadata": inst.metadata_json,
            "cached_quote": (
                {
                    "price": md_map[inst.id].price,
                    "change_pct": md_map[inst.id].change_pct,
                    "data_source": md_map[inst.id].data_source,
                    "is_delayed": md_map[inst.id].is_delayed,
                    "fetched_at": md_map[inst.id].fetched_at.isoformat(),
                }
                if inst.id in md_map
                else None
            ),
        }
        for inst in rows
    ]
    if paginated:
        return {"items": items, "total": total, "limit": limit, "offset": offset}
    return items


@router.post("/assets/sync")
async def sync_assets(category: str = Query(default="all"), db: Session = Depends(get_db)):
    results = []
    if category in ("all", "crypto"):
        results.append(await sync_coingecko_assets(db, page=1, per_page=20))
    if category in ("all", "forex"):
        results.append(await sync_frankfurter_forex(db))
    if category in ("all", "bonds", "money_market"):
        results.append(await sync_us_treasury_bonds(db, page_size=12))
    if category in ("all", "equities", "etfs"):
        results.append(await discover_and_sync_yahoo(db, query="SPDR", quotes_count=8))
    return {"synced_at": datetime.now(timezone.utc).isoformat(), "results": results}


@router.get("/assets/discover")
async def discover_assets(q: str = Query(min_length=1), db: Session = Depends(get_db)):
    return await discover_and_sync_yahoo(db, query=q.strip(), quotes_count=12)


@router.get("/assets/sync-logs")
def get_sync_logs(db: Session = Depends(get_db)):
    rows = db.query(AssetSyncLog).order_by(AssetSyncLog.synced_at.desc()).limit(30).all()
    return [
        {
            "id": r.id,
            "provider": r.provider,
            "asset_class": r.asset_class,
            "status": r.status,
            "records_created": r.records_created,
            "records_updated": r.records_updated,
            "error_message": r.error_message,
            "synced_at": r.synced_at.isoformat(),
        }
        for r in rows
    ]


@router.get("/news")
async def get_global_news(category: str = Query(default="all")):
    articles = await market_data_router.fetch_global_news(category=category)
    return {
        "category": category,
        "count": len(articles),
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "articles": articles,
    }


class BatchQuotesRequest(BaseModel):
    symbols: list[str]


@router.post("/quotes/batch")
async def get_batch_quotes(payload: BatchQuotesRequest, db: Session = Depends(get_db)):
    """Fetch quotes for up to 25 visible instruments with bounded concurrency & TTL caching."""
    syms = [s.strip() for s in payload.symbols if s.strip()][:25]
    if not syms:
        return {"quotes": {}, "fetched_at": datetime.now(timezone.utc).isoformat()}
    insts = db.query(Instrument).filter(Instrument.symbol.in_(syms)).all()
    sem = asyncio.Semaphore(5)

    async def _fetch_one(inst: Instrument):
        async with sem:
            res = await market_data_router.get_quote(db, inst)
            return inst.symbol, res.__dict__

    pairs = await asyncio.gather(*[_fetch_one(i) for i in insts])
    return {
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "quotes": {sym: data for sym, data in pairs},
    }


@router.get("/instruments/{symbol}/quote")
async def get_instrument_quote(symbol: str, db: Session = Depends(get_db)):
    inst = db.query(Instrument).filter(Instrument.symbol == symbol).first()
    if not inst:
        raise HTTPException(status_code=404, detail="Instrument not found")
    res = await market_data_router.get_quote(db, inst)
    return res.__dict__


@router.get("/instruments/{symbol}/candles")
async def get_instrument_candles(
    symbol: str,
    timeframe: str = Query(default="1d"),
    limit: int = Query(default=120, ge=10, le=500),
    db: Session = Depends(get_db),
):
    inst = db.query(Instrument).filter(Instrument.symbol == symbol).first()
    if not inst:
        raise HTTPException(status_code=404, detail="Instrument not found")
    return await market_data_router.get_candles(db, inst, timeframe=timeframe, limit=limit)


@router.websocket("/ws/quotes/{symbol}")
async def ws_quote_stream(websocket: WebSocket, symbol: str):
    await websocket.accept()
    db = SessionLocal()
    try:
        inst = db.query(Instrument).filter(Instrument.symbol == symbol).first()
        if not inst:
            await websocket.send_json({"type": "error", "detail": "Instrument not found"})
            await websocket.close()
            return
        while True:
            q = await market_data_router.get_quote(db, inst)
            await websocket.send_json({
                "type": "quote",
                "heartbeat_utc": datetime.now(timezone.utc).isoformat(),
                "quote": q.__dict__,
            })
            await asyncio.sleep(15)
    except WebSocketDisconnect:
        pass
    finally:
        db.close()
