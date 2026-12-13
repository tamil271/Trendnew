import os
from fastapi.testclient import TestClient

os.environ["DATABASE_URL"] = "sqlite:///./test_meridian_sync.db"
os.environ["JWT_SECRET_KEY"] = "test-secret-key-at-least-32-bytes-long"

from app.core.database import Base, SessionLocal, engine
from app.main import app
from app.services.asset_sync_service import _upsert_instrument
from app.services.seed_service import seed_reference_data


def test_dynamic_asset_master_upsert_search_pagination():
    if os.path.exists("./test_meridian_sync.db"):
        os.remove("./test_meridian_sync.db")
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_reference_data(db)
        # 1. Insert new asset dynamically with ISIN and issuer
        inst, is_new = _upsert_instrument(
            db=db,
            symbol="TSLA",
            name="Tesla, Inc.",
            exchange_code="NASDAQ",
            asset_class_code="equities",
            provider="Yahoo Finance",
            currency="USD",
            country="United States",
            sector="Consumer Cyclical",
            isin="US88160R1014",
        )
        assert is_new is True
        db.commit()

        # 2. Duplicate upsert must update without creating duplicate or wiping ISIN
        inst2, is_new2 = _upsert_instrument(
            db=db,
            symbol="TSLA",
            name="Tesla, Inc.",
            exchange_code="NASDAQ",
            asset_class_code="equities",
            provider="Yahoo Finance",
            isin=None,
        )
        assert is_new2 is False
        assert inst2.isin == "US88160R1014"
        db.commit()
    finally:
        db.close()

    with TestClient(app) as client:
        # Search by ISIN
        r_isin = client.get("/api/v1/markets/instruments?paginated=true&q=US88160R1014")
        assert r_isin.status_code == 200
        assert r_isin.json()["total"] == 1
        assert r_isin.json()["items"][0]["symbol"] == "TSLA"

        # Pagination + country filter
        r_page = client.get("/api/v1/markets/instruments?paginated=true&country=India&limit=3&offset=0")
        assert r_page.status_code == 200
        assert len(r_page.json()["items"]) <= 3
        assert r_page.json()["total"] >= 3

        # Sync logs endpoint
        r_logs = client.get("/api/v1/markets/assets/sync-logs")
        assert r_logs.status_code == 200
        assert isinstance(r_logs.json(), list)

    Base.metadata.drop_all(bind=engine)
    engine.dispose()
    if os.path.exists("./test_meridian_sync.db"):
        os.remove("./test_meridian_sync.db")
