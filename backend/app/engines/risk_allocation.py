from __future__ import annotations

from typing import Any
from sqlalchemy.orm import Session

from app.engines.indicators import compute_risk_metrics
from app.models import Instrument

RISK_MODEL_VERSION = "risk_v1.0"

# Documented baseline asset-class allocation templates per risk tier
ALLOCATION_TEMPLATES: dict[str, dict[str, float]] = {
    "Conservative": {"bonds": 55.0, "etfs": 25.0, "commodities": 10.0, "equities": 10.0},
    "Moderately Conservative": {"bonds": 40.0, "etfs": 35.0, "equities": 15.0, "commodities": 10.0},
    "Balanced": {"etfs": 40.0, "equities": 25.0, "bonds": 25.0, "commodities": 10.0},
    "Growth": {"etfs": 45.0, "equities": 35.0, "bonds": 10.0, "commodities": 5.0, "crypto": 5.0},
    "Aggressive Growth": {"equities": 45.0, "etfs": 35.0, "commodities": 5.0, "bonds": 5.0, "crypto": 10.0},
}

ASSET_CLASS_RETURN_ASSUMPTIONS: dict[str, tuple[float, float, float]] = {
    # asset_class_code: (expected_annual_return_pct, expected_vol_pct, default_expense_ratio_pct)
    "equities": (11.0, 18.0, 0.05),
    "etfs": (9.5, 14.5, 0.15),
    "mutual_funds": (9.0, 14.0, 0.65),
    "bonds": (5.0, 6.0, 0.10),
    "commodities": (6.5, 13.0, 0.25),
    "crypto": (14.0, 55.0, 0.20),
    "forex": (3.0, 9.0, 0.10),
    "indices": (9.5, 14.5, 0.10),
}


def evaluate_risk_profile(
    horizon_years: float,
    risk_tolerance_score: int,
    income_stability: str = "stable",
    emergency_fund_months: float = 6.0,
    liquidity_need: str = "low",
    investment_experience: str = "intermediate",
) -> dict[str, Any]:
    """Deterministic, versioned risk scoring & allocation recommendation engine."""
    tol = max(1, min(10, int(risk_tolerance_score)))

    # Compute Risk Capacity (1-10) from horizon, emergency fund, income stability, liquidity
    cap = 5.0
    if horizon_years >= 10:
        cap += 2.5
    elif horizon_years >= 5:
        cap += 1.0
    elif horizon_years < 3:
        cap -= 2.5

    if emergency_fund_months >= 6:
        cap += 1.5
    elif emergency_fund_months < 3:
        cap -= 2.5

    if income_stability == "stable":
        cap += 1.0
    elif income_stability == "variable":
        cap -= 1.0

    if liquidity_need == "high":
        cap -= 1.5

    if investment_experience == "advanced":
        cap += 0.5
    elif investment_experience == "beginner":
        cap -= 0.5

    capacity_score = int(round(max(1.0, min(10.0, cap))))
    # Capacity acts as a risk guardrail: blend 55% capacity + 45% tolerance
    composite = round(0.55 * capacity_score + 0.45 * tol, 2)

    if composite <= 2.8:
        profile = "Conservative"
    elif composite <= 4.5:
        profile = "Moderately Conservative"
    elif composite <= 6.4:
        profile = "Balanced"
    elif composite <= 8.2:
        profile = "Growth"
    else:
        profile = "Aggressive Growth"

    constraints: list[str] = []
    rec = dict(ALLOCATION_TEMPLATES[profile])

    if emergency_fund_months < 3 and "crypto" in rec:
        moved = rec.pop("crypto", 0.0)
        rec["bonds"] = rec.get("bonds", 0.0) + moved
        constraints.append("Crypto capped at 0% because emergency savings are below 3 months of expenses.")

    if horizon_years < 3 and rec.get("equities", 0.0) > 20.0:
        excess = rec["equities"] - 20.0
        rec["equities"] = 20.0
        rec["bonds"] = rec.get("bonds", 0.0) + excess
        constraints.append("Direct equity allocation capped at 20% for horizons under 3 years.")

    tiers = list(ALLOCATION_TEMPLATES.keys())
    idx = tiers.index(profile)
    defensive_tier = tiers[max(0, idx - 1)]
    growth_tier = tiers[min(len(tiers) - 1, idx + 1)]

    expected_return = sum(
        (w / 100.0) * ASSET_CLASS_RETURN_ASSUMPTIONS.get(ac, (8.0, 15.0, 0.2))[0]
        for ac, w in rec.items()
    )

    return {
        "model_version": RISK_MODEL_VERSION,
        "risk_tolerance_score": tol,
        "risk_capacity_score": capacity_score,
        "composite_score": composite,
        "risk_profile": profile,
        "estimated_portfolio_return_pct": round(expected_return, 2),
        "recommended_allocation": rec,
        "alternatives": {
            "defensive": {"label": defensive_tier, "allocation": ALLOCATION_TEMPLATES[defensive_tier]},
            "recommended": {"label": profile, "allocation": rec},
            "growth": {"label": growth_tier, "allocation": ALLOCATION_TEMPLATES[growth_tier]},
        },
        "constraints_applied": constraints,
    }


