import asyncio
import os
from fastapi.testclient import TestClient

os.environ["DATABASE_URL"] = "sqlite:///./test_meridian_discovery.db"
os.environ["JWT_SECRET_KEY"] = "test-secret-key-at-least-32-bytes-long"
os.environ["ENABLE_DISCOVERY_SCHEDULER"] = "false"

from app.core.database import Base, SessionLocal, engine
from app.main import app
from app.models import AssetSyncLog, Instrument
from app.services.asset_sync_service import _upsert_instrument, transition_asset_status
from app.services.discovery_scheduler import run_with_retry
from app.services.seed_service import seed_reference_data


def test_automatic_discovery_lifecycle_retry_and_detail():
    if os.path.exists("./test_meridian_discovery.db"):
        os.remove("./test_meridian_discovery.db")
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_reference_data(db)

        # 1. Simulate newly discovered IPO stock from a test provider payload
        inst, is_new = _upsert_instrument(
            db=db,
            symbol="NEWIPO-TEST",
            name="New Horizon Robotics Corp",
            exchange_code="NASDAQ",
            asset_class_code="equities",
            provider="TestProvider",
            isin="US000000TEST",
            figi="BBG000TEST01",
            initial_status="Pending verification",
        )
        assert is_new is True
        assert inst.asset_status == "Pending verification"
        assert inst.discovered_at is not None
        db.commit()

        # 2. Duplicate prevention by ISIN & FIGI
        dup, is_new2 = _upsert_instrument(
            db=db,
            symbol="NEWIPO-TEST-ALT",
            name="New Horizon Robotics Corp",
            exchange_code="NASDAQ",
            asset_class_code="equities",
            provider="TestProvider",
            isin="US000000TEST",
        )
        assert is_new2 is False
        assert dup.id == inst.id

        # 3. Failed discovery job retries and logs retry_count
        attempts = {"count": 0}

        async def _failing_job():
            attempts["count"] += 1
            return {"provider": "TestProvider", "status": "failed", "error": "Simulated 503"}

        retry_res = asyncio.run(run_with_retry(db, "TestProvider", "equities", "incremental", _failing_job, max_retries=2, backoff_seconds=0.01))
        assert attempts["count"] == 3
        assert retry_res["retries"] == 2
        log = db.query(AssetSyncLog).filter(AssetSyncLog.provider == "TestProvider").first()
        assert log is not None and log.retry_count == 2
    finally:
        db.close()

    with TestClient(app) as client:
        reg = client.post("/api/v1/auth/register", json={"email": "admin@example.com", "password": "Password123!"})
        hdr = {"Authorization": f"Bearer {reg.json()['access_token']}"}

        # Before verification: excluded from normal searchable list
        pre = client.get("/api/v1/markets/instruments?q=NEWIPO-TEST")
        assert len(pre.json()) == 0

        # Discovery dashboard shows 1 pending verification
        dash = client.get("/api/v1/monitoring/discovery")
        assert dash.status_code == 200
        assert dash.json()["pending_verification_count"] >= 1

        # Verify asset via Admin endpoint
        ver = client.post("/api/v1/monitoring/discovery/status/NEWIPO-TEST?status=Verified", headers=hdr)
        assert ver.status_code == 200
        assert ver.json()["asset_status"] == "Verified"

        # Now searchable
        post = client.get("/api/v1/markets/instruments?q=NEWIPO-TEST")
        assert len(post.json()) == 1

        # Universal detail page loads dynamically without fabricating price
        detail = client.get("/api/v1/assets/NEWIPO-TEST/intelligence")
        assert detail.status_code == 200
        assert detail.json()["header"]["quote"]["available"] is False

        # Delist preserves record in DB
        delist = client.post("/api/v1/monitoring/discovery/status/NEWIPO-TEST?status=Delisted", headers=hdr)
        assert delist.status_code == 200
        assert delist.json()["asset_status"] == "Delisted"
        assert delist.json()["is_active"] is False

    Base.metadata.drop_all(bind=engine)
    engine.dispose()
    if os.path.exists("./test_meridian_discovery.db"):
        os.remove("./test_meridian_discovery.db")
