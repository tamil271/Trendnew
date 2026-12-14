import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from app.api import ai_research, analysis, asset_intelligence, auth, decisions, faq, markets, monitoring, sip_planning, workspace
from app.core.config import get_settings
from app.core.database import Base, SessionLocal, engine
from app.services.discovery_scheduler import discovery_background_loop
from app.services.seed_service import seed_reference_data

settings = get_settings()


def _ensure_instrument_columns() -> None:
    new_cols = [
        ("industry", "VARCHAR(96) DEFAULT '' NOT NULL"),
        ("isin", "VARCHAR(24)"),
        ("figi", "VARCHAR(24)"),
        ("provider_id", "VARCHAR(64)"),
        ("issuer", "VARCHAR(120)"),
        ("bond_maturity", "VARCHAR(32)"),
        ("coupon_rate", "FLOAT"),
        ("asset_status", "VARCHAR(24) DEFAULT 'Active' NOT NULL"),
        ("data_provider", "VARCHAR(64) DEFAULT 'bootstrap_reference' NOT NULL"),
        ("discovered_at", "DATETIME"),
        ("verified_at", "DATETIME"),
        ("last_synced_at", "DATETIME"),
    ]
    sync_log_cols = [
        ("job_type", "VARCHAR(32) DEFAULT 'incremental' NOT NULL"),
        ("duplicates_skipped", "INTEGER DEFAULT 0 NOT NULL"),
        ("retry_count", "INTEGER DEFAULT 0 NOT NULL"),
    ]
    with engine.connect() as conn:
        if settings.DATABASE_URL.startswith("sqlite"):
            cols = {row[1] for row in conn.execute(text("PRAGMA table_info(instruments)"))}
            for col_name, col_def in new_cols:
                if col_name not in cols:
                    conn.execute(text(f"ALTER TABLE instruments ADD COLUMN {col_name} {col_def}"))
            s_cols = {row[1] for row in conn.execute(text("PRAGMA table_info(asset_sync_logs)"))}
            for col_name, col_def in sync_log_cols:
                if col_name not in s_cols:
                    conn.execute(text(f"ALTER TABLE asset_sync_logs ADD COLUMN {col_name} {col_def}"))
            conn.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    _ensure_instrument_columns()
    db = SessionLocal()
    try:
        seed_reference_data(db)
    finally:
        db.close()
    bg_task = asyncio.create_task(discovery_background_loop()) if settings.ENABLE_DISCOVERY_SCHEDULER else None
    yield
    if bg_task:
        bg_task.cancel()


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


@app.get("/health")
def health():
    return {"status": "ok", "service": settings.APP_NAME, "version": settings.APP_VERSION}


app.include_router(auth.router, prefix="/api/v1")
app.include_router(markets.router, prefix="/api/v1")
app.include_router(asset_intelligence.router, prefix="/api/v1")
app.include_router(decisions.router, prefix="/api/v1")
app.include_router(ai_research.router, prefix="/api/v1")
app.include_router(analysis.router, prefix="/api/v1")
app.include_router(monitoring.router, prefix="/api/v1")
app.include_router(workspace.router, prefix="/api/v1")
app.include_router(faq.router, prefix="/api/v1")
app.include_router(sip_planning.router, prefix="/api/v1")