async def analyze_portfolio_allocations(
    db: Session,
    market_data_router: Any,
    allocations: list[dict[str, Any]],
    base_currency: str = "USD",
) -> dict[str, Any]:
    """Validate weights, concentration, overlap, fees, exposures, and real historical performance."""
    total_weight = round(sum(float(a.get("weight_pct", 0.0)) for a in allocations), 2)
    warnings: list[str] = []

    if abs(total_weight - 100.0) > 0.5:
        warnings.append(f"Allocation weights sum to {total_weight}% instead of 100%.")

    by_asset_class: dict[str, float] = {}
    by_sector: dict[str, float] = {}
    by_country: dict[str, float] = {}
    by_currency: dict[str, float] = {}
    seen_symbols: dict[str, float] = {}

    weighted_expense = 0.0
    weighted_expected_return = 0.0
    instrument_details: list[dict[str, Any]] = []
    hist_series_map: dict[str, list[float]] = {}
    provenance_list: list[dict[str, Any]] = []

    for item in allocations:
        sym = str(item.get("symbol", "")).upper().strip()
        weight = float(item.get("weight_pct", 0.0))
        if not sym or weight <= 0:
            continue

        if sym in seen_symbols:
            warnings.append(f"Duplicate symbol {sym} detected in portfolio allocations.")
        seen_symbols[sym] = seen_symbols.get(sym, 0.0) + weight

        if weight > 35.0:
            warnings.append(f"High single-instrument concentration: {sym} is {weight:.1f}% (>35%).")

        inst = db.query(Instrument).filter(Instrument.symbol == sym).first()
        ac_code = item.get("asset_class_code") or (inst.asset_class.code if inst and inst.asset_class else "equities")
        sector = (inst.sector if inst and inst.sector else ac_code.title())
        country = (inst.country if inst and inst.country else "Global")
        currency = item.get("currency") or (inst.quote_currency if inst else base_currency)
        meta = (inst.metadata_json or {}) if inst else {}
        expense = float(item.get("expense_ratio_pct") if item.get("expense_ratio_pct") is not None else meta.get("expense_ratio", ASSET_CLASS_RETURN_ASSUMPTIONS.get(ac_code, (8.0, 15.0, 0.2))[2]))

        by_asset_class[ac_code] = round(by_asset_class.get(ac_code, 0.0) + weight, 2)
        by_sector[sector] = round(by_sector.get(sector, 0.0) + weight, 2)
        by_country[country] = round(by_country.get(country, 0.0) + weight, 2)
        by_currency[currency] = round(by_currency.get(currency, 0.0) + weight, 2)

        weighted_expense += (weight / 100.0) * expense
        weighted_expected_return += (weight / 100.0) * ASSET_CLASS_RETURN_ASSUMPTIONS.get(ac_code, (8.0, 15.0, 0.2))[0]

        quote_info: dict[str, Any] = {"available": False, "freshness_status": "UNAVAILABLE", "data_source": "unconfigured"}
        if inst:
            q = await market_data_router.get_quote(db, inst)
            quote_info = {
                "price": q.price,
                "currency": currency,
                "change_pct": q.change_pct,
                "available": q.available,
                "freshness_status": q.freshness_status,
                "data_source": q.data_source,
                "fetched_at": q.fetched_at,
                "provider_timestamp": q.provider_timestamp,
            }
            provenance_list.append({"symbol": sym, **quote_info})

            candles_res = await market_data_router.get_candles(db, inst, timeframe="1d", limit=180)
            candles = candles_res.get("candles", [])
            if len(candles) >= 20:
                hist_series_map[sym] = [float(c["close"]) for c in candles if c.get("close")]

        instrument_details.append({
            "symbol": sym,
            "name": inst.name if inst else sym,
            "instrument_id": inst.id if inst else None,
            "asset_class_code": ac_code,
            "sector": sector,
            "country": country,
            "currency": currency,
            "weight_pct": weight,
            "expense_ratio_pct": round(expense, 3),
            "quote": quote_info,
        })

    # Overlap & concentration checks
    overlap_findings: list[str] = []
    for sec, w in by_sector.items():
        if w > 45.0:
            overlap_findings.append(f"Sector concentration/overlap: {sec} accounts for {w:.1f}% of portfolio.")
    for ccy, w in by_currency.items():
        if w != 100.0 and ccy != base_currency:
            overlap_findings.append(f"FX exposure: {w:.1f}% denominated in {ccy} (plan base: {base_currency}).")

    # Compute historical blended portfolio metrics where candle data exists
    historical_metrics: dict[str, Any] = {"available": False, "reason": "Insufficient historical candles for portfolio holdings."}
    if hist_series_map:
        min_len = min(len(v) for v in hist_series_map.values())
        if min_len >= 20:
            norm_weights = {}
            covered_weight = sum(seen_symbols[s] for s in hist_series_map)
            if covered_weight > 0:
                for s in hist_series_map:
                    norm_weights[s] = seen_symbols[s] / covered_weight
                # Build synthetic rebased portfolio close series
                blended_candles: list[dict[str, Any]] = []
                for idx in range(min_len):
                    val = 0.0
                    for s, series in hist_series_map.items():
                        base_px = series[-min_len]
                        val += norm_weights[s] * (100.0 * (series[-min_len + idx] / base_px)) if base_px > 0 else 0.0
                    blended_candles.append({"close": val, "high": val, "low": val, "open": val, "volume": 0})
                rm = compute_risk_metrics(blended_candles)
                if rm.get("sufficient"):
                    historical_metrics = {
                        "available": True,
                        "coverage_weight_pct": round(covered_weight, 2),
                        "bars_used": min_len,
                        "annualized_volatility_pct": rm["hist_volatility_pct"],
                        "max_drawdown_pct": rm["max_drawdown_pct"],
                        "sharpe_ratio": rm["sharpe_ratio"],
                        "sortino_ratio": rm["sortino_ratio"],
                        "var_95_daily_pct": rm["var_95_daily_pct"],
                    }

    # Rebalancing target check (drift vs target is 0 at initial creation, ready for live tracking)
    rebalancing_notes = [
        "Set drift threshold to +/-5% per asset class for quarterly or annual SIP rebalancing."
    ]

    return {
        "total_weight_pct": total_weight,
        "is_valid_allocation": abs(total_weight - 100.0) <= 0.5,
        "weighted_expense_ratio_pct": round(weighted_expense, 3),
        "expected_annual_return_pct": round(weighted_expected_return, 2),
        "exposures": {
            "asset_class": by_asset_class,
            "sector": by_sector,
            "country": by_country,
            "currency": by_currency,
        },
        "overlap_findings": overlap_findings,
        "warnings": warnings,
        "historical_metrics": historical_metrics,
        "rebalancing_notes": rebalancing_notes,
        "instruments": instrument_details,
        "provenance": provenance_list,
    }
