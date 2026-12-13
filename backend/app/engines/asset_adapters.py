from datetime import datetime, timezone
from typing import Any


BEGINNER_GLOSSARY = [
    {"term": "Current Price & 52-Week Range", "meaning": "The latest traded price and where it sits between its lowest and highest price over the past year."},
    {"term": "P/E Ratio (Stocks)", "meaning": "Price divided by Earnings Per Share. Shows how much investors pay for $1 of annual company profit."},
    {"term": "Expense Ratio (ETFs & Funds)", "meaning": "The annual fee percentage charged by the fund manager, automatically deducted from fund returns."},
    {"term": "Tracking Error (ETFs)", "meaning": "How closely an ETF's returns match its target benchmark index; lower means tighter replication."},
    {"term": "Yield to Maturity & Duration (Bonds)", "meaning": "YTM is total annualized return if held to maturity. Duration measures how much a bond's price drops when interest rates rise 1%."},
    {"term": "RSI (14)", "meaning": "Momentum oscillator (0-100). Above 70 often signals overbought conditions; below 30 often signals oversold."},
    {"term": "Support & Resistance", "meaning": "Price zones where buying (support) or selling (resistance) pressure has historically paused or reversed moves."},
    {"term": "Sharpe & Sortino Ratio", "meaning": "Return earned per unit of risk. Sortino focuses specifically on downside volatility."},
    {"term": "Value at Risk (95% VaR)", "meaning": "Historical estimate of the worst daily loss expected 95% of the time under normal market conditions."},
]


def compute_bond_analytics(
    face_value: float = 1000.0,
    coupon_rate_pct: float = 4.25,
    years_to_maturity: float = 10.0,
    market_price: float = 980.0,
    coupon_freq: int = 2,
) -> dict[str, Any]:
    """Deterministic Bond YTM, Current Yield, Macaulay Duration, Modified Duration, Convexity & Rate Shocks."""
    if market_price <= 0 or years_to_maturity <= 0 or face_value <= 0:
        return {"error": "Face value, market price, and years to maturity must be positive."}

    n_periods = max(1, int(round(years_to_maturity * coupon_freq)))
    coupon_pmt = (face_value * (coupon_rate_pct / 100.0)) / coupon_freq
    annual_coupon = face_value * (coupon_rate_pct / 100.0)
    current_yield_pct = (annual_coupon / market_price) * 100.0

    def _pv(ytm_annual: float) -> float:
        r = ytm_annual / coupon_freq
        if r <= -0.99:
            return 1e12
        total = 0.0
        for t in range(1, n_periods + 1):
            total += coupon_pmt / ((1.0 + r) ** t)
        total += face_value / ((1.0 + r) ** n_periods)
        return total

    # Bisection solver for annualized YTM
    lo, hi = 0.0001, 0.50
    for _ in range(80):
        mid = (lo + hi) / 2.0
        if _pv(mid) > market_price:
            lo = mid
        else:
            hi = mid
    ytm = (lo + hi) / 2.0
    r_per = ytm / coupon_freq

    # Macaulay Duration, Modified Duration, Convexity
    pv_weighted_t = 0.0
    conv_sum = 0.0
    for t in range(1, n_periods + 1):
        cf = coupon_pmt + (face_value if t == n_periods else 0.0)
        pv_cf = cf / ((1.0 + r_per) ** t)
        t_years = t / coupon_freq
        pv_weighted_t += t_years * pv_cf
        conv_sum += pv_cf * (t * (t + 1))

    macaulay_dur = pv_weighted_t / market_price
    modified_dur = macaulay_dur / (1.0 + r_per)
    convexity = conv_sum / (market_price * ((1.0 + r_per) ** 2) * (coupon_freq ** 2))

    shocks = []
    for bps in (-200, -100, 100, 200):
        dy = bps / 10000.0
        pct_change = (-modified_dur * dy + 0.5 * convexity * (dy ** 2)) * 100.0
        est_price = market_price * (1.0 + pct_change / 100.0)
        shocks.append({
            "rate_shift_bps": bps,
            "est_price_change_pct": round(pct_change, 2),
            "estimated_price": round(est_price, 2),
        })

    return {
        "face_value": face_value,
        "market_price": round(market_price, 2),
        "coupon_rate_pct": coupon_rate_pct,
        "years_to_maturity": years_to_maturity,
        "coupon_frequency": coupon_freq,
        "current_yield_pct": round(current_yield_pct, 3),
        "yield_to_maturity_pct": round(ytm * 100.0, 3),
        "macaulay_duration_years": round(macaulay_dur, 3),
        "modified_duration_years": round(modified_dur, 3),
        "convexity": round(convexity, 2),
        "annual_coupon_income": round(annual_coupon, 2),
        "maturity_value": face_value,
        "rate_shock_scenarios": shocks,
        "explanations": {
            "rates_rise": f"If yields rise by +100 bps (+1%), this bond's price is estimated to fall by ~{modified_dur:.2f}% due to its modified duration.",
            "rates_fall": f"If yields fall by -100 bps (-1%), this bond's price is estimated to rise by ~{modified_dur:.2f}% (plus positive convexity).",
            "price_vs_yield": "Bond prices and yields move inversely: when market yields rise above the coupon rate, the bond trades at a discount below face value.",
            "default_risk": "If the issuer defaults, coupon payments and principal repayment at maturity may be delayed, restructured, or partially lost.",
        },
    }


