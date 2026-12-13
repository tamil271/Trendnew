from datetime import datetime, timezone
import csv
import io
from zoneinfo import ZoneInfo
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.core.database import get_db
from app.engines.backtester import run_backtest
from app.models import (
    Alert,
    AlertExecution,
    AssetClass,
    Backtest,
    BacktestTrade,
    EconomicEvent,
    Exchange,
    Instrument,
    MarketData,
    Notification,
    Portfolio,
    PortfolioHolding,
    PortfolioTransaction,
    ResearchNote,
    Screener,
    ScreenerFilter,
    User,
    Watchlist,
    WatchlistItem,
)
from app.providers.market_data import market_data_router

router = APIRouter(tags=["Workspace & Quant Tools"])


# ---------- SCREENER ----------
class ScreenerQueryRequest(BaseModel):
    asset_class: str | None = None
    exchange: str | None = None
    sector: str | None = None
    country: str | None = None
    min_price: float | None = None
    max_price: float | None = None
    min_change_pct: float | None = None
    max_pe: float | None = None
    max_expense_ratio: float | None = None


class SaveScreenerRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str = ""
    filters: list[dict] = Field(default_factory=list)


@router.post("/screeners/query")
def query_screener(payload: ScreenerQueryRequest, db: Session = Depends(get_db)):
    q = db.query(Instrument).join(Exchange).join(AssetClass).filter(Instrument.is_active.is_(True))
    if payload.asset_class:
        q = q.filter(AssetClass.code == payload.asset_class)
    if payload.exchange:
        q = q.filter(Exchange.code == payload.exchange)
    if payload.sector:
        q = q.filter(Instrument.sector.ilike(f"%{payload.sector}%"))
    if payload.country:
        q = q.filter(Instrument.country.ilike(f"%{payload.country}%"))

    rows = q.all()
    results = []
    for inst in rows:
        md = db.query(MarketData).filter(MarketData.instrument_id == inst.id).first()
        price = md.price if md else None
        chg = md.change_pct if md else None
        meta = inst.metadata_json or {}
        if payload.min_price is not None and (price is None or price < payload.min_price):
            continue
        if payload.max_price is not None and (price is None or price > payload.max_price):
            continue
        if payload.min_change_pct is not None and (chg is None or chg < payload.min_change_pct):
            continue
        if payload.max_pe is not None and (meta.get("pe_ratio") is None or meta["pe_ratio"] > payload.max_pe):
            continue
        if payload.max_expense_ratio is not None and (meta.get("expense_ratio") is None or meta["expense_ratio"] > payload.max_expense_ratio):
            continue
        results.append({
            "symbol": inst.symbol,
            "name": inst.name,
            "exchange": inst.exchange.code,
            "asset_class": inst.asset_class.code,
            "sector": inst.sector,
            "country": inst.country,
            "price": price,
            "change_pct": chg,
            "pe_ratio": meta.get("pe_ratio"),
            "expense_ratio": meta.get("expense_ratio"),
            "data_source": md.data_source if md else "unfetched",
        })
    return {"count": len(results), "results": results}


