def analyze_market_structure(candles: list[dict], pivot_window: int = 3) -> dict:
    if len(candles) < (pivot_window * 2 + 5):
        return {
            "sufficient": False,
            "trend": "Insufficient data",
            "swing_highs": [],
            "swing_lows": [],
            "events": [],
            "support_levels": [],
            "resistance_levels": [],
            "patterns": [],
        }

    swing_highs = []
    swing_lows = []

    for i in range(pivot_window, len(candles) - pivot_window):
        h = float(candles[i]["high"])
        l = float(candles[i]["low"])
        window_highs = [float(candles[j]["high"]) for j in range(i - pivot_window, i + pivot_window + 1)]
        window_lows = [float(candles[j]["low"]) for j in range(i - pivot_window, i + pivot_window + 1)]
        if h == max(window_highs):
            swing_highs.append({"index": i, "timestamp": candles[i]["timestamp"], "price": h})
        if l == min(window_lows):
            swing_lows.append({"index": i, "timestamp": candles[i]["timestamp"], "price": l})

    # Classify HH/LH and HL/LL
    structure_tags = []
    for k in range(1, len(swing_highs)):
        tag = "HH" if swing_highs[k]["price"] > swing_highs[k - 1]["price"] else "LH"
        structure_tags.append({"type": tag, **swing_highs[k]})
    for k in range(1, len(swing_lows)):
        tag = "HL" if swing_lows[k]["price"] > swing_lows[k - 1]["price"] else "LL"
        structure_tags.append({"type": tag, **swing_lows[k]})
    structure_tags.sort(key=lambda x: x["index"])

    # Detect BOS and CHoCH
    events = []
    last_close = float(candles[-1]["close"])
    if len(swing_highs) >= 2 and len(swing_lows) >= 2:
        prev_sh = swing_highs[-1]["price"]
        prev_sl = swing_lows[-1]["price"]
        prior_trend_bull = swing_highs[-1]["price"] > swing_highs[-2]["price"] and swing_lows[-1]["price"] > swing_lows[-2]["price"]
        prior_trend_bear = swing_highs[-1]["price"] < swing_highs[-2]["price"] and swing_lows[-1]["price"] < swing_lows[-2]["price"]

        if last_close > prev_sh:
            ev_type = "BOS" if prior_trend_bull else "CHoCH"
            events.append({"event": ev_type, "direction": "Bullish", "broken_level": prev_sh, "close": last_close})
        elif last_close < prev_sl:
            ev_type = "BOS" if prior_trend_bear else "CHoCH"
            events.append({"event": ev_type, "direction": "Bearish", "broken_level": prev_sl, "close": last_close})

    # Determine overall structure trend
    recent_high_tags = [t["type"] for t in structure_tags if t["type"] in ("HH", "LH")][-2:]
    recent_low_tags = [t["type"] for t in structure_tags if t["type"] in ("HL", "LL")][-2:]
    if "HH" in recent_high_tags and "HL" in recent_low_tags and recent_high_tags[-1] == "HH" and recent_low_tags[-1] == "HL":
        trend = "Bullish"
    elif "LH" in recent_high_tags and "LL" in recent_low_tags and recent_high_tags[-1] == "LH" and recent_low_tags[-1] == "LL":
        trend = "Bearish"
    else:
        trend = "Mixed" if (recent_high_tags or recent_low_tags) else "Neutral"

    support_levels = sorted({round(s["price"], 4) for s in swing_lows[-4:]})
    resistance_levels = sorted({round(s["price"], 4) for s in swing_highs[-4:]})

    # Basic candlestick patterns on last 2 bars
    patterns = []
    c1, c2 = candles[-2], candles[-1]
    o1, cl1 = float(c1["open"]), float(c1["close"])
    o2, h2, l2, cl2 = float(c2["open"]), float(c2["high"]), float(c2["low"]), float(c2["close"])
    body2 = abs(cl2 - o2)
    rng2 = max(h2 - l2, 1e-9)
    if cl1 < o1 and cl2 > o2 and cl2 >= o1 and o2 <= cl1:
        patterns.append("Bullish Engulfing")
    elif cl1 > o1 and cl2 < o2 and o2 >= cl1 and cl2 <= o1:
        patterns.append("Bearish Engulfing")
    if body2 / rng2 < 0.12:
        patterns.append("Doji")
    elif (min(o2, cl2) - l2) > 2.0 * body2 and (h2 - max(o2, cl2)) < 0.35 * rng2:
        patterns.append("Hammer / Pin Bar")

    return {
        "sufficient": True,
        "trend": trend,
        "swing_highs": swing_highs[-5:],
        "swing_lows": swing_lows[-5:],
        "structure_sequence": [t["type"] for t in structure_tags[-6:]],
        "events": events,
        "support_levels": support_levels,
        "resistance_levels": resistance_levels,
        "patterns": patterns,
    }
