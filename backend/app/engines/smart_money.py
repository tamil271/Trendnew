def analyze_smart_money(candles: list[dict]) -> dict:
    if len(candles) < 15:
        return {
            "sufficient": False,
            "fair_value_gaps": [],
            "order_blocks": [],
            "liquidity_pools": [],
            "liquidity_sweeps": [],
            "dealing_range": None,
        }

    last_close = float(candles[-1]["close"])
    fvgs = []
    order_blocks = []

    # 1. Fair Value Gaps (3-candle imbalance)
    for i in range(1, len(candles) - 1):
        prev_h = float(candles[i - 1]["high"])
        prev_l = float(candles[i - 1]["low"])
        next_h = float(candles[i + 1]["high"])
        next_l = float(candles[i + 1]["low"])

        if prev_h < next_l:
            mitigated = any(float(c["low"]) <= prev_h for c in candles[i + 2 :])
            fvgs.append({
                "type": "Bullish FVG",
                "timestamp": candles[i]["timestamp"],
                "low": round(prev_h, 4),
                "high": round(next_l, 4),
                "mitigated": mitigated,
            })
        elif prev_l > next_h:
            mitigated = any(float(c["high"]) >= prev_l for c in candles[i + 2 :])
            fvgs.append({
                "type": "Bearish FVG",
                "timestamp": candles[i]["timestamp"],
                "low": round(next_h, 4),
                "high": round(prev_l, 4),
                "mitigated": mitigated,
            })

    # 2. Order Blocks (last opposing candle before strong expansion)
    for i in range(1, len(candles) - 2):
        c_ob = candles[i]
        c_imp = candles[i + 1]
        ob_o, ob_c = float(c_ob["open"]), float(c_ob["close"])
        imp_o, imp_c = float(c_imp["open"]), float(c_imp["close"])
        ob_body = abs(ob_c - ob_o)
        imp_body = abs(imp_c - imp_o)
        if ob_body == 0:
            continue
        if ob_c < ob_o and imp_c > imp_o and imp_body > 1.8 * ob_body:
            order_blocks.append({
                "type": "Bullish Order Block",
                "timestamp": c_ob["timestamp"],
                "zone_low": round(float(c_ob["low"]), 4),
                "zone_high": round(float(c_ob["high"]), 4),
            })
        elif ob_c > ob_o and imp_c < imp_o and imp_body > 1.8 * ob_body:
            order_blocks.append({
                "type": "Bearish Order Block",
                "timestamp": c_ob["timestamp"],
                "zone_low": round(float(c_ob["low"]), 4),
                "zone_high": round(float(c_ob["high"]), 4),
            })

    # 3. Liquidity Pools (Equal Highs / Equal Lows within 0.2%) & Sweeps
    pools = []
    sweeps = []
    highs = [float(c["high"]) for c in candles[-40:]]
    lows = [float(c["low"]) for c in candles[-40:]]
    recent_high = max(highs[:-1]) if len(highs) > 1 else highs[-1]
    recent_low = min(lows[:-1]) if len(lows) > 1 else lows[-1]

    for i in range(max(0, len(candles) - 30), len(candles) - 1):
        h1 = float(candles[i]["high"])
        l1 = float(candles[i]["low"])
        for j in range(i + 2, min(len(candles), i + 15)):
            h2 = float(candles[j]["high"])
            l2 = float(candles[j]["low"])
            if abs(h1 - h2) / max(h1, 1e-9) <= 0.002:
                pools.append({"type": "Buy-Side Liquidity (EQH)", "level": round((h1 + h2) / 2, 4)})
                break
            if abs(l1 - l2) / max(l1, 1e-9) <= 0.002:
                pools.append({"type": "Sell-Side Liquidity (EQL)", "level": round((l1 + l2) / 2, 4)})
                break

    last_bar = candles[-1]
    if float(last_bar["high"]) > recent_high and last_close < recent_high:
        sweeps.append({"type": "Buy-Side Liquidity Sweep", "swept_level": round(recent_high, 4), "close": round(last_close, 4)})
    if float(last_bar["low"]) < recent_low and last_close > recent_low:
        sweeps.append({"type": "Sell-Side Liquidity Sweep", "swept_level": round(recent_low, 4), "close": round(last_close, 4)})

    # 4. Premium / Discount Zones
    range_high = max(float(c["high"]) for c in candles[-50:])
    range_low = min(float(c["low"]) for c in candles[-50:])
    eq = (range_high + range_low) / 2.0
    pos_pct = ((last_close - range_low) / max(range_high - range_low, 1e-9)) * 100.0
    zone = "Premium" if last_close > eq else "Discount"

    return {
        "sufficient": True,
        "fair_value_gaps": fvgs[-5:],
        "order_blocks": order_blocks[-5:],
        "liquidity_pools": pools[-5:],
        "liquidity_sweeps": sweeps,
        "dealing_range": {
            "range_low": round(range_low, 4),
            "equilibrium": round(eq, 4),
            "range_high": round(range_high, 4),
            "current_position_pct": round(pos_pct, 1),
            "zone": zone,
        },
    }