@router.get("/screeners")
def list_screeners(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(Screener).filter(Screener.user_id == user.id).all()
    return [
        {
            "id": s.id,
            "name": s.name,
            "description": s.description,
            "filters": [{"field": f.field, "operator": f.operator, "value": f.value_json} for f in s.filters],
        }
        for s in rows
    ]


@router.post("/screeners", status_code=201)
def create_screener(payload: SaveScreenerRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sc = Screener(user_id=user.id, name=payload.name, description=payload.description)
    db.add(sc)
    db.flush()
    for f in payload.filters:
        db.add(ScreenerFilter(screener_id=sc.id, field=f.get("field", ""), operator=f.get("operator", "eq"), value_json={"v": f.get("value")}))
    db.commit()
    return {"id": sc.id, "name": sc.name}


# ---------- WATCHLISTS ----------
class CreateWatchlistRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str = ""


class AddWatchlistItemRequest(BaseModel):
    symbol: str
    asset_group: str = "General"
    notes: str = ""


@router.get("/watchlists")
def list_watchlists(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    wls = db.query(Watchlist).filter(Watchlist.user_id == user.id).all()
    out = []
    for wl in wls:
        items = []
        for it in wl.items:
            inst = db.query(Instrument).filter(Instrument.id == it.instrument_id).first()
            md = db.query(MarketData).filter(MarketData.instrument_id == it.instrument_id).first()
            if inst:
                items.append({
                    "id": it.id,
                    "symbol": inst.symbol,
                    "name": inst.name,
                    "asset_class": inst.asset_class.code if inst.asset_class else "",
                    "asset_group": it.asset_group,
                    "notes": it.notes,
                    "price": md.price if md else None,
                    "change_pct": md.change_pct if md else None,
                })
        out.append({"id": wl.id, "name": wl.name, "description": wl.description, "items": items})
    return out


@router.post("/watchlists", status_code=201)
def create_watchlist(payload: CreateWatchlistRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    wl = Watchlist(user_id=user.id, name=payload.name, description=payload.description)
    db.add(wl)
    db.commit()
    db.refresh(wl)
    return {"id": wl.id, "name": wl.name}


@router.post("/watchlists/{watchlist_id}/items", status_code=201)
def add_watchlist_item(watchlist_id: int, payload: AddWatchlistItemRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    wl = db.query(Watchlist).filter(Watchlist.id == watchlist_id, Watchlist.user_id == user.id).first()
    if not wl:
        raise HTTPException(status_code=404, detail="Watchlist not found")
    inst = db.query(Instrument).filter(Instrument.symbol == payload.symbol).first()
    if not inst:
        raise HTTPException(status_code=404, detail="Instrument not found")
    existing = db.query(WatchlistItem).filter(WatchlistItem.watchlist_id == wl.id, WatchlistItem.instrument_id == inst.id).first()
    if existing:
        existing.notes = payload.notes
        existing.asset_group = payload.asset_group
    else:
        db.add(WatchlistItem(watchlist_id=wl.id, instrument_id=inst.id, asset_group=payload.asset_group, notes=payload.notes))
    db.commit()
    return {"status": "added"}


@router.delete("/watchlists/{watchlist_id}/items/{item_id}")
def remove_watchlist_item(watchlist_id: int, item_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    wl = db.query(Watchlist).filter(Watchlist.id == watchlist_id, Watchlist.user_id == user.id).first()
    if not wl:
        raise HTTPException(status_code=404, detail="Watchlist not found")
    item = db.query(WatchlistItem).filter(WatchlistItem.id == item_id, WatchlistItem.watchlist_id == wl.id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    db.delete(item)
    db.commit()
    return {"status": "deleted"}


# ---------- PORTFOLIOS ----------
class CreatePortfolioRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    base_currency: str = "USD"
    benchmark_symbol: str = "SPY"


class TransactionRequest(BaseModel):
    symbol: str
    tx_type: str  # BUY or SELL
    quantity: float = Field(gt=0)
    price: float = Field(gt=0)
    fees: float = Field(default=0.0, ge=0)
    notes: str = ""


@router.get("/portfolios")
def list_portfolios(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(Portfolio).filter(Portfolio.user_id == user.id).all()
    return [{"id": p.id, "name": p.name, "base_currency": p.base_currency, "benchmark_symbol": p.benchmark_symbol} for p in rows]


@router.post("/portfolios", status_code=201)
def create_portfolio(payload: CreatePortfolioRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    p = Portfolio(user_id=user.id, name=payload.name, base_currency=payload.base_currency, benchmark_symbol=payload.benchmark_symbol)
    db.add(p)
    db.commit()
    db.refresh(p)
    return {"id": p.id, "name": p.name}


@router.post("/portfolios/{portfolio_id}/transactions", status_code=201)
def record_transaction(portfolio_id: int, payload: TransactionRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    p = db.query(Portfolio).filter(Portfolio.id == portfolio_id, Portfolio.user_id == user.id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Portfolio not found")
    inst = db.query(Instrument).filter(Instrument.symbol == payload.symbol).first()
    if not inst:
        raise HTTPException(status_code=404, detail="Instrument not found")
    tx_type = payload.tx_type.upper()
    if tx_type not in ("BUY", "SELL"):
        raise HTTPException(status_code=400, detail="tx_type must be BUY or SELL")

    holding = db.query(PortfolioHolding).filter(PortfolioHolding.portfolio_id == p.id, PortfolioHolding.instrument_id == inst.id).first()
    if tx_type == "BUY":
        if not holding:
            holding = PortfolioHolding(portfolio_id=p.id, instrument_id=inst.id, quantity=payload.quantity, avg_cost=payload.price, realized_pnl=0.0)
            db.add(holding)
        else:
            total_cost = (holding.quantity * holding.avg_cost) + (payload.quantity * payload.price) + payload.fees
            new_qty = holding.quantity + payload.quantity
            holding.avg_cost = total_cost / new_qty
            holding.quantity = new_qty
    else:
        if not holding or holding.quantity < payload.quantity:
            raise HTTPException(status_code=400, detail="Insufficient holding quantity for SELL")
        realized = (payload.price - holding.avg_cost) * payload.quantity - payload.fees
        holding.realized_pnl += realized
        holding.quantity -= payload.quantity

    db.add(
        PortfolioTransaction(
            portfolio_id=p.id,
            instrument_id=inst.id,
            tx_type=tx_type,
            quantity=payload.quantity,
            price=payload.price,
            fees=payload.fees,
            notes=payload.notes,
        )
    )
    db.commit()
    return {"status": "recorded", "holding_quantity": holding.quantity, "avg_cost": round(holding.avg_cost, 4), "realized_pnl": round(holding.realized_pnl, 2)}


@router.get("/portfolios/{portfolio_id}/summary")
def portfolio_summary(portfolio_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    p = db.query(Portfolio).filter(Portfolio.id == portfolio_id, Portfolio.user_id == user.id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Portfolio not found")

    holdings_out = []
    total_value = 0.0
    total_cost = 0.0
    total_realized = 0.0
    alloc_asset: dict[str, float] = {}
    alloc_sector: dict[str, float] = {}
    alloc_country: dict[str, float] = {}
    alloc_currency: dict[str, float] = {}

    for h in p.holdings:
        inst = db.query(Instrument).filter(Instrument.id == h.instrument_id).first()
        if not inst:
            continue
        md = db.query(MarketData).filter(MarketData.instrument_id == inst.id).first()
        mark_price = md.price if md else h.avg_cost
        val = h.quantity * mark_price
        cost = h.quantity * h.avg_cost
        unrealized = val - cost
        total_value += val
        total_cost += cost
        total_realized += h.realized_pnl

        ac_name = inst.asset_class.name if inst.asset_class else "Other"
        alloc_asset[ac_name] = alloc_asset.get(ac_name, 0.0) + val
        alloc_sector[inst.sector] = alloc_sector.get(inst.sector, 0.0) + val
        alloc_country[inst.country] = alloc_country.get(inst.country, 0.0) + val
        alloc_currency[inst.quote_currency] = alloc_currency.get(inst.quote_currency, 0.0) + val

        holdings_out.append({
            "symbol": inst.symbol,
            "name": inst.name,
            "quantity": h.quantity,
            "avg_cost": round(h.avg_cost, 4),
            "mark_price": round(mark_price, 4),
            "price_source": md.data_source if md else "avg_cost_fallback",
            "market_value": round(val, 2),
            "unrealized_pnl": round(unrealized, 2),
            "realized_pnl": round(h.realized_pnl, 2),
        })

    return {
        "portfolio": {"id": p.id, "name": p.name, "base_currency": p.base_currency, "benchmark": p.benchmark_symbol},
        "total_value": round(total_value, 2),
        "total_cost": round(total_cost, 2),
        "total_unrealized_pnl": round(total_value - total_cost, 2),
        "total_realized_pnl": round(total_realized, 2),
        "holdings": holdings_out,
        "allocations": {
            "asset_class": alloc_asset,
            "sector": alloc_sector,
            "country": alloc_country,
            "currency": alloc_currency,
        },
    }


class StressTestRequest(BaseModel):
    equity_shock_pct: float = Field(default=-10.0, ge=-80.0, le=80.0)
    crypto_shock_pct: float = Field(default=-25.0, ge=-90.0, le=90.0)
    rate_shock_bps: float = Field(default=100.0, ge=-500.0, le=500.0)


@router.post("/portfolios/{portfolio_id}/stress-test")
def portfolio_stress_test(portfolio_id: int, payload: StressTestRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    p = db.query(Portfolio).filter(Portfolio.id == portfolio_id, Portfolio.user_id == user.id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Portfolio not found")

    base_value = 0.0
    stressed_value = 0.0
    breakdown = []
    for h in p.holdings:
        inst = db.query(Instrument).filter(Instrument.id == h.instrument_id).first()
        if not inst or h.quantity <= 0:
            continue
        md = db.query(MarketData).filter(MarketData.instrument_id == inst.id).first()
        px = md.price if md else h.avg_cost
        val = h.quantity * px
        ac = inst.asset_class.code if inst.asset_class else "equities"
        if ac in ("equities", "etfs", "indices", "mutual_funds"):
            shock = payload.equity_shock_pct / 100.0
        elif ac == "crypto":
            shock = payload.crypto_shock_pct / 100.0
        elif ac == "bonds":
            # Approximate duration ~7 yrs for unmodeled bond shock
            shock = -7.0 * (payload.rate_shock_bps / 10000.0)
        else:
            shock = 0.0
        s_val = val * (1.0 + shock)
        base_value += val
        stressed_value += s_val
        breakdown.append({"symbol": inst.symbol, "asset_class": ac, "base_value": round(val, 2), "stressed_value": round(s_val, 2), "impact_pct": round(shock * 100.0, 2)})

    return {
        "portfolio_id": p.id,
        "base_value": round(base_value, 2),
        "stressed_value": round(stressed_value, 2),
        "estimated_pnl_impact": round(stressed_value - base_value, 2),
        "estimated_impact_pct": round(((stressed_value - base_value) / base_value * 100.0), 2) if base_value > 0 else 0.0,
        "assumptions": [
            f"Equities/ETFs/Funds shocked by {payload.equity_shock_pct}%",
            f"Crypto shocked by {payload.crypto_shock_pct}%",
            f"Bonds approximated using 7.0y modified duration at {payload.rate_shock_bps} bps",
        ],
        "breakdown": breakdown,
    }


# ---------- BACKTESTING ----------
class BacktestRequest(BaseModel):
    symbol: str
    timeframe: str = "1d"
    strategy: str = "ema_crossover"
    initial_capital: float = 10000.0
    stop_loss_pct: float = 2.0
    take_profit_pct: float = 4.0
    commission_pct: float = 0.05
    slippage_bps: float = 5.0
    candles_override: list[dict] | None = None


@router.post("/backtests/run")
async def execute_backtest(payload: BacktestRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    inst = db.query(Instrument).filter(Instrument.symbol == payload.symbol).first()
    if not inst:
        raise HTTPException(status_code=404, detail="Instrument not found")

    if payload.candles_override:
        candles = payload.candles_override
    else:
        res = await market_data_router.get_candles(db, inst, timeframe=payload.timeframe, limit=300)
        candles = res.get("candles", [])

    bt_res = run_backtest(
        candles=candles,
        strategy=payload.strategy,
        initial_capital=payload.initial_capital,
        stop_loss_pct=payload.stop_loss_pct,
        take_profit_pct=payload.take_profit_pct,
        commission_pct=payload.commission_pct,
        slippage_bps=payload.slippage_bps,
    )
    if "error" in bt_res:
        raise HTTPException(status_code=400, detail=bt_res["error"])

    rec = Backtest(
        user_id=user.id,
        instrument_id=inst.id,
        timeframe=payload.timeframe,
        strategy_name=payload.strategy,
        config_json=payload.model_dump(exclude={"candles_override"}),
        metrics_json={k: v for k, v in bt_res.items() if k not in ("trades", "equity_curve")},
        equity_curve_json=bt_res["equity_curve"],
    )
    db.add(rec)
    db.flush()
    for tr in bt_res["trades"]:
        db.add(BacktestTrade(backtest_id=rec.id, **tr))
    db.commit()
    return {"id": rec.id, **bt_res}


@router.get("/backtests")
def list_backtests(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(Backtest).filter(Backtest.user_id == user.id).order_by(Backtest.created_at.desc()).limit(30).all()
    return [
        {
            "id": b.id,
            "strategy": b.strategy_name,
            "timeframe": b.timeframe,
            "metrics": b.metrics_json,
            "created_at": b.created_at.isoformat(),
        }
        for b in rows
    ]


# ---------- ECONOMIC CALENDAR ----------
@router.get("/calendar/events")
def list_economic_events(timezone_name: str = Query(default="UTC", alias="timezone"), db: Session = Depends(get_db)):
    try:
        tz = ZoneInfo(timezone_name)
    except Exception:
        tz = ZoneInfo("UTC")
    rows = db.query(EconomicEvent).order_by(EconomicEvent.event_time_utc.asc()).all()
    return [
        {
            "id": e.id,
            "title": e.title,
            "country": e.country,
            "currency": e.currency,
            "impact": e.impact,
            "event_time_utc": e.event_time_utc.isoformat(),
            "event_time_local": e.event_time_utc.replace(tzinfo=timezone.utc).astimezone(tz).isoformat()
            if e.event_time_utc.tzinfo is None
            else e.event_time_utc.astimezone(tz).isoformat(),
            "actual": e.actual,
            "forecast": e.forecast,
            "previous": e.previous,
            "source": e.source,
        }
        for e in rows
    ]


# ---------- ALERTS ----------
class CreateAlertRequest(BaseModel):
    symbol: str
    condition_type: str  # price_above, price_below, change_pct_above
    threshold: float
    channels: list[str] = ["in_app"]


@router.get("/alerts")
def list_alerts(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(Alert).filter(Alert.user_id == user.id).all()
    out = []
    for a in rows:
        inst = db.query(Instrument).filter(Instrument.id == a.instrument_id).first()
        out.append({
            "id": a.id,
            "symbol": inst.symbol if inst else "",
            "condition_type": a.condition_type,
            "threshold": a.threshold_json.get("value"),
            "channels": a.channels_json,
            "is_active": a.is_active,
            "last_triggered_at": a.last_triggered_at.isoformat() if a.last_triggered_at else None,
        })
    return out


@router.post("/alerts", status_code=201)
def create_alert(payload: CreateAlertRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    inst = db.query(Instrument).filter(Instrument.symbol == payload.symbol).first()
    if not inst:
        raise HTTPException(status_code=404, detail="Instrument not found")
    a = Alert(
        user_id=user.id,
        instrument_id=inst.id,
        condition_type=payload.condition_type,
        threshold_json={"value": payload.threshold},
        channels_json=payload.channels,
        is_active=True,
    )
    db.add(a)
    db.commit()
    db.refresh(a)
    return {"id": a.id, "status": "created"}


@router.post("/alerts/evaluate")
def evaluate_alerts(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    alerts = db.query(Alert).filter(Alert.user_id == user.id, Alert.is_active.is_(True)).all()
    triggered = []
    for a in alerts:
        md = db.query(MarketData).filter(MarketData.instrument_id == a.instrument_id).first()
        inst = db.query(Instrument).filter(Instrument.id == a.instrument_id).first()
        if not md or not inst:
            continue
        thresh = float(a.threshold_json.get("value", 0.0))
        hit = False
        obs = md.price
        if a.condition_type == "price_above" and md.price >= thresh:
            hit = True
        elif a.condition_type == "price_below" and md.price <= thresh:
            hit = True
        elif a.condition_type == "change_pct_above" and abs(md.change_pct) >= thresh:
            hit = True
            obs = md.change_pct

        if hit:
            now = datetime.now(timezone.utc)
            msg = f"Alert triggered for {inst.symbol}: {a.condition_type} {thresh} (observed {obs})"
            a.last_triggered_at = now
            db.add(AlertExecution(alert_id=a.id, observed_value=obs, message=msg))
            db.add(Notification(user_id=user.id, title=f"Alert: {inst.symbol}", message=msg))
            triggered.append({"alert_id": a.id, "symbol": inst.symbol, "message": msg})
    db.commit()
    return {"evaluated": len(alerts), "triggered": triggered}


# ---------- RESEARCH WORKSPACE ----------
class ResearchNoteRequest(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    content_md: str = ""
    symbol: str | None = None
    analysis_id: int | None = None
    tags: list[str] = Field(default_factory=list)


@router.get("/research/notes")
def list_notes(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(ResearchNote).filter(ResearchNote.user_id == user.id).order_by(ResearchNote.updated_at.desc()).all()
    return [
        {
            "id": n.id,
            "title": n.title,
            "content_md": n.content_md,
            "analysis_id": n.analysis_id,
            "tags": n.tags_json,
            "updated_at": n.updated_at.isoformat(),
        }
        for n in rows
    ]


@router.post("/research/notes", status_code=201)
def create_note(payload: ResearchNoteRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    inst = db.query(Instrument).filter(Instrument.symbol == payload.symbol).first() if payload.symbol else None
    note = ResearchNote(
        user_id=user.id,
        instrument_id=inst.id if inst else None,
        analysis_id=payload.analysis_id,
        title=payload.title,
        content_md=payload.content_md,
        tags_json=payload.tags,
    )
    db.add(note)
    db.commit()
    db.refresh(note)
    return {"id": note.id, "title": note.title}


@router.get("/research/export/csv")
def export_research_csv(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    notes = db.query(ResearchNote).filter(ResearchNote.user_id == user.id).all()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["ID", "Title", "Tags", "UpdatedAt", "Content"])
    for n in notes:
        writer.writerow([n.id, n.title, ",".join(n.tags_json), n.updated_at.isoformat(), n.content_md])
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=trendnew_research_notes.csv"},
    )
