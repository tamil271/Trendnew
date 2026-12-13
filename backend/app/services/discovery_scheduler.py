import asyncio
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable
from sqlalchemy.orm import Session
from app.core.config import get_settings
from app.core.database import SessionLocal
from app.models import AssetSyncLog
from app.services.asset_sync_service import (
    discover_and_sync_yahoo,
    sync_coingecko_assets,
    sync_frankfurter_forex,
    sync_us_treasury_bonds,
)


async def run_with_retry(
    db: Session,
    provider: str,
    asset_class: str,
    job_type: str,
    fn: Callable[[], Awaitable[dict[str, Any]]],
    max_retries: int = 2,
    backoff_seconds: float = 1.0,
) -> dict[str, Any]:
    """Execute a discovery job with bounded retries on failure."""
    attempt = 0
    last_res: dict[str, Any] = {"provider": provider, "status": "failed", "error": "Unknown"}
    while attempt <= max_retries:
        res = await fn()
        if res.get("status") == "success":
            return {**res, "retries": attempt}
        last_res = res
        attempt += 1
        if attempt <= max_retries:
            await asyncio.sleep(backoff_seconds * attempt)

    # Record final retry count on failure
    db.add(
        AssetSyncLog(
            provider=provider,
            asset_class=asset_class,
            job_type=job_type,
            status="failed",
            retry_count=attempt - 1,
            error_message=str(last_res.get("error") or "Failed after retries")[:250],
        )
    )
    db.commit()
    return {**last_res, "retries": attempt - 1}


async def run_incremental_discovery(db: Session) -> list[dict[str, Any]]:
    results = []
    results.append(await run_with_retry(db, "CoinGecko", "crypto", "incremental", lambda: sync_coingecko_assets(db, page=1, per_page=20)))
    results.append(await run_with_retry(db, "Frankfurter (ECB)", "forex", "incremental", lambda: sync_frankfurter_forex(db)))
    results.append(await run_with_retry(db, "US Treasury Fiscal Data", "bonds", "incremental", lambda: sync_us_treasury_bonds(db, page_size=10)))
    results.append(await run_with_retry(db, "Yahoo Finance", "etfs", "incremental", lambda: discover_and_sync_yahoo(db, query="ETF", quotes_count=10)))
    return results


async def run_daily_reconciliation(db: Session) -> list[dict[str, Any]]:
    results = []
    results.append(await run_with_retry(db, "CoinGecko", "crypto", "daily_reconciliation", lambda: sync_coingecko_assets(db, page=1, per_page=40)))
    results.append(await run_with_retry(db, "US Treasury Fiscal Data", "bonds", "daily_reconciliation", lambda: sync_us_treasury_bonds(db, page_size=25)))
    for q in ("SPDR", "iShares", "Vanguard", "NIFTY"):
        results.append(await run_with_retry(db, "Yahoo Finance", "multi", "daily_reconciliation", lambda query=q: discover_and_sync_yahoo(db, query=query, quotes_count=10)))
    return results


async def discovery_background_loop() -> None:
    settings = get_settings()
    interval = max(300, settings.DISCOVERY_INCREMENTAL_MINUTES * 60)
    last_daily: datetime | None = None
    while True:
        try:
            db = SessionLocal()
            try:
                now = datetime.now(timezone.utc)
                if last_daily is None or (now - last_daily).total_seconds() >= 86400:
                    await run_daily_reconciliation(db)
                    last_daily = now
                else:
                    await run_incremental_discovery(db)
            finally:
                db.close()
        except asyncio.CancelledError:
            break
        except Exception:
            pass
        await asyncio.sleep(interval)
