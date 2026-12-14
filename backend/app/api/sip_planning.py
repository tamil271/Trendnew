from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.engines.risk_allocation import analyze_portfolio_allocations, evaluate_risk_profile
from app.engines.sip_calculator import (
    SIP_ENGINE_VERSION,
    calculate_required_sip,
    calculate_sip_projection,
    calculate_xirr,
)
from app.models import (
    AIPlanningExplanation,
    AssetClass,
    CalculationSnapshot,
    Exchange,
    FinancialGoal,
    FinancialProfile,
    Instrument,
    InvestmentPlan,
    PlanAllocation,
    PortfolioSnapshot,
    RiskAssessment,
    SIPSchedule,
    User,
)
from app.providers.market_data import market_data_router

router = APIRouter(prefix="/sip-planning", tags=["Global Smart SIP & Portfolio Intelligence"])


class SipCalculateRequest(BaseModel):
    monthly_sip: float = Field(ge=0.0, default=500.0)
    lumpsum: float = Field(ge=0.0, default=0.0)
    horizon_years: float = Field(gt=0.0, le=60.0, default=10.0)
    annual_return_pct: float = Field(ge=-20.0, le=50.0, default=10.0)
    annual_step_up_pct: float = Field(ge=0.0, le=50.0, default=0.0)
    inflation_rate_pct: float = Field(ge=0.0, le=30.0, default=5.0)
    expense_ratio_pct: float = Field(ge=0.0, le=5.0, default=0.2)
    transaction_cost_pct: float = Field(ge=0.0, le=5.0, default=0.05)
    contribution_timing: str = Field(default="start", pattern="^(start|end)$")
    currency: str = Field(default="USD", min_length=3, max_length=8)


class GoalRequiredSipRequest(BaseModel):
    target_amount: float = Field(gt=0.0)
    horizon_years: float = Field(gt=0.0, le=60.0)
    annual_return_pct: float = Field(ge=0.5, le=50.0, default=10.0)
    annual_step_up_pct: float = Field(ge=0.0, le=50.0, default=0.0)
    lumpsum: float = Field(ge=0.0, default=0.0)
    inflation_rate_pct: float = Field(ge=0.0, le=30.0, default=5.0)
    adjust_target_for_inflation: bool = True
    expense_ratio_pct: float = Field(ge=0.0, le=5.0, default=0.2)
    transaction_cost_pct: float = Field(ge=0.0, le=5.0, default=0.05)


class CashflowItem(BaseModel):
    tx_date: date
    amount: float  # negative = outflow/investment, positive = inflow/current value


class XirrRequest(BaseModel):
    cashflows: list[CashflowItem] = Field(min_length=2)


class RiskAssessmentRequest(BaseModel):
    horizon_years: float = Field(gt=0.0, le=60.0, default=10.0)
    risk_tolerance_score: int = Field(ge=1, le=10, default=6)
    income_stability: str = Field(default="stable", pattern="^(stable|moderate|variable)$")
    emergency_fund_months: float = Field(ge=0.0, le=120.0, default=6.0)
    liquidity_need: str = Field(default="low", pattern="^(low|medium|high)$")
    investment_experience: str = Field(default="intermediate", pattern="^(beginner|intermediate|advanced)$")


class AllocationItemInput(BaseModel):
    symbol: str = Field(min_length=1, max_length=32)
    asset_class_code: str | None = None
    weight_pct: float = Field(gt=0.0, le=100.0)
    expense_ratio_pct: float | None = Field(default=None, ge=0.0, le=5.0)
    currency: str | None = None
    rationale: str = ""


class PortfolioAnalyzeRequest(BaseModel):
    base_currency: str = Field(default="USD", min_length=3, max_length=8)
    allocations: list[AllocationItemInput] = Field(min_length=1)


