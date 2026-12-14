from datetime import date
from fastapi.testclient import TestClient

from app.engines.sip_calculator import calculate_cagr, calculate_rolling_returns, calculate_xirr
from app.main import app


client = TestClient(app)


def test_sip_and_step_up_calculation():
    resp = client.post(
        "/api/v1/sip-planning/calculate",
        json={
            "monthly_sip": 1000,
            "lumpsum": 5000,
            "horizon_years": 10,
            "annual_return_pct": 12.0,
            "annual_step_up_pct": 10.0,
            "inflation_rate_pct": 5.0,
            "expense_ratio_pct": 0.2,
            "transaction_cost_pct": 0.05,
            "contribution_timing": "start",
            "currency": "USD",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["engine_version"] == "sip_calc_v1.0"
    assert data["summary"]["projected_value"] > data["summary"]["total_invested"]
    assert data["summary"]["inflation_adjusted_corpus"] < data["summary"]["projected_value"]
    assert data["summary"]["total_fee_drag"] > 0
    assert len(data["yearly_schedule"]) == 10
    assert set(data["scenarios"].keys()) == {"conservative", "base", "optimistic"}


def test_goal_required_sip_solver():
    resp = client.post(
        "/api/v1/sip-planning/goal-required-sip",
        json={
            "target_amount": 100000,
            "horizon_years": 10,
            "annual_return_pct": 10.0,
            "annual_step_up_pct": 0.0,
            "lumpsum": 0.0,
            "inflation_rate_pct": 5.0,
            "adjust_target_for_inflation": True,
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["inflation_adjusted_target"] > data["target_today"]
    assert data["required_monthly_sip"] > 0


def test_xirr_cagr_and_rolling_returns():
    cfs = [
        (date(2024, 1, 1), -1000.0),
        (date(2025, 1, 1), 1100.0),
    ]
    xirr = calculate_xirr(cfs)
    assert xirr is not None and 9.9 <= xirr <= 10.1
    assert calculate_cagr(1000.0, 1210.0, 2.0) == 10.0

    closes = [100.0 * (1.0004 ** i) for i in range(300)]
    rr = calculate_rolling_returns(closes, window_bars=252)
    assert rr["sufficient"] is True
    assert rr["latest_pct"] > 0

    resp = client.post(
        "/api/v1/sip-planning/xirr",
        json={
            "cashflows": [
                {"tx_date": "2024-01-01", "amount": -1000.0},
                {"tx_date": "2025-01-01", "amount": 1120.0},
            ]
        },
    )
    assert resp.status_code == 200
    assert resp.json()["available"] is True


def test_zero_return_sip_calculation():
    resp = client.post(
        "/api/v1/sip-planning/calculate",
        json={
            "monthly_sip": 500,
            "lumpsum": 1000,
            "horizon_years": 2,
            "annual_return_pct": 0.0,
            "annual_step_up_pct": 0.0,
            "inflation_rate_pct": 0.0,
            "expense_ratio_pct": 0.0,
            "transaction_cost_pct": 0.0,
            "contribution_timing": "end",
            "currency": "USD",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["summary"]["total_invested"] == 13000.0
    assert data["summary"]["projected_value"] == 13000.0


def test_risk_assessment_emergency_guardrail():
    with TestClient(app) as c:
        resp = c.post(
            "/api/v1/sip-planning/risk-assessment/preview",
            json={
                "horizon_years": 15,
                "risk_tolerance_score": 10,
                "income_stability": "stable",
                "emergency_fund_months": 1.0,
                "liquidity_need": "low",
                "investment_experience": "advanced",
            },
        )
    assert resp.status_code == 200
    data = resp.json()
    assert data["recommended_allocation"].get("crypto", 0.0) == 0.0
    assert any("emergency savings" in c.lower() for c in data["constraints_applied"])


def test_sip_plan_auth_isolation_and_weight_validation():
    # Unauthenticated list must return 401
    unauth = client.get("/api/v1/sip-planning/plans")
    assert unauth.status_code == 401

    # Register + login
    email = "sip_tester@example.com"
    with TestClient(app) as c:
        c.post(
            "/api/v1/auth/register",
            json={"email": email, "password": "StrongPassword123!", "full_name": "SIP Tester"},
        )
        login = c.post(
            "/api/v1/auth/login",
            json={"email": email, "password": "StrongPassword123!"},
        )
        assert login.status_code == 200
        token = login.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # Query real catalogue instruments
        cat = c.get("/api/v1/sip-planning/instruments?limit=5")
        assert cat.status_code == 200
        items = cat.json()["items"]
        assert len(items) >= 1
        sym = items[0]["symbol"]

        # Invalid weight sum != 100 must return 400
        bad = c.post(
            "/api/v1/sip-planning/plans",
            headers=headers,
            json={
                "name": "Invalid Plan",
                "allocations": [{"symbol": sym, "weight_pct": 50.0}],
            },
        )
        assert bad.status_code == 400

        # Valid save
        good = c.post(
            "/api/v1/sip-planning/plans",
            headers=headers,
            json={
                "name": "Verified Core SIP",
                "planning_mode": "hybrid",
                "base_currency": "USD",
                "monthly_sip_amount": 500.0,
                "lumpsum_amount": 2000.0,
                "annual_step_up_pct": 10.0,
                "horizon_years": 10.0,
                "expected_return_pct": 10.0,
                "allocations": [{"symbol": sym, "weight_pct": 100.0}],
            },
        )
        assert good.status_code == 200
        plan_id = good.json()["id"]

        listed = c.get("/api/v1/sip-planning/plans", headers=headers)
        assert listed.status_code == 200
        assert any(p["id"] == plan_id for p in listed.json())

        deleted = c.delete(f"/api/v1/sip-planning/plans/{plan_id}", headers=headers)
        assert deleted.status_code == 200
