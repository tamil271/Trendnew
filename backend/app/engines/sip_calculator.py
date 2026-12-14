from __future__ import annotations

from datetime import date
import math
from typing import Any

SIP_ENGINE_VERSION = "sip_calc_v1.0"


def _net_annual_rate(annual_return_pct: float, expense_ratio_pct: float) -> float:
    return (annual_return_pct - expense_ratio_pct) / 100.0


def calculate_cagr(initial_value: float, final_value: float, years: float) -> float | None:
    if initial_value <= 0 or final_value <= 0 or years <= 0:
        return None
    return round(((final_value / initial_value) ** (1.0 / years) - 1.0) * 100.0, 4)


def calculate_xirr(cashflows: list[tuple[date, float]]) -> float | None:
    """Deterministic XIRR using Newton-Raphson with bisection fallback."""
    if len(cashflows) < 2:
        return None
    amounts = [cf[1] for cf in cashflows]
    if not (any(a < 0 for a in amounts) and any(a > 0 for a in amounts)):
        return None

    sorted_cf = sorted(cashflows, key=lambda x: x[0])
    d0 = sorted_cf[0][0]
    days = [(d - d0).days / 365.0 for d, _ in sorted_cf]
    vals = [a for _, a in sorted_cf]

    def npv(rate: float) -> float:
        if rate <= -0.9999:
            return float("inf")
        return sum(v / ((1.0 + rate) ** t) for v, t in zip(vals, days))

    def d_npv(rate: float) -> float:
        if rate <= -0.9999:
            return float("inf")
        return sum(-t * v / ((1.0 + rate) ** (t + 1.0)) for v, t in zip(vals, days))

    rate = 0.1
    for _ in range(80):
        f = npv(rate)
        df = d_npv(rate)
        if abs(f) < 1e-6:
            return round(rate * 100.0, 4)
        if abs(df) < 1e-12:
            break
        next_rate = rate - f / df
        if next_rate <= -0.99 or next_rate > 10.0:
            break
        rate = next_rate

    # Bisection fallback in [-0.95, 5.0]
    lo, hi = -0.95, 5.0
    f_lo, f_hi = npv(lo), npv(hi)
    if f_lo * f_hi > 0:
        return None
    for _ in range(100):
        mid = (lo + hi) / 2.0
        f_mid = npv(mid)
        if abs(f_mid) < 1e-6 or (hi - lo) < 1e-7:
            return round(mid * 100.0, 4)
        if f_lo * f_mid <= 0:
            hi, f_hi = mid, f_mid
        else:
            lo, f_lo = mid, f_mid
    return None


def calculate_rolling_returns(closes: list[float], window_bars: int = 252) -> dict[str, Any]:
    if len(closes) <= window_bars or window_bars <= 0:
        return {"sufficient": False, "window_bars": window_bars}
    rolling: list[float] = []
    for i in range(window_bars, len(closes)):
        prev = closes[i - window_bars]
        curr = closes[i]
        if prev > 0 and curr > 0:
            ann = ((curr / prev) ** (252.0 / window_bars) - 1.0) * 100.0
            rolling.append(ann)
    if not rolling:
        return {"sufficient": False, "window_bars": window_bars}
    sorted_r = sorted(rolling)
    mid = len(sorted_r) // 2
    median = sorted_r[mid] if len(sorted_r) % 2 == 1 else (sorted_r[mid - 1] + sorted_r[mid]) / 2.0
    return {
        "sufficient": True,
        "window_bars": window_bars,
        "observations": len(rolling),
        "latest_pct": round(rolling[-1], 2),
        "min_pct": round(min(rolling), 2),
        "max_pct": round(max(rolling), 2),
        "median_pct": round(median, 2),
    }