class FinancialProfileUpsert(BaseModel):
    base_currency: str = Field(default="USD", min_length=3, max_length=8)
    monthly_income: float = Field(ge=0.0, default=0.0)
    monthly_expenses: float = Field(ge=0.0, default=0.0)
    monthly_investable_surplus: float = Field(ge=0.0, default=0.0)
    emergency_fund_months: float = Field(ge=0.0, default=6.0)
    existing_corpus: float = Field(ge=0.0, default=0.0)
    income_stability: str = Field(default="stable", pattern="^(stable|moderate|variable)$")
    investment_experience: str = Field(default="intermediate", pattern="^(beginner|intermediate|advanced)$")
    country: str = Field(default="United States", max_length=64)


class GoalCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    goal_type: str = Field(default="wealth_creation", max_length=40)
    target_amount: float = Field(gt=0.0)
    currency: str = Field(default="USD", min_length=3, max_length=8)
    horizon_years: float = Field(gt=0.0, le=60.0)
    inflation_rate_pct: float = Field(ge=0.0, le=30.0, default=5.0)
    priority: str = Field(default="high", pattern="^(high|medium|low)$")


class SavePlanRequest(BaseModel):
    name: str = Field(min_length=1, max_length=140)
    planning_mode: str = Field(default="hybrid", pattern="^(ai_assisted|manual|hybrid)$")
    goal_id: int | None = None
    risk_assessment_id: int | None = None
    base_currency: str = Field(default="USD", min_length=3, max_length=8)
    monthly_sip_amount: float = Field(ge=0.0, default=500.0)
    lumpsum_amount: float = Field(ge=0.0, default=0.0)
    annual_step_up_pct: float = Field(ge=0.0, le=50.0, default=0.0)
    horizon_years: float = Field(gt=0.0, le=60.0, default=10.0)
    expected_return_pct: float = Field(ge=-20.0, le=50.0, default=10.0)
    inflation_rate_pct: float = Field(ge=0.0, le=30.0, default=5.0)
    expense_ratio_pct: float = Field(ge=0.0, le=5.0, default=0.2)
    transaction_cost_pct: float = Field(ge=0.0, le=5.0, default=0.05)
    contribution_timing: str = Field(default="start", pattern="^(start|end)$")
    frequency: str = Field(default="monthly", pattern="^(monthly|weekly|quarterly)$")
    contribution_day: int = Field(ge=1, le=28, default=1)
    allocations: list[AllocationItemInput] = Field(min_length=1)
    mode: str = Field(default="beginner", pattern="^(beginner|pro)$")


class ExplainPlanRequest(BaseModel):
    mode: str = Field(default="beginner", pattern="^(beginner|pro)$")
    risk_profile: str = "Balanced"
    base_currency: str = "USD"
    projection: dict[str, Any]
    portfolio_analysis: dict[str, Any] | None = None


def _suggest_catalog_instruments(db: Session, allocation_map: dict[str, float]) -> list[dict[str, Any]]:
    """Dynamically pick active instruments from TrendNew's Asset Master for each target asset class."""
    suggestions: list[dict[str, Any]] = []
    for ac_code, weight in allocation_map.items():
        if weight <= 0:
            continue
        inst = (
            db.query(Instrument)
            .join(AssetClass)
            .filter(
                AssetClass.code == ac_code,
                Instrument.is_active.is_(True),
                Instrument.asset_status == "Active",
            )
            .order_by(Instrument.id.asc())
            .first()
        )
        if inst:
            suggestions.append({
                "symbol": inst.symbol,
                "name": inst.name,
                "asset_class_code": ac_code,
                "weight_pct": round(weight, 2),
                "currency": inst.quote_currency,
                "data_provider": inst.data_provider,
                "rationale": f"Selected from verified TrendNew catalogue ({ac_code})",
            })
    return suggestions


