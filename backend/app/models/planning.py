from datetime import datetime, timezone
from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class FinancialProfile(Base):
    __tablename__ = "financial_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    base_currency: Mapped[str] = mapped_column(String(8), default="USD", nullable=False)
    monthly_income: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    monthly_expenses: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    monthly_investable_surplus: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    emergency_fund_months: Mapped[float] = mapped_column(Float, default=6.0, nullable=False)
    existing_corpus: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    income_stability: Mapped[str] = mapped_column(String(24), default="stable", nullable=False)
    investment_experience: Mapped[str] = mapped_column(String(24), default="intermediate", nullable=False)
    country: Mapped[str] = mapped_column(String(64), default="United States", nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class FinancialGoal(Base):
    __tablename__ = "financial_goals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    goal_type: Mapped[str] = mapped_column(String(40), default="wealth_creation", nullable=False)
    target_amount: Mapped[float] = mapped_column(Float, nullable=False)
    currency: Mapped[str] = mapped_column(String(8), default="USD", nullable=False)
    horizon_years: Mapped[float] = mapped_column(Float, nullable=False)
    inflation_rate_pct: Mapped[float] = mapped_column(Float, default=5.0, nullable=False)
    priority: Mapped[str] = mapped_column(String(16), default="high", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class RiskAssessment(Base):
    __tablename__ = "risk_assessments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    model_version: Mapped[str] = mapped_column(String(24), default="risk_v1.0", nullable=False)
    horizon_years: Mapped[float] = mapped_column(Float, nullable=False)
    risk_tolerance_score: Mapped[int] = mapped_column(Integer, nullable=False)
    risk_capacity_score: Mapped[int] = mapped_column(Integer, nullable=False)
    composite_score: Mapped[float] = mapped_column(Float, nullable=False)
    risk_profile: Mapped[str] = mapped_column(String(32), nullable=False)
    questionnaire_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    recommended_allocation_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    constraints_notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class InvestmentPlan(Base):
    __tablename__ = "investment_plans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    goal_id: Mapped[int | None] = mapped_column(ForeignKey("financial_goals.id", ondelete="SET NULL"), nullable=True)
    risk_assessment_id: Mapped[int | None] = mapped_column(ForeignKey("risk_assessments.id", ondelete="SET NULL"), nullable=True)
    name: Mapped[str] = mapped_column(String(140), nullable=False)
    planning_mode: Mapped[str] = mapped_column(String(16), default="hybrid", nullable=False)  # ai_assisted | manual | hybrid
    base_currency: Mapped[str] = mapped_column(String(8), default="USD", nullable=False)
    monthly_sip_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    lumpsum_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    annual_step_up_pct: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    horizon_years: Mapped[float] = mapped_column(Float, default=10.0, nullable=False)
    expected_return_pct: Mapped[float] = mapped_column(Float, default=10.0, nullable=False)
    inflation_rate_pct: Mapped[float] = mapped_column(Float, default=5.0, nullable=False)
    expense_ratio_pct: Mapped[float] = mapped_column(Float, default=0.25, nullable=False)
    transaction_cost_pct: Mapped[float] = mapped_column(Float, default=0.05, nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="active", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    allocations: Mapped[list["PlanAllocation"]] = relationship(back_populates="plan", cascade="all, delete-orphan")
    schedules: Mapped[list["SIPSchedule"]] = relationship(back_populates="plan", cascade="all, delete-orphan")
    calculation_snapshots: Mapped[list["CalculationSnapshot"]] = relationship(back_populates="plan", cascade="all, delete-orphan")
    portfolio_snapshots: Mapped[list["PortfolioSnapshot"]] = relationship(back_populates="plan", cascade="all, delete-orphan")
    explanations: Mapped[list["AIPlanningExplanation"]] = relationship(back_populates="plan", cascade="all, delete-orphan")


class PlanAllocation(Base):
    __tablename__ = "plan_allocations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    plan_id: Mapped[int] = mapped_column(ForeignKey("investment_plans.id", ondelete="CASCADE"), index=True, nullable=False)
    instrument_id: Mapped[int | None] = mapped_column(ForeignKey("instruments.id", ondelete="SET NULL"), nullable=True)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    asset_class_code: Mapped[str] = mapped_column(String(32), nullable=False)
    weight_pct: Mapped[float] = mapped_column(Float, nullable=False)
    expense_ratio_pct: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    currency: Mapped[str] = mapped_column(String(8), default="USD", nullable=False)
    rationale: Mapped[str] = mapped_column(String(255), default="", nullable=False)

    plan: Mapped["InvestmentPlan"] = relationship(back_populates="allocations")


class SIPSchedule(Base):
    __tablename__ = "sip_schedules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    plan_id: Mapped[int] = mapped_column(ForeignKey("investment_plans.id", ondelete="CASCADE"), index=True, nullable=False)
    frequency: Mapped[str] = mapped_column(String(16), default="monthly", nullable=False)  # monthly | weekly | quarterly
    contribution_day: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    contribution_timing: Mapped[str] = mapped_column(String(16), default="start", nullable=False)  # start | end
    amount: Mapped[float] = mapped_column(Float, nullable=False)
    annual_step_up_pct: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    next_run_date: Mapped[str] = mapped_column(String(16), default="", nullable=False)

    plan: Mapped["InvestmentPlan"] = relationship(back_populates="schedules")


class PortfolioSnapshot(Base):
    __tablename__ = "portfolio_snapshots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    plan_id: Mapped[int] = mapped_column(ForeignKey("investment_plans.id", ondelete="CASCADE"), index=True, nullable=False)
    invested_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    current_value: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    xirr_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    volatility_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    max_drawdown_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    sharpe_ratio: Mapped[float | None] = mapped_column(Float, nullable=True)
    analytics_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    plan: Mapped["InvestmentPlan"] = relationship(back_populates="portfolio_snapshots")


class CalculationSnapshot(Base):
    __tablename__ = "calculation_snapshots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    plan_id: Mapped[int] = mapped_column(ForeignKey("investment_plans.id", ondelete="CASCADE"), index=True, nullable=False)
    engine_version: Mapped[str] = mapped_column(String(24), default="sip_calc_v1.0", nullable=False)
    inputs_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    outputs_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    plan: Mapped["InvestmentPlan"] = relationship(back_populates="calculation_snapshots")


class PlanningAssumption(Base):
    __tablename__ = "planning_assumptions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    version: Mapped[str] = mapped_column(String(24), default="assump_v1.0", nullable=False)
    asset_class_code: Mapped[str] = mapped_column(String(32), nullable=False)
    expected_return_pct: Mapped[float] = mapped_column(Float, nullable=False)
    expected_volatility_pct: Mapped[float] = mapped_column(Float, nullable=False)
    default_expense_ratio_pct: Mapped[float] = mapped_column(Float, default=0.2, nullable=False)
    notes: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class AIPlanningExplanation(Base):
    __tablename__ = "ai_planning_explanations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    plan_id: Mapped[int] = mapped_column(ForeignKey("investment_plans.id", ondelete="CASCADE"), index=True, nullable=False)
    mode: Mapped[str] = mapped_column(String(16), default="beginner", nullable=False)
    summary_text: Mapped[str] = mapped_column(Text, nullable=False)
    provenance_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    plan: Mapped["InvestmentPlan"] = relationship(back_populates="explanations")