def _simulate_monthly(
    monthly_sip: float,
    lumpsum: float,
    months: int,
    annual_return_pct: float,
    annual_step_up_pct: float,
    expense_ratio_pct: float,
    transaction_cost_pct: float,
    contribution_timing: str,
) -> tuple[float, float, float, list[dict[str, Any]]]:
    """Simulate monthly compounding and return (total_invested, final_value, total_fees, yearly_schedule)."""
    net_annual = _net_annual_rate(annual_return_pct, expense_ratio_pct)
    monthly_rate = (1.0 + net_annual) ** (1.0 / 12.0) - 1.0 if net_annual > -1.0 else -0.99

    tx_factor = max(0.0, 1.0 - transaction_cost_pct / 100.0)
    balance = lumpsum * tx_factor
    total_invested = lumpsum
    total_tx_fees = lumpsum * (transaction_cost_pct / 100.0)
    current_sip = monthly_sip
    yearly_schedule: list[dict[str, Any]] = []

    for m in range(1, months + 1):
        if m > 1 and (m - 1) % 12 == 0 and annual_step_up_pct > 0:
            current_sip *= 1.0 + annual_step_up_pct / 100.0

        net_contrib = current_sip * tx_factor
        total_tx_fees += current_sip * (transaction_cost_pct / 100.0)
        total_invested += current_sip

        if contribution_timing == "start":
            balance = (balance + net_contrib) * (1.0 + monthly_rate)
        else:
            balance = balance * (1.0 + monthly_rate) + net_contrib

        if m % 12 == 0 or m == months:
            yr = math.ceil(m / 12)
            yearly_schedule.append({
                "year": yr,
                "month": m,
                "monthly_sip": round(current_sip, 2),
                "total_invested": round(total_invested, 2),
                "projected_value": round(balance, 2),
                "wealth_gain": round(balance - total_invested, 2),
            })

    return total_invested, balance, total_tx_fees, yearly_schedule


def calculate_sip_projection(
    monthly_sip: float,
    lumpsum: float = 0.0,
    horizon_years: float = 10.0,
    annual_return_pct: float = 10.0,
    annual_step_up_pct: float = 0.0,
    inflation_rate_pct: float = 5.0,
    expense_ratio_pct: float = 0.2,
    transaction_cost_pct: float = 0.05,
    contribution_timing: str = "start",
    currency: str = "USD",
) -> dict[str, Any]:
    months = max(1, int(round(horizon_years * 12)))
    total_invested, final_val, tx_fees, schedule = _simulate_monthly(
        monthly_sip=monthly_sip,
        lumpsum=lumpsum,
        months=months,
        annual_return_pct=annual_return_pct,
        annual_step_up_pct=annual_step_up_pct,
        expense_ratio_pct=expense_ratio_pct,
        transaction_cost_pct=transaction_cost_pct,
        contribution_timing=contribution_timing,
    )

    # Gross simulation (0% expense ratio & 0% tx cost) to measure exact fee drag
    _, gross_val, _, _ = _simulate_monthly(
        monthly_sip=monthly_sip,
        lumpsum=lumpsum,
        months=months,
        annual_return_pct=annual_return_pct,
        annual_step_up_pct=annual_step_up_pct,
        expense_ratio_pct=0.0,
        transaction_cost_pct=0.0,
        contribution_timing=contribution_timing,
    )

    inf_factor = (1.0 + inflation_rate_pct / 100.0) ** horizon_years
    real_corpus = final_val / inf_factor if inf_factor > 0 else final_val

    for row in schedule:
        yr_inf = (1.0 + inflation_rate_pct / 100.0) ** row["year"]
        row["inflation_adjusted_value"] = round(row["projected_value"] / yr_inf, 2)

    scenarios = {}
    for label, delta in (("conservative", -3.0), ("base", 0.0), ("optimistic", 3.0)):
        r = max(0.5, annual_return_pct + delta)
        inv_s, fv_s, _, _ = _simulate_monthly(
            monthly_sip=monthly_sip,
            lumpsum=lumpsum,
            months=months,
            annual_return_pct=r,
            annual_step_up_pct=annual_step_up_pct,
            expense_ratio_pct=expense_ratio_pct,
            transaction_cost_pct=transaction_cost_pct,
            contribution_timing=contribution_timing,
        )
        scenarios[label] = {
            "assumed_return_pct": round(r, 2),
            "total_invested": round(inv_s, 2),
            "projected_value": round(fv_s, 2),
            "inflation_adjusted_value": round(fv_s / inf_factor, 2),
        }

    return {
        "engine_version": SIP_ENGINE_VERSION,
        "currency": currency,
        "inputs": {
            "monthly_sip": round(monthly_sip, 2),
            "lumpsum": round(lumpsum, 2),
            "horizon_years": horizon_years,
            "annual_return_pct": annual_return_pct,
            "annual_step_up_pct": annual_step_up_pct,
            "inflation_rate_pct": inflation_rate_pct,
            "expense_ratio_pct": expense_ratio_pct,
            "transaction_cost_pct": transaction_cost_pct,
            "contribution_timing": contribution_timing,
        },
        "summary": {
            "total_invested": round(total_invested, 2),
            "projected_value": round(final_val, 2),
            "wealth_gain": round(final_val - total_invested, 2),
            "inflation_adjusted_corpus": round(real_corpus, 2),
            "gross_value_before_fees": round(gross_val, 2),
            "total_fee_drag": round(max(0.0, gross_val - final_val), 2),
            "transaction_costs_paid": round(tx_fees, 2),
            "effective_real_return_pct": round(
                ((1.0 + (annual_return_pct - expense_ratio_pct) / 100.0) / (1.0 + inflation_rate_pct / 100.0) - 1.0) * 100.0,
                2,
            ),
        },
        "yearly_schedule": schedule,
        "scenarios": scenarios,
    }


