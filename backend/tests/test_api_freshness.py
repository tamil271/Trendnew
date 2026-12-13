from datetime import datetime, timedelta, timezone
import os
import time
from fastapi.testclient import TestClient

os.environ["DATABASE_URL"] = "sqlite:///./test_meridian_fresh.db"
os.environ["JWT_SECRET_KEY"] = "test-secret-key-at-least-32-bytes-long"

from app.core.database import Base, engine
from app.main import app
from app.providers.market_data import TTLCache, compute_freshness
from app.services.health_monitor import HealthMonitor


def test_compute_freshness_classifications():
    now = datetime.now(timezone.utc)
    fresh_ts = (now - timedelta(seconds=15)).isoformat()
    delayed_ts = (now - timedelta(seconds=300)).isoformat()
    stale_ts = (now - timedelta(seconds=7200)).isoformat()

    age_f, st_f = compute_freshness(fresh_ts, is_delayed=False)
    assert st_f == "FRESH"
    assert age_f is not None and age_f < 120

    age_d, st_d = compute_freshness(fresh_ts, is_delayed=True)
    assert st_d == "DELAYED"

    age_d2, st_d2 = compute_freshness(delayed_ts, is_delayed=False)
    assert st_d2 == "DELAYED"

    age_s, st_s = compute_freshness(stale_ts, is_delayed=True)
    assert st_s == "STALE"
    assert age_s is not None and age_s >= 3600

    _, st_u = compute_freshness("invalid-ts", is_delayed=False)
    assert st_u == "UNKNOWN"


def test_ttl_cache_expiration():
    cache = TTLCache(ttl_seconds=1)
    cache.set("k1", {"price": 100})
    assert cache.get("k1") == {"price": 100}
    time.sleep(1.1)
    assert cache.get("k1") is None


def test_health_monitor_and_monitoring_endpoint():
    hm = HealthMonitor()
    hm.record("CoinGecko", True, 120.5, "crypto", data_age_seconds=10.0, is_delayed=False)
    hm.record("Yahoo Finance", False, 250.0, "bonds", error_msg="Timeout")
    snap = hm.snapshot({"CoinGecko": True, "Yahoo Finance": True})
    assert len(snap["providers"]) == 5
    cg = next(p for p in snap["providers"] if p["provider"] == "CoinGecko")
    assert cg["status"] == "Healthy"
    assert cg["avg_response_time_ms"] == 120.5
    assert len(snap["error_logs"]) == 1

    Base.metadata.create_all(bind=engine)
    try:
        with TestClient(app) as client:
            r = client.get("/api/v1/monitoring/health")
            assert r.status_code == 200
            data = r.json()
            assert "providers" in data
            assert "categories" in data
    finally:
        Base.metadata.drop_all(bind=engine)
        engine.dispose()
        if os.path.exists("./test_meridian_fresh.db"):
            os.remove("./test_meridian_fresh.db")
