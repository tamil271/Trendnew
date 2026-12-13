import os
from fastapi.testclient import TestClient

os.environ["DATABASE_URL"] = "sqlite:///./test_meridian_master.db"
os.environ["JWT_SECRET_KEY"] = "test-secret-key-at-least-32-bytes-long"
os.environ["ENABLE_DISCOVERY_SCHEDULER"] = "false"

from app.core.database import Base, engine
from app.engines.data_quality import validate_candles_quality
from app.engines.decision_engine import evaluate_structured_decision
from app.main import app


def test_data_quality_and_decision_engine_rules():
    # 1. Empty candles
    dq_empty = validate_candles_quality([])
    assert dq_empty["quality_status"] == "UNKNOWN"

    # 2. Invalid OHLC & duplicate timestamps
    dq_bad = validate_candles_quality([
        {"timestamp": "2026-01-01T00:00:00Z", "open": 100, "high": 90, "low": 95, "close": 98},
        {"timestamp": "2026-01-01T00:00:00Z", "open": 100, "high": 105, "low": 99, "close": 102},
    ])
    assert dq_bad["invalid_bars"] == 1
    assert dq_bad["duplicate_timestamps"] == 1
    assert dq_bad["quality_status"] in ("WARNING", "INVALID")

    # 3. Decision engine returns INSUFFICIENT EVIDENCE when indicators insufficient
    dec_insuff = evaluate_structured_decision(
        symbol="AAPL",
        asset_class="equities",
        mode="investment",
        price=None,
        indicators={"sufficient": False},
        structure={"trend": "Neutral"},
        risk_metrics={"sufficient": False},
        data_quality=dq_empty,
        data_source="unconfigured",
    )
    assert dec_insuff["classification"] == "INSUFFICIENT EVIDENCE"
    assert dec_insuff["confidence_status"] == "Confidence not yet calibrated"

    # 4. Conflict detection when trend is bullish but momentum is bearish
    dec_conflict = evaluate_structured_decision(
        symbol="AAPL",
        asset_class="equities",
        mode="investment",
        price=150.0,
        indicators={"sufficient": True, "sma_200": 130.0, "rsi_14": 42.0, "macd": -0.5, "macd_signal": 0.2, "adx_14": 25.0, "atr_14": 2.0},
        structure={"trend": "Bullish"},
        risk_metrics={"sufficient": True, "max_drawdown_pct": 12.0, "sharpe_ratio": 1.1},
        data_quality={"quality_status": "VALID", "warnings": []},
        data_source="test",
    )
    assert dec_conflict["conflict_detected"] is True
    assert dec_conflict["classification"] == "WAIT"


def test_decisions_ai_research_and_portfolio_stress_isolation():
    if os.path.exists("./test_meridian_master.db"):
        os.remove("./test_meridian_master.db")
    Base.metadata.create_all(bind=engine)
    try:
        with TestClient(app) as client:
            r_a = client.post("/api/v1/auth/register", json={"email": "u1@example.com", "password": "Password123!"})
            hdr_a = {"Authorization": f"Bearer {r_a.json()['access_token']}"}
            r_b = client.post("/api/v1/auth/register", json={"email": "u2@example.com", "password": "Password123!"})
            hdr_b = {"Authorization": f"Bearer {r_b.json()['access_token']}"}

            # Decision analyze & history persistence
            dec = client.post("/api/v1/decisions/BTC-USD/analyze?mode=investment", headers=hdr_a)
            assert dec.status_code == 200
            assert dec.json()["mode"] == "investment"
            hist = client.get("/api/v1/decisions/BTC-USD/history")
            assert hist.status_code == 200
            assert len(hist.json()) >= 1

            # Grounded AI Research Q&A
            ai_res = client.post("/api/v1/ai/research", json={"symbol": "US10Y", "question": "Explain bond duration and risk", "mode": "beginner"})
            assert ai_res.status_code == 200
            assert len(ai_res.json()["citations"]) >= 2

            # Portfolio Stress Test & IDOR protection
            pf = client.post("/api/v1/portfolios", json={"name": "Stress Test PF"}, headers=hdr_a)
            pf_id = pf.json()["id"]
            client.post(f"/api/v1/portfolios/{pf_id}/transactions", json={"symbol": "AAPL", "tx_type": "BUY", "quantity": 10, "price": 200.0}, headers=hdr_a)

            st_ok = client.post(f"/api/v1/portfolios/{pf_id}/stress-test", json={"equity_shock_pct": -10, "crypto_shock_pct": -25, "rate_shock_bps": 100}, headers=hdr_a)
            assert st_ok.status_code == 200
            assert st_ok.json()["base_value"] == 2000.0
            assert st_ok.json()["stressed_value"] == 1800.0

            st_idor = client.post(f"/api/v1/portfolios/{pf_id}/stress-test", json={"equity_shock_pct": -10}, headers=hdr_b)
            assert st_idor.status_code == 404

            # Universal multi-asset comparison
            cmp = client.get("/api/v1/assets/compare/universal?symbols=NVDA,AAPL,BTC-USD")
            assert cmp.status_code == 200
            assert len(cmp.json()["compared"]) == 3
    finally:
        Base.metadata.drop_all(bind=engine)
        engine.dispose()
        if os.path.exists("./test_meridian_master.db"):
            os.remove("./test_meridian_master.db")