def calculate_required_sip(
    target_amount: float,
    horizon_years: float,
    annual_return_pct: float = 10.0,
    annual_step_up_pct: float = 0.0,
    lumpsum: float = 0.0,
    inflation_rate_pct: float = 5.0,
    adjust_target_for_inflation: bool = True,
    expense_ratio_pct: float = 0.2,
    transaction_cost_pct: float = 0.05,
    contribution_timing: str = "start",
) -> dict[str, Any]:
    effective_target = (
        target_amount * ((1.0 + inflation_rate_pct / 100.0) ** horizon_years)
        if adjust_target_for_inflation
        else target_amount
    )
    months = max(1, int(round(horizon_years * 12)))

    # Check if lumpsum alone already reaches target
    _, lumpsum_fv, _, _ = _simulate_monthly(
        monthly_sip=0.0,
        lumpsum=lumpsum,
        months=months,
        annual_return_pct=annual_return_pct,
        annual_step_up_pct=annual_step_up_pct,
        expense_ratio_pct=expense_ratio_pct,
        transaction_cost_pct=transaction_cost_pct,
        contribution_timing=contribution_timing,
    )
    if lumpsum_fv >= effective_target:
        return {
            "engine_version": SIP_ENGINE_VERSION,
            "target_today": round(target_amount, 2),
            "inflation_adjusted_target": round(effective_target, 2),
            "required_monthly_sip": 0.0,
            "lumpsum_future_value": round(lumpsum_fv, 2),
            "surplus_from_lumpsum": round(lumpsum_fv - effective_target, 2),
        }

    lo, hi = 0.0, max(100.0, effective_target)
    for _ in range(60):
        mid = (lo + hi) / 2.0
        _, fv, _, _ = _simulate_monthly(
            monthly_sip=mid,
            lumpsum=lumpsum,
            months=months,
            annual_return_pct=annual_return_pct,
            annual_step_up_pct=annual_step_up_pct,
            expense_ratio_pct=expense_ratio_pct,
            transaction_cost_pct=transaction_cost_pct,
            contribution_timing=contribution_timing,
        )
        if fv < effective_target:
            lo = mid
        else:
            hi = mid

    return {
        "engine_version": SIP_ENGINE_VERSION,
        "target_today": round(target_amount, 2),
        "inflation_adjusted_target": round(effective_target, 2),
        "required_monthly_sip": round(hi, 2),
        "lumpsum_future_value": round(lumpsum_fv, 2),
    }