def evaluate_decision_intelligence(
    symbol: str,
    asset_class: str,
    price: float | None,
    indicators: dict,
    structure: dict,
    smc: dict,
    risk_metrics: dict,
    data_source: str,
) -> dict[str, Any]:
    now_iso = datetime.now(timezone.utc).isoformat()
    if not indicators.get("sufficient") or price is None:
        return {
            "overall_classification": "AVOID / INSUFFICIENT DATA",
            "investment_mode": {
                "classification": "AVOID / INSUFFICIENT DATA",
                "horizon": "Long-Term (Months - Years)",
                "reasons": ["Insufficient historical OHLCV data or unconfigured provider to assess long-term trend and drawdown."],
            },
            "trading_mode": {
                "classification": "AVOID / INSUFFICIENT DATA",
                "horizon": "Short-Term (Intraday - Weeks)",
                "reasons": ["Insufficient OHLCV bars to compute momentum, ATR stops, or market structure."],
            },
            "bullish_scenario": {"summary": "Insufficient data.", "triggers": [], "target": None},
            "bearish_scenario": {"summary": "Insufficient data.", "triggers": [], "target": None},
            "neutral_scenario": {"summary": "Awaiting sufficient market data.", "range": None},
            "probability_and_confidence": {
                "validated_probabilities_available": False,
                "note": "No validated out-of-sample probability model is available for insufficient data.",
                "confidence_level": "Low",
                "analysis_timestamp": now_iso,
                "data_freshness": data_source,
            },
            "price_targets": [],
        }

    # Investment Mode (Long-term trend + drawdown + volatility)
    sma200 = indicators.get("sma_200") or indicators.get("ema_50")
    max_dd = risk_metrics.get("max_drawdown_pct", 0.0)
    sharpe = risk_metrics.get("sharpe_ratio", 0.0)
    inv_reasons = []
    inv_score = 0
    if sma200 is not None:
        if price > sma200:
            inv_score += 1
            inv_reasons.append(f"Price ({price:.2f}) trades above long-term average ({sma200:.2f}), supporting structural uptrend.")
        else:
            inv_score -= 1
            inv_reasons.append(f"Price ({price:.2f}) trades below long-term average ({sma200:.2f}), indicating macro headwinds.")
    if sharpe > 0.8:
        inv_score += 1
        inv_reasons.append(f"Positive risk-adjusted historical return (Sharpe={sharpe:.2f}).")
    elif sharpe < 0:
        inv_score -= 1
        inv_reasons.append(f"Negative historical Sharpe ratio ({sharpe:.2f}) over lookback window.")
    inv_reasons.append(f"Observed lookback max drawdown: {max_dd:.2f}%.")

    inv_class = "BUY-LEANING" if inv_score >= 2 else ("SELL-LEANING" if inv_score <= -2 else ("HOLD-LEANING" if inv_score == 1 else "NEUTRAL"))

    # Trading Mode (Short-term structure + RSI + MACD + ADX)
    rsi = indicators.get("rsi_14")
    macd = indicators.get("macd")
    macd_sig = indicators.get("macd_signal")
    adx = indicators.get("adx_14")
    atr = indicators.get("atr_14") or 0.0
    struct_trend = structure.get("trend", "Neutral")
    trd_reasons = []
    trd_score = 0
    if struct_trend == "Bullish":
        trd_score += 1
        trd_reasons.append("Short-term market structure shows Higher Highs & Higher Lows.")
    elif struct_trend == "Bearish":
        trd_score -= 1
        trd_reasons.append("Short-term market structure shows Lower Highs & Lower Lows.")
    if rsi is not None:
        if 50 < rsi < 70:
            trd_score += 1
            trd_reasons.append(f"RSI(14) at {rsi:.1f} reflects constructive bullish momentum without extreme overbought extension.")
        elif rsi >= 70:
            trd_reasons.append(f"RSI(14) at {rsi:.1f} is overbought; pullback risk elevated.")
        elif rsi <= 30:
            trd_reasons.append(f"RSI(14) at {rsi:.1f} is oversold; mean-reversion bounce possible.")
        else:
            trd_score -= 1
            trd_reasons.append(f"RSI(14) at {rsi:.1f} (<50) reflects weak short-term momentum.")
    if macd is not None and macd_sig is not None:
        if macd > macd_sig:
            trd_score += 1
            trd_reasons.append("MACD line is above its signal line.")
        else:
            trd_score -= 1
            trd_reasons.append("MACD line is below its signal line.")
    if adx is not None and adx < 18:
        trd_reasons.append(f"ADX(14)={adx:.1f} (<18) warns of ranging/choppy conditions.")

    trd_class = "BUY-LEANING" if trd_score >= 2 else ("SELL-LEANING" if trd_score <= -2 else ("HOLD-LEANING" if trd_score == 1 else "NEUTRAL"))

    supports = [s for s in (structure.get("support_levels") or []) if s < price]
    resistances = [r for r in (structure.get("resistance_levels") or []) if r > price]
    nearest_sup = max(supports) if supports else round(price - 1.5 * atr, 4)
    nearest_res = min(resistances) if resistances else round(price + 1.5 * atr, 4)
    bull_target = round(min(price + 3.0 * atr, max(nearest_res, price + 1.5 * atr)), 4) if atr > 0 else nearest_res
    bear_target = round(max(price - 3.0 * atr, min(nearest_sup, price - 1.5 * atr)), 4) if atr > 0 else nearest_sup

    return {
        "overall_classification": trd_class if asset_class in ("forex", "crypto", "options_futures") else inv_class,
        "disclaimer": "Analytical classification for educational decision-support only; not personalized investment advice.",
        "investment_mode": {
            "classification": inv_class,
            "horizon": "Long-Term (Months - Years)",
            "reasons": inv_reasons,
        },
        "trading_mode": {
            "classification": trd_class,
            "horizon": "Short-Term (Intraday - Weeks)",
            "reasons": trd_reasons,
            "suggested_atr_stop_distance": round(1.5 * atr, 4),
        },
        "bullish_scenario": {
            "summary": f"Sustained breakout above {nearest_res} backed by rising volume and RSI > 55.",
            "resistance_to_clear": nearest_res,
            "scenario_target": bull_target,
            "upside_pct": round((bull_target / price - 1.0) * 100.0, 2) if price > 0 else None,
            "horizon": "2-6 weeks (swing) / 3-12 months (structural)",
        },
        "bearish_scenario": {
            "summary": f"Failure to hold support at {nearest_sup} with bearish BOS/CHoCH and expanding downside volatility.",
            "support_at_risk": nearest_sup,
            "scenario_target": bear_target,
            "downside_pct": round((bear_target / price - 1.0) * 100.0, 2) if price > 0 else None,
            "horizon": "1-4 weeks (swing)",
        },
        "neutral_scenario": {
            "summary": f"Sideways consolidation between {nearest_sup} and {nearest_res} while ADX remains below 20.",
            "range_low": nearest_sup,
            "range_high": nearest_res,
        },
        "probability_and_confidence": {
            "validated_probabilities_available": False,
            "note": "No calibrated out-of-sample probability model is claimed; qualitative confidence is derived strictly from deterministic indicator alignment.",
            "confidence_level": "Moderate" if abs(trd_score) >= 2 else "Low-to-Moderate",
            "analysis_timestamp": now_iso,
            "data_freshness": data_source,
            "limitations": "Technical/statistical scenarios rely on historical OHLCV data and do not account for unexpected macro shocks.",
        },
        "price_targets": [
            {
                "type": "Technical Resistance",
                "value": nearest_res,
                "upside_downside_pct": round((nearest_res / price - 1.0) * 100.0, 2) if price > 0 else None,
                "source": "Fractal Swing High Structure",
                "methodology": "N-bar pivot high clustering",
                "horizon": "Short-to-Medium Term",
                "date": now_iso,
            },
            {
                "type": "Technical Support",
                "value": nearest_sup,
                "upside_downside_pct": round((nearest_sup / price - 1.0) * 100.0, 2) if price > 0 else None,
                "source": "Fractal Swing Low Structure",
                "methodology": "N-bar pivot low clustering",
                "horizon": "Short-to-Medium Term",
                "date": now_iso,
            },
            {
                "type": "AI Bullish Scenario Level",
                "value": bull_target,
                "upside_downside_pct": round((bull_target / price - 1.0) * 100.0, 2) if price > 0 else None,
                "source": "Deterministic ATR + Structure Engine",
                "methodology": "max(Resistance, Price + 2.0 * ATR(14))",
                "horizon": "2-6 Weeks",
                "date": now_iso,
            },
            {
                "type": "Analyst Consensus Target",
                "value": None,
                "upside_downside_pct": None,
                "source": "Unavailable (requires licensed analyst consensus feed)",
                "methodology": "Not fabricated",
                "horizon": "12 Months",
                "date": now_iso,
            },
        ],
    }


