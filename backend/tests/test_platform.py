from datetime import date, datetime, time, timezone
import math
import os
import pytest
from fastapi.testclient import TestClient

os.environ["DATABASE_URL"] = "sqlite:///./test_meridian.db"
os.environ["JWT_SECRET_KEY"] = "test-secret-key-at-least-32-bytes-long"

from app.core.database import Base, engine
from app.engines.asset_adapters import compute_bond_analytics
from app.engines.backtester import run_backtest
from app.engines.indicators import compute_all_indicators, compute_risk_metrics
from app.engines.risk import calculate_position_size
from app.engines.smart_money import analyze_smart_money
from app.engines.structure import analyze_market_structure
from app.main import app
from app.models import Exchange, MarketHoliday
from app.services.calendar_service import compute_exchange_status


def _synthetic_candles(n: int = 80, trend: float = 0.6) -> list[dict]:
    """Synthetic OHLCV fixture strictly for automated unit/integration tests."""
    bars = []
    price = 100.0
    for i in range(n):
        wave = math.sin(i * 0.45) * 2.2
        o = price
        c = max(10.0, price + trend + wave * 0.4)
        h = max(o, c) + 1.1
        l = min(o, c) - 1.0
        bars.append({
            "timestamp": f"2026-01-{(i % 28) + 1:02d}T{i % 24:02d}:00:00+00:00",
            "open": round(o, 2),
            "high": round(h, 2),
            "low": round(l, 2),
            "close": round(c, 2),
            "volume": 1000.0 + i * 25.0,
        })
        price = c
    return bars


@pytest.fixture(scope="module")
def client():
    if os.path.exists("./test_meridian.db"):
        os.remove("./test_meridian.db")
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as c:
        yield c
    Base.metadata.drop_all(bind=engine)
    engine.dispose()
    if os.path.exists("./test_meridian.db"):
        os.remove("./test_meridian.db")


def test_health_and_markets(client: TestClient):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

    ov = client.get("/api/v1/markets/overview?timezone=Asia/Kolkata")
    assert ov.status_code == 200
    exchanges = ov.json()["exchanges"]
    assert len(exchanges) >= 10
    codes = {e["exchange_code"] for e in exchanges}
    assert {"NSE", "NYSE", "NASDAQ", "CRYPTO"}.issubset(codes)


def test_exchange_calendar_timezone_and_holiday():
    nse = Exchange(
        code="NSE",
        name="National Stock Exchange",
        country="India",
        timezone="Asia/Kolkata",
        currency="INR",
        is_24_7=False,
        open_time=time(9, 15),
        close_time=time(15, 30),
        pre_market_open=time(9, 0),
        post_market_close=time(16, 0),
    )
    # 2026-12-01 is Tuesday; 05:00 UTC = 10:30 IST -> OPEN
    res_open = compute_exchange_status(nse, [], now_utc=datetime(2026, 12, 1, 5, 0, tzinfo=timezone.utc), user_tz_name="America/New_York")
    assert res_open["status"] == "OPEN"
    assert res_open["is_open"] is True

    # Holiday check
    hol = [MarketHoliday(exchange_id=1, holiday_date=date(2026, 12, 1), name="Test Holiday", is_full_day=True)]
    res_hol = compute_exchange_status(nse, hol, now_utc=datetime(2026, 12, 1, 5, 0, tzinfo=timezone.utc))
    assert res_hol["status"] == "HOLIDAY"
    assert res_hol["is_open"] is False


def test_quant_engines_and_backtester():
    candles = _synthetic_candles(90, trend=0.5)
    ind = compute_all_indicators(candles)
    assert ind["sufficient"] is True
    assert 0 <= ind["rsi_14"] <= 100
    assert ind["atr_14"] > 0

    struct = analyze_market_structure(candles)
    assert struct["sufficient"] is True
    assert struct["trend"] in {"Bullish", "Bearish", "Neutral", "Mixed"}

    smc = analyze_smart_money(candles)
    assert smc["sufficient"] is True
    assert smc["dealing_range"]["zone"] in {"Premium", "Discount"}

    pos = calculate_position_size(10000, 1.0, 100.0, 95.0)
    assert pos["risk_amount"] == 100.0
    assert pos["units"] == 20.0

    bt = run_backtest(candles, strategy="ema_crossover", initial_capital=10000.0)
    assert "equity_curve" in bt
    assert len(bt["equity_curve"]) > 0
    assert bt["max_drawdown_pct"] >= 0