def _build_grounded_explanation(
    mode: str,
    risk_profile: str,
    base_currency: str,
    projection: dict[str, Any],
    portfolio_analysis: dict[str, Any] | None,
) -> tuple[str, dict[str, Any]]:
    summary = projection.get("summary", {})
    inputs = projection.get("inputs", {})
    inv = summary.get("total_invested", 0)
    fv = summary.get("projected_value", 0)
    real_fv = summary.get("inflation_adjusted_corpus", 0)
    fee_drag = summary.get("total_fee_drag", 0)

    parts: list[str] = []
    if mode == "beginner":
        parts.append(
            f"Under your {risk_profile} plan, investing {inputs.get('monthly_sip', 0)} {base_currency}/month "
            f"(with {inputs.get('annual_step_up_pct', 0)}% annual step-up) over {inputs.get('horizon_years', 0)} years "
            f"projects a total contribution of {inv:,.2f} {base_currency} and a modeled corpus of {fv:,.2f} {base_currency} "
            f"({real_fv:,.2f} {base_currency} in today's purchasing power after {inputs.get('inflation_rate_pct', 0)}% inflation)."
        )
        parts.append(
            f"Estimated fee and transaction drag is {fee_drag:,.2f} {base_currency}. "
            "All projections are deterministic math based on your chosen return assumption and are not guaranteed returns."
        )
    else:
        parts.append(
            f"[{risk_profile}] Horizon={inputs.get('horizon_years')}y | Nominal={inputs.get('annual_return_pct')}% | "
            f"Net Real={summary.get('effective_real_return_pct')}% | Invested={inv:,.2f} {base_currency} | "
            f"Projected={fv:,.2f} {base_currency} | Real Corpus={real_fv:,.2f} {base_currency} | Fee Drag={fee_drag:,.2f}."
        )

    provenance: dict[str, Any] = {"engine_version": projection.get("engine_version", SIP_ENGINE_VERSION)}
    if portfolio_analysis:
        hm = portfolio_analysis.get("historical_metrics", {})
        if hm.get("available"):
            parts.append(
                f"Historical blended metrics ({hm.get('coverage_weight_pct')}% weight covered over {hm.get('bars_used')} daily bars): "
                f"Volatility {hm.get('annualized_volatility_pct')}%, Max Drawdown {hm.get('max_drawdown_pct')}%, Sharpe {hm.get('sharpe_ratio')}."
            )
        else:
            parts.append("Historical portfolio risk metrics are currently marked Unavailable for holdings lacking candle history.")
        if portfolio_analysis.get("warnings"):
            parts.append("Constraint alerts: " + "; ".join(portfolio_analysis["warnings"]))
        provenance["instruments"] = portfolio_analysis.get("provenance", [])

    return " ".join(parts), provenance


@router.get("/instruments")
def search_planning_instruments(
    q: str = Query(default="", max_length=64),
    asset_class: str = Query(default="", max_length=32),
    limit: int = Query(default=30, ge=1, le=100),
    db: Session = Depends(get_db),
):
    query = (
        db.query(Instrument)
        .join(AssetClass)
        .join(Exchange)
        .filter(Instrument.is_active.is_(True))
    )
    if asset_class:
        query = query.filter(AssetClass.code == asset_class)
    if q.strip():
        like = f"%{q.strip()}%"
        query = query.filter(
            (Instrument.symbol.ilike(like))
            | (Instrument.name.ilike(like))
            | (Instrument.isin.ilike(like))
        )
    rows = query.order_by(Instrument.symbol.asc()).limit(limit).all()
    return {
        "count": len(rows),
        "items": [
            {
                "id": r.id,
                "symbol": r.symbol,
                "name": r.name,
                "asset_class": r.asset_class.code if r.asset_class else "equities",
                "exchange": r.exchange.code if r.exchange else "",
                "currency": r.quote_currency,
                "country": r.country,
                "sector": r.sector,
                "expense_ratio_pct": (r.metadata_json or {}).get("expense_ratio"),
                "data_provider": r.data_provider,
                "asset_status": r.asset_status,
            }
            for r in rows
        ],
    }


@router.post("/calculate")
def calculate_sip(payload: SipCalculateRequest):
    return calculate_sip_projection(
        monthly_sip=payload.monthly_sip,
        lumpsum=payload.lumpsum,
        horizon_years=payload.horizon_years,
        annual_return_pct=payload.annual_return_pct,
        annual_step_up_pct=payload.annual_step_up_pct,
        inflation_rate_pct=payload.inflation_rate_pct,
        expense_ratio_pct=payload.expense_ratio_pct,
        transaction_cost_pct=payload.transaction_cost_pct,
        contribution_timing=payload.contribution_timing,
        currency=payload.currency.upper(),
    )