def build_adapter_section(asset_class: str, symbol: str, name: str, metadata: dict, price: float | None, risk_metrics: dict) -> dict[str, Any]:
    meta = metadata or {}
    if asset_class == "equities":
        return {
            "adapter": "EquityAdapter",
            "title": "Equity Fundamentals & Valuation",
            "metrics": {
                "P/E Ratio": meta.get("pe_ratio", "Unavailable (requires licensed fundamental feed)"),
                "Market Cap ($B)": meta.get("market_cap_bn", "Unavailable"),
                "ROE / ROA / ROIC": "Unavailable (requires SEC/exchange financial statements feed)",
                "Free Cash Flow": "Unavailable (requires SEC/exchange financial statements feed)",
                "Dividend Yield": meta.get("dividend_yield", "Check issuer filings"),
                "Period Max Drawdown": f"{risk_metrics.get('max_drawdown_pct', '—')}%",
            },
            "beginner_explanation": f"{name} ({symbol}) represents fractional ownership in a publicly traded company. Its long-term value depends on revenue growth, profit margins, and cash flow.",
        }
    if asset_class == "etfs":
        return {
            "adapter": "ETFAdapter",
            "title": "ETF Structure, Cost & Tracking",
            "metrics": {
                "Issuer": meta.get("issuer", "N/A"),
                "Category": meta.get("category", "Index ETF"),
                "Benchmark Index": meta.get("benchmark", "N/A"),
                "Expense Ratio (%)": meta.get("expense_ratio", "N/A"),
                "AUM ($B)": meta.get("aum_bn", "N/A"),
                "Annualized Volatility": f"{risk_metrics.get('hist_volatility_pct', '—')}%",
            },
            "beginner_explanation": "An ETF holds a basket of assets and trades like a stock. Expense ratio is the annual management fee; tracking error measures how closely it follows its benchmark.",
        }
    if asset_class == "bonds":
        # For yield benchmarks like US10Y, price from Yahoo is the yield % (e.g. 4.25); convert to synthetic par bond price or use 1000 * ...
        face = float(meta.get("face_value", 1000.0))
        coupon = float(meta.get("coupon_rate_pct", 4.25))
        years = float(meta.get("years_to_maturity", 10.0))
        freq = int(meta.get("coupon_frequency", 2))
        # If Yahoo returns yield (e.g. ~4.2 for US10Y), compute implied market price from yield
        if price is not None and 0.1 <= price <= 25.0:
            y = price / 100.0 / freq
            n = int(years * freq)
            c = face * (coupon / 100.0) / freq
            mkt_price = sum(c / ((1 + y) ** t) for t in range(1, n + 1)) + face / ((1 + y) ** n)
        else:
            mkt_price = price if (price and price > 25.0) else face
        bond_calc = compute_bond_analytics(face_value=face, coupon_rate_pct=coupon, years_to_maturity=years, market_price=mkt_price, coupon_freq=freq)
        return {
            "adapter": "BondAdapter",
            "title": "Fixed Income & Bond Intelligence",
            "metrics": {
                "Issuer": meta.get("issuer", "Sovereign Issuer"),
                "Bond Type": meta.get("bond_type", "Government Bond"),
                "Credit Rating": meta.get("credit_rating", "N/A"),
                "Face Value": bond_calc.get("face_value"),
                "Implied Bond Price": bond_calc.get("market_price"),
                "Coupon Rate": f"{coupon}%",
                "Yield to Maturity (YTM)": f"{bond_calc.get('yield_to_maturity_pct')}%",
                "Modified Duration": f"{bond_calc.get('modified_duration_years')} yrs",
                "Convexity": bond_calc.get("convexity"),
            },
            "bond_analytics": bond_calc,
            "beginner_explanation": "A bond is a loan to a government or corporation that pays regular interest (coupon) and returns face value at maturity. Bond prices fall when interest rates rise.",
        }
    if asset_class == "mutual_funds":
        return {
            "adapter": "MutualFundAdapter",
            "title": "Mutual Fund Profile",
            "metrics": {
                "Issuer": meta.get("issuer", "N/A"),
                "Category": meta.get("category", "N/A"),
                "Benchmark": meta.get("benchmark", "N/A"),
                "Expense Ratio (%)": meta.get("expense_ratio", "N/A"),
                "Sharpe Ratio": risk_metrics.get("sharpe_ratio", "—"),
            },
            "beginner_explanation": "Mutual funds pool investor capital to buy diversified portfolios priced once daily at Net Asset Value (NAV).",
        }
    if asset_class == "crypto":
        return {
            "adapter": "CryptoAdapter",
            "title": "Cryptocurrency Spot & Volatility",
            "metrics": {
                "Trading Schedule": "24/7 Continuous",
                "Annualized Volatility": f"{risk_metrics.get('hist_volatility_pct', '—')}%",
                "Max Drawdown": f"{risk_metrics.get('max_drawdown_pct', '—')}%",
                "95% Daily VaR": f"{risk_metrics.get('var_95_daily_pct', '—')}%",
            },
            "beginner_explanation": "Cryptocurrencies are decentralized digital assets trading 24/7 with significantly higher volatility and drawdown risk than traditional equities.",
        }
    return {
        "adapter": f"{asset_class.title()}Adapter",
        "title": f"{asset_class.replace('_', ' ').title()} Market Profile",
        "metrics": {
            "Contract / Metadata": meta if meta else "Standard Spot/Index",
            "Annualized Volatility": f"{risk_metrics.get('hist_volatility_pct', '—')}%",
            "Max Drawdown": f"{risk_metrics.get('max_drawdown_pct', '—')}%",
            "Sharpe Ratio": risk_metrics.get("sharpe_ratio", "—"),
        },
        "beginner_explanation": f"{name} ({symbol}) is tracked using deterministic price-action, volatility, and risk models.",
    }