def test_auth_isolation_analysis_portfolio_alerts_research(client: TestClient):
    # Register User A
    reg_a = client.post("/api/v1/auth/register", json={"email": "alice@example.com", "password": "Password123!", "full_name": "Alice"})
    assert reg_a.status_code == 201
    tok_a = reg_a.json()["access_token"]
    hdr_a = {"Authorization": f"Bearer {tok_a}"}

    # Register User B
    reg_b = client.post("/api/v1/auth/register", json={"email": "bob@example.com", "password": "Password123!", "full_name": "Bob"})
    assert reg_b.status_code == 201
    hdr_b = {"Authorization": f"Bearer {reg_b.json()['access_token']}"}

    # Run 19-section AI analysis with synthetic candles override
    candles = _synthetic_candles(70, trend=0.4)
    ana = client.post("/api/v1/analysis/run", json={"symbol": "AAPL", "timeframe": "1d", "candles_override": candles}, headers=hdr_a)
    assert ana.status_code == 200
    report = ana.json()["report"]
    assert len(report.keys()) == 19
    assert ana.json()["overall_bias"] in {"Bullish", "Bearish", "Neutral", "Mixed", "Insufficient data"}

    # User B cannot read User A's analysis
    forbidden = client.get(f"/api/v1/analysis/{ana.json()['id']}", headers=hdr_b)
    assert forbidden.status_code == 404

    # Portfolio Buy/Sell & P&L
    pf = client.post("/api/v1/portfolios", json={"name": "Core Equity", "base_currency": "USD"}, headers=hdr_a)
    assert pf.status_code == 201
    pf_id = pf.json()["id"]
    b1 = client.post(f"/api/v1/portfolios/{pf_id}/transactions", json={"symbol": "AAPL", "tx_type": "BUY", "quantity": 10, "price": 150.0, "fees": 0}, headers=hdr_a)
    assert b1.status_code == 201
    s1 = client.post(f"/api/v1/portfolios/{pf_id}/transactions", json={"symbol": "AAPL", "tx_type": "SELL", "quantity": 4, "price": 175.0, "fees": 0}, headers=hdr_a)
    assert s1.status_code == 201
    assert s1.json()["realized_pnl"] == 100.0
    assert s1.json()["holding_quantity"] == 6.0

    # Research note & CSV export
    rn = client.post("/api/v1/research/notes", json={"title": "AAPL Thesis", "content_md": "Bullish structure.", "symbol": "AAPL", "analysis_id": ana.json()["id"]}, headers=hdr_a)
    assert rn.status_code == 201
    csv_res = client.get("/api/v1/research/export/csv", headers=hdr_a)
    assert csv_res.status_code == 200
    assert "AAPL Thesis" in csv_res.text


def test_universal_asset_intelligence_and_bond_etf_adapters(client: TestClient):
    # Bond math deterministic verification
    bond = compute_bond_analytics(face_value=1000.0, coupon_rate_pct=5.0, years_to_maturity=10.0, market_price=950.0, coupon_freq=2)
    assert bond["yield_to_maturity_pct"] > 5.0
    assert bond["modified_duration_years"] > 0
    assert bond["convexity"] > 0
    assert len(bond["rate_shock_scenarios"]) == 4

    sim = client.post("/api/v1/assets/bond/simulate", json={"face_value": 1000, "coupon_rate_pct": 4.25, "years_to_maturity": 10, "market_price": 980})
    assert sim.status_code == 200
    assert sim.json()["yield_to_maturity_pct"] > 4.25

    # Risk metrics verification
    candles = _synthetic_candles(60, trend=0.4)
    rm = compute_risk_metrics(candles)
    assert rm["sufficient"] is True
    assert rm["max_drawdown_pct"] >= 0
    assert "sortino_ratio" in rm
    assert "var_95_daily_pct" in rm

    # Verify Universal Asset Intelligence endpoint across all 8 required test instruments
    for sym in ["NVDA", "AAPL", "NIFTYBEES.NS", "SPY", "US10Y", "XAUUSD", "BTC-USD", "EURUSD"]:
        res = client.get(f"/api/v1/assets/{sym}/intelligence?timeframe=1d")
        assert res.status_code == 200
        body = res.json()
        assert body["header"]["symbol"] == sym
        assert "investment_mode" in body["decision_intelligence"]
        assert "trading_mode" in body["decision_intelligence"]
        assert len(body["beginner_glossary"]) >= 5
        assert "adapter" in body["adapter_section"]

    # ETF Comparison endpoint
    cmp = client.get("/api/v1/assets/etf/compare?symbols=SPY,QQQ,NIFTYBEES.NS")
    assert cmp.status_code == 200
    assert len(cmp.json()["compared"]) == 3