@router.post("/goal-required-sip")
def goal_required_sip(payload: GoalRequiredSipRequest):
    return calculate_required_sip(
        target_amount=payload.target_amount,
        horizon_years=payload.horizon_years,
        annual_return_pct=payload.annual_return_pct,
        annual_step_up_pct=payload.annual_step_up_pct,
        lumpsum=payload.lumpsum,
        inflation_rate_pct=payload.inflation_rate_pct,
        adjust_target_for_inflation=payload.adjust_target_for_inflation,
        expense_ratio_pct=payload.expense_ratio_pct,
        transaction_cost_pct=payload.transaction_cost_pct,
    )


@router.post("/xirr")
def compute_xirr_endpoint(payload: XirrRequest):
    cfs = [(c.tx_date, c.amount) for c in payload.cashflows]
    xirr = calculate_xirr(cfs)
    return {
        "engine_version": SIP_ENGINE_VERSION,
        "xirr_pct": xirr,
        "available": xirr is not None,
    }


@router.post("/risk-assessment/preview")
def preview_risk_assessment(payload: RiskAssessmentRequest, db: Session = Depends(get_db)):
    res = evaluate_risk_profile(
        horizon_years=payload.horizon_years,
        risk_tolerance_score=payload.risk_tolerance_score,
        income_stability=payload.income_stability,
        emergency_fund_months=payload.emergency_fund_months,
        liquidity_need=payload.liquidity_need,
        investment_experience=payload.investment_experience,
    )
    res["suggested_instruments"] = _suggest_catalog_instruments(db, res["recommended_allocation"])
    return res


@router.post("/portfolio/analyze")
async def analyze_portfolio_endpoint(payload: PortfolioAnalyzeRequest, db: Session = Depends(get_db)):
    allocs = [a.model_dump() for a in payload.allocations]
    return await analyze_portfolio_allocations(
        db=db,
        market_data_router=market_data_router,
        allocations=allocs,
        base_currency=payload.base_currency.upper(),
    )


@router.post("/explain")
def explain_plan_endpoint(payload: ExplainPlanRequest):
    summary_text, provenance = _build_grounded_explanation(
        mode=payload.mode,
        risk_profile=payload.risk_profile,
        base_currency=payload.base_currency,
        projection=payload.projection,
        portfolio_analysis=payload.portfolio_analysis,
    )
    return {
        "mode": payload.mode,
        "summary_text": summary_text,
        "provenance": provenance,
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }


