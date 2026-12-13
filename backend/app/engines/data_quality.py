from typing import Any


def validate_candles_quality(candles: list[dict[str, Any]]) -> dict[str, Any]:
    """Validate OHLCV candle integrity without fabricating missing values."""
    if not candles:
        return {
            "quality_status": "UNKNOWN",
            "candle_count": 0,
            "warnings": ["No OHLCV candles available for validation."],
            "invalid_bars": 0,
            "duplicate_timestamps": 0,
        }

    warnings: list[str] = []
    seen_ts: set[str] = set()
    dup_count = 0
    invalid_ohlc = 0
    out_of_order = 0
    suspicious_jumps = 0
    prev_ts: str | None = None
    prev_close: float | None = None

    for bar in candles:
        ts = str(bar.get("timestamp") or "")
        if ts in seen_ts:
            dup_count += 1
        seen_ts.add(ts)
        if prev_ts is not None and ts < prev_ts:
            out_of_order += 1
        prev_ts = ts

        try:
            o = float(bar["open"])
            h = float(bar["high"])
            l = float(bar["low"])
            c = float(bar["close"])
        except Exception:
            invalid_ohlc += 1
            continue

        if o <= 0 or h <= 0 or l <= 0 or c <= 0 or h < l or o > h or o < l or c > h or c < l:
            invalid_ohlc += 1

        if prev_close is not None and prev_close > 0:
            jump_pct = abs(c - prev_close) / prev_close
            if jump_pct > 0.40:
                suspicious_jumps += 1
        prev_close = c

    if dup_count > 0:
        warnings.append(f"Detected {dup_count} duplicate candle timestamp(s).")
    if out_of_order > 0:
        warnings.append(f"Detected {out_of_order} out-of-order candle timestamp(s).")
    if invalid_ohlc > 0:
        warnings.append(f"Detected {invalid_ohlc} invalid OHLC bar(s) (non-positive or high < low).")
    if suspicious_jumps > 0:
        warnings.append(f"Detected {suspicious_jumps} single-bar price jump(s) > 40% (check splits/data).")

    status = "INVALID" if invalid_ohlc > len(candles) * 0.2 else ("WARNING" if warnings else "VALID")
    return {
        "quality_status": status,
        "candle_count": len(candles),
        "warnings": warnings,
        "invalid_bars": invalid_ohlc,
        "duplicate_timestamps": dup_count,
    }
