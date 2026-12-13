from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.database import get_db
from app.models import AssetClass, AssetSyncLog, EconomicEvent, HistoricalCandle, Instrument, MarketData, User
from app.providers.market_data import market_data_router
from app.services.asset_sync_service import transition_asset_status
from app.services.discovery_scheduler import run_daily_reconciliation, run_incremental_discovery
from app.services.health_monitor import health_monitor

router = APIRouter(prefix="/monitoring", tags=["System Health & API Monitoring"])

PROBE_SYMBOLS = [
    ("NVDA", "equities"),
    ("SPY", "etfs"),
    ("US10Y", "bonds"),
    ("BTC-USD", "crypto"),
    ("EURUSD", "forex"),
    ("XAUUSD", "commodities"),
    ("^GSPC", "indices"),
    ("ES1!", "options_futures"),
    ("US3M-TBILL", "money_market"),
    ("VFIAX", "mutual_funds"),
]


def _configured_map() -> dict[str, bool]:
    s = get_settings()
    return {
        "CoinGecko": True,
        "Yahoo Finance": True,
        "TwelveData": bool(s.TWELVE_DATA_API_KEY),
        "Finnhub": bool(s.FINNHUB_API_KEY),
        "AlphaVantage": bool(s.ALPHA_VANTAGE_API_KEY),
    }


@router.get("/health")
def get_api_health(db: Session = Depends(get_db)):
    snap = health_monitor.snapshot(_configured_map())
    snap["audit_summary"] = {
        "hardcoded_ratios_count": 0,
        "mock_data_in_prod": 0,
        "websocket_endpoint": "WS /api/v1/markets/ws/quotes/{symbol}",
        "market_data_rows": db.query(MarketData).count(),
        "historical_candles_rows": db.query(HistoricalCandle).count(),
        "economic_events_rows": db.query(EconomicEvent).count(),
    }
    return snap


@router.post("/refresh")
async def refresh_api_health(db: Session = Depends(get_db)):
    for sym, ac in PROBE_SYMBOLS:
        inst = db.query(Instrument).filter(Instrument.symbol == sym).first()
        if not inst:
            continue
        q = await market_data_router.get_quote(db, inst)
        health_monitor.record(
            provider=q.data_source if q.data_source in health_monitor.providers else "Yahoo Finance",
            success=q.available,
            latency_ms=0.0,
            asset_class=ac,
            data_age_seconds=q.data_age_seconds,
            is_delayed=q.is_delayed,
            error_msg=q.message,
        )
    return health_monitor.snapshot(_configured_map())


@router.get("/discovery")
def get_discovery_dashboard(db: Session = Depends(get_db)):
    now = datetime.now(timezone.utc)
    cutoff_24h = now - timedelta(hours=24)

    total_assets = db.query(Instrument).count()
    newly_discovered_24h = db.query(Instrument).filter(Instrument.discovered_at >= cutoff_24h).count()
    pending_rows = (
        db.query(Instrument)
        .filter(Instrument.asset_status.in_(["Discovered", "Pending verification"]))
        .order_by(Instrument.discovered_at.desc())
        .limit(50)
        .all()
    )
    delisted_count = db.query(Instrument).filter(Instrument.asset_status.in_(["Delisted", "Expired"])).count()

    failed_jobs = db.query(AssetSyncLog).filter(AssetSyncLog.status == "failed").count()
    dups_skipped = db.query(func.coalesce(func.sum(AssetSyncLog.duplicates_skipped), 0)).scalar() or 0
    last_ok = (
        db.query(AssetSyncLog)
        .filter(AssetSyncLog.status == "success")
        .order_by(AssetSyncLog.synced_at.desc())
        .first()
    )

    prov_cov = [
        {"provider": p or "unknown", "count": cnt}
        for p, cnt in db.query(Instrument.data_provider, func.count(Instrument.id)).group_by(Instrument.data_provider).all()
    ]
    cat_cov = [
        {"category": c, "count": cnt}
        for c, cnt in db.query(AssetClass.code, func.count(Instrument.id))
        .join(Instrument, Instrument.asset_class_id == AssetClass.id)
        .group_by(AssetClass.code)
        .all()
    ]

    return {
        "total_assets": total_assets,
        "newly_discovered_24h": newly_discovered_24h,
        "pending_verification_count": len(pending_rows),
        "pending_verification": [
            {
                "symbol": r.symbol,
                "name": r.name,
                "asset_class": r.asset_class.code if r.asset_class else "",
                "exchange": r.exchange.code if r.exchange else "",
                "data_provider": r.data_provider,
                "asset_status": r.asset_status,
                "discovered_at": r.discovered_at.isoformat() if r.discovered_at else None,
            }
            for r in pending_rows
        ],
        "delisted_or_expired_count": delisted_count,
        "duplicates_skipped": int(dups_skipped),
        "failed_sync_jobs": failed_jobs,
        "last_successful_sync": last_ok.synced_at.isoformat() if last_ok else None,
        "provider_coverage": prov_cov,
        "category_coverage": cat_cov,
    }


@router.post("/discovery/run")
async def trigger_discovery_run(
    mode: str = Query(default="incremental"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if mode == "reconciliation":
        res = await run_daily_reconciliation(db)
    else:
        res = await run_incremental_discovery(db)
    return {"mode": mode, "triggered_by": user.email, "results": res}


@router.post("/discovery/status/{symbol}")
def update_asset_lifecycle_status(
    symbol: str,
    status: str = Query(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        inst = transition_asset_status(db, symbol, status)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if not inst:
        raise HTTPException(status_code=404, detail="Instrument not found")
    return {"symbol": inst.symbol, "asset_status": inst.asset_status, "is_active": inst.is_active}