# ---------- AUTHENTICATED USER PLANNING PERSISTENCE ----------
@router.get("/profile")
def get_financial_profile(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    prof = db.query(FinancialProfile).filter(FinancialProfile.user_id == user.id).first()
    if not prof:
        return {"exists": False, "profile": None}
    return {
        "exists": True,
        "profile": {
            "id": prof.id,
            "base_currency": prof.base_currency,
            "monthly_income": prof.monthly_income,
            "monthly_expenses": prof.monthly_expenses,
            "monthly_investable_surplus": prof.monthly_investable_surplus,
            "emergency_fund_months": prof.emergency_fund_months,
            "existing_corpus": prof.existing_corpus,
            "income_stability": prof.income_stability,
            "investment_experience": prof.investment_experience,
            "country": prof.country,
        },
    }


@router.put("/profile")
def upsert_financial_profile(
    payload: FinancialProfileUpsert,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    prof = db.query(FinancialProfile).filter(FinancialProfile.user_id == user.id).first()
    if not prof:
        prof = FinancialProfile(user_id=user.id)
        db.add(prof)
    for k, v in payload.model_dump().items():
        setattr(prof, k, v)
    db.commit()
    db.refresh(prof)
    return {"status": "saved", "id": prof.id}


@router.get("/goals")
def list_financial_goals(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    goals = (
        db.query(FinancialGoal)
        .filter(FinancialGoal.user_id == user.id)
        .order_by(FinancialGoal.created_at.desc())
        .all()
    )
    return [
        {
            "id": g.id,
            "name": g.name,
            "goal_type": g.goal_type,
            "target_amount": g.target_amount,
            "currency": g.currency,
            "horizon_years": g.horizon_years,
            "inflation_rate_pct": g.inflation_rate_pct,
            "priority": g.priority,
        }
        for g in goals
    ]


@router.post("/goals")
def create_financial_goal(
    payload: GoalCreateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    goal = FinancialGoal(user_id=user.id, **payload.model_dump())
    db.add(goal)
    db.commit()
    db.refresh(goal)
    return {"id": goal.id, "name": goal.name}


@router.post("/risk-assessment")
def save_risk_assessment(
    payload: RiskAssessmentRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    res = evaluate_risk_profile(
        horizon_years=payload.horizon_years,
        risk_tolerance_score=payload.risk_tolerance_score,
        income_stability=payload.income_stability,
        emergency_fund_months=payload.emergency_fund_months,
        liquidity_need=payload.liquidity_need,
        investment_experience=payload.investment_experience,
    )
    rec = RiskAssessment(
        user_id=user.id,
        model_version=res["model_version"],
        horizon_years=payload.horizon_years,
        risk_tolerance_score=res["risk_tolerance_score"],
        risk_capacity_score=res["risk_capacity_score"],
        composite_score=res["composite_score"],
        risk_profile=res["risk_profile"],
        questionnaire_json=payload.model_dump(),
        recommended_allocation_json=res["recommended_allocation"],
        constraints_notes="; ".join(res["constraints_applied"]),
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    res["id"] = rec.id
    res["suggested_instruments"] = _suggest_catalog_instruments(db, res["recommended_allocation"])
    return res


@router.get("/plans")
def list_investment_plans(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    plans = (
        db.query(InvestmentPlan)
        .filter(InvestmentPlan.user_id == user.id)
        .order_by(InvestmentPlan.created_at.desc())
        .all()
    )
    out = []
    for p in plans:
        latest_calc = (
            db.query(CalculationSnapshot)
            .filter(CalculationSnapshot.plan_id == p.id)
            .order_by(CalculationSnapshot.created_at.desc())
            .first()
        )
        latest_expl = (
            db.query(AIPlanningExplanation)
            .filter(AIPlanningExplanation.plan_id == p.id)
            .order_by(AIPlanningExplanation.created_at.desc())
            .first()
        )
        out.append({
            "id": p.id,
            "name": p.name,
            "planning_mode": p.planning_mode,
            "base_currency": p.base_currency,
            "monthly_sip_amount": p.monthly_sip_amount,
            "lumpsum_amount": p.lumpsum_amount,
            "annual_step_up_pct": p.annual_step_up_pct,
            "horizon_years": p.horizon_years,
            "expected_return_pct": p.expected_return_pct,
            "inflation_rate_pct": p.inflation_rate_pct,
            "status": p.status,
            "created_at": p.created_at.isoformat(),
            "allocations": [
                {
                    "symbol": a.symbol,
                    "asset_class_code": a.asset_class_code,
                    "weight_pct": a.weight_pct,
                    "expense_ratio_pct": a.expense_ratio_pct,
                    "currency": a.currency,
                }
                for a in p.allocations
            ],
            "latest_summary": latest_calc.outputs_json.get("summary") if latest_calc else None,
            "ai_explanation": latest_expl.summary_text if latest_expl else None,
        })
    return out


@router.post("/plans")
async def save_investment_plan(
    payload: SavePlanRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    alloc_dicts = [a.model_dump() for a in payload.allocations]
    analysis = await analyze_portfolio_allocations(
        db=db,
        market_data_router=market_data_router,
        allocations=alloc_dicts,
        base_currency=payload.base_currency.upper(),
    )
    if not analysis["is_valid_allocation"]:
        raise HTTPException(
            status_code=400,
            detail=f"Allocation weights must sum to 100% (currently {analysis['total_weight_pct']}%).",
        )

    projection = calculate_sip_projection(
        monthly_sip=payload.monthly_sip_amount,
        lumpsum=payload.lumpsum_amount,
        horizon_years=payload.horizon_years,
        annual_return_pct=payload.expected_return_pct,
        annual_step_up_pct=payload.annual_step_up_pct,
        inflation_rate_pct=payload.inflation_rate_pct,
        expense_ratio_pct=payload.expense_ratio_pct,
        transaction_cost_pct=payload.transaction_cost_pct,
        contribution_timing=payload.contribution_timing,
        currency=payload.base_currency.upper(),
    )

    plan = InvestmentPlan(
        user_id=user.id,
        goal_id=payload.goal_id,
        risk_assessment_id=payload.risk_assessment_id,
        name=payload.name,
        planning_mode=payload.planning_mode,
        base_currency=payload.base_currency.upper(),
        monthly_sip_amount=payload.monthly_sip_amount,
        lumpsum_amount=payload.lumpsum_amount,
        annual_step_up_pct=payload.annual_step_up_pct,
        horizon_years=payload.horizon_years,
        expected_return_pct=payload.expected_return_pct,
        inflation_rate_pct=payload.inflation_rate_pct,
        expense_ratio_pct=payload.expense_ratio_pct,
        transaction_cost_pct=payload.transaction_cost_pct,
    )
    db.add(plan)
    db.flush()

    for item in payload.allocations:
        sym = item.symbol.upper().strip()
        inst = db.query(Instrument).filter(Instrument.symbol == sym).first()
        ac_code = item.asset_class_code or (inst.asset_class.code if inst and inst.asset_class else "equities")
        db.add(
            PlanAllocation(
                plan_id=plan.id,
                instrument_id=inst.id if inst else None,
                symbol=sym,
                asset_class_code=ac_code,
                weight_pct=item.weight_pct,
                expense_ratio_pct=item.expense_ratio_pct or 0.0,
                currency=(item.currency or (inst.quote_currency if inst else payload.base_currency)).upper(),
                rationale=item.rationale,
            )
        )

    db.add(
        SIPSchedule(
            plan_id=plan.id,
            frequency=payload.frequency,
            contribution_day=payload.contribution_day,
            contribution_timing=payload.contribution_timing,
            amount=payload.monthly_sip_amount,
            annual_step_up_pct=payload.annual_step_up_pct,
            is_active=True,
        )
    )
    db.add(
        CalculationSnapshot(
            plan_id=plan.id,
            engine_version=SIP_ENGINE_VERSION,
            inputs_json=projection["inputs"],
            outputs_json=projection,
        )
    )
    hm = analysis.get("historical_metrics", {})
    db.add(
        PortfolioSnapshot(
            plan_id=plan.id,
            invested_amount=payload.lumpsum_amount + payload.monthly_sip_amount,
            current_value=payload.lumpsum_amount + payload.monthly_sip_amount,
            volatility_pct=hm.get("annualized_volatility_pct") if hm.get("available") else None,
            max_drawdown_pct=hm.get("max_drawdown_pct") if hm.get("available") else None,
            sharpe_ratio=hm.get("sharpe_ratio") if hm.get("available") else None,
            analytics_json=analysis,
        )
    )

    expl_text, provenance = _build_grounded_explanation(
        mode=payload.mode,
        risk_profile="Custom" if payload.planning_mode == "manual" else "Risk-Matched",
        base_currency=payload.base_currency.upper(),
        projection=projection,
        portfolio_analysis=analysis,
    )
    db.add(
        AIPlanningExplanation(
            plan_id=plan.id,
            mode=payload.mode,
            summary_text=expl_text,
            provenance_json=provenance,
        )
    )

    db.commit()
    db.refresh(plan)
    return {
        "id": plan.id,
        "name": plan.name,
        "projection": projection,
        "portfolio_analysis": analysis,
        "ai_explanation": expl_text,
    }


@router.delete("/plans/{plan_id}")
def delete_investment_plan(
    plan_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    plan = (
        db.query(InvestmentPlan)
        .filter(InvestmentPlan.id == plan_id, InvestmentPlan.user_id == user.id)
        .first()
    )
    if not plan:
        raise HTTPException(status_code=404, detail="Investment plan not found")
    db.delete(plan)
    db.commit()
    return {"status": "deleted", "id": plan_id}
