from typing import Any, cast
import numpy as np
import pandas as pd


def _s(obj: Any) -> pd.Series:
    return cast(pd.Series, obj)


def _f(obj: Any) -> float:
    return float(cast(Any, obj))


def candles_to_df(candles: list[dict]) -> pd.DataFrame:
    df = pd.DataFrame(candles)
    for col in ("open", "high", "low", "close"):
        df[col] = df[col].astype(float)
    df["volume"] = df["volume"].astype(float) if "volume" in df.columns else 0.0
    return df.reset_index(drop=True)


def compute_rsi(close: pd.Series, period: int = 14) -> pd.Series:
    delta = _s(close.diff())
    gain = _s(delta.clip(lower=0.0))
    loss = _s((-delta).clip(lower=0.0))
    avg_gain = _s(gain.ewm(alpha=1 / period, min_periods=period, adjust=False).mean())
    avg_loss = _s(loss.ewm(alpha=1 / period, min_periods=period, adjust=False).mean())
    rs = _s(avg_gain / avg_loss.replace(0.0, np.nan))
    return _s(100.0 - (100.0 / (1.0 + rs)))


def compute_macd(close: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9) -> tuple[pd.Series, pd.Series, pd.Series]:
    ema_fast = _s(close.ewm(span=fast, adjust=False).mean())
    ema_slow = _s(close.ewm(span=slow, adjust=False).mean())
    macd_line = _s(ema_fast - ema_slow)
    signal_line = _s(macd_line.ewm(span=signal, adjust=False).mean())
    hist = _s(macd_line - signal_line)
    return macd_line, signal_line, hist


def compute_stochastic(df: pd.DataFrame, k_period: int = 14, d_period: int = 3) -> tuple[pd.Series, pd.Series]:
    low_min = _s(_s(df["low"]).rolling(k_period).min())
    high_max = _s(_s(df["high"]).rolling(k_period).max())
    denom = _s((high_max - low_min).replace(0.0, np.nan))
    k = _s(100.0 * (_s(df["close"]) - low_min) / denom)
    d = _s(k.rolling(d_period).mean())
    return k, d


def compute_atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    high = _s(df["high"])
    low = _s(df["low"])
    prev_close = _s(_s(df["close"]).shift(1))
    tr = _s(
        pd.concat(
            [high - low, (high - prev_close).abs(), (low - prev_close).abs()],
            axis=1,
        ).max(axis=1)
    )
    return _s(tr.ewm(alpha=1 / period, min_periods=period, adjust=False).mean())


def compute_adx(df: pd.DataFrame, period: int = 14) -> pd.Series:
    up_move = _s(_s(df["high"]).diff())
    down_move = _s(-_s(df["low"]).diff())
    plus_dm = pd.Series(np.where((up_move > down_move) & (up_move > 0), up_move, 0.0), index=df.index)
    minus_dm = pd.Series(np.where((down_move > up_move) & (down_move > 0), down_move, 0.0), index=df.index)
    atr = _s(compute_atr(df, period).replace(0.0, np.nan))
    plus_di = _s(100.0 * _s(plus_dm.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()) / atr)
    minus_di = _s(100.0 * _s(minus_dm.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()) / atr)
    dx = _s(100.0 * _s((plus_di - minus_di).abs()) / _s((plus_di + minus_di).replace(0.0, np.nan)))
    return _s(dx.ewm(alpha=1 / period, min_periods=period, adjust=False).mean())


def compute_cci(df: pd.DataFrame, period: int = 20) -> pd.Series:
    tp = _s((_s(df["high"]) + _s(df["low"]) + _s(df["close"])) / 3.0)
    sma_tp = _s(tp.rolling(period).mean())
    mad = _s(tp.rolling(period).apply(lambda x: np.mean(np.abs(x - np.mean(x))), raw=True))
    return _s((tp - sma_tp) / (0.015 * mad.replace(0.0, np.nan)))


def compute_all_indicators(candles: list[dict]) -> dict:
    if len(candles) < 20:
        return {"sufficient": False, "count": len(candles)}

    df = candles_to_df(candles)
    high = _s(df["high"])
    low = _s(df["low"])
    close = _s(df["close"])
    volume = _s(df["volume"])

    rsi = compute_rsi(close, 14)
    macd_line, macd_signal, macd_hist = compute_macd(close)
    stoch_k, stoch_d = compute_stochastic(df)
    atr = compute_atr(df, 14)
    adx = compute_adx(df, 14)
    cci = compute_cci(df, 20)
    roc = _s(((close / _s(close.shift(12))) - 1.0) * 100.0)

    ema20 = _s(close.ewm(span=20, adjust=False).mean())
    ema50 = _s(close.ewm(span=50, adjust=False).mean())
    ema200 = _s(close.ewm(span=200, adjust=False).mean())
    sma20 = _s(close.rolling(20).mean())
    sma50 = _s(close.rolling(50).mean())
    sma200 = _s(close.rolling(200).mean())

    # Ichimoku Cloud
    tenkan = _s((_s(high.rolling(9).max()) + _s(low.rolling(9).min())) / 2.0)
    kijun = _s((_s(high.rolling(26).max()) + _s(low.rolling(26).min())) / 2.0)
    senkou_a = _s((tenkan + kijun) / 2.0)
    senkou_b = _s((_s(high.rolling(52).max()) + _s(low.rolling(52).min())) / 2.0)

    # On-Balance Volume (OBV)
    direction = _s(np.sign(_s(close.diff()))).fillna(0.0)
    obv = _s((_s(direction) * volume).cumsum())
    vol_sum = _f(volume.sum())
    obv_val = _f(obv.iloc[-1]) if vol_sum > 0 else None
    obv_prev = _f(obv.iloc[-6]) if len(obv) >= 6 and vol_sum > 0 else None
    obv_trend = ("Rising" if obv_val > obv_prev else "Falling") if (obv_val is not None and obv_prev is not None) else "N/A (No Volume)"

    # Fibonacci Retracements over available window
    swing_hi = _f(high.max())
    swing_lo = _f(low.min())
    diff = swing_hi - swing_lo
    fib_levels = {
        "0.0% (High)": round(swing_hi, 4),
        "23.6%": round(swing_hi - 0.236 * diff, 4),
        "38.2%": round(swing_hi - 0.382 * diff, 4),
        "50.0%": round(swing_hi - 0.500 * diff, 4),
        "61.8%": round(swing_hi - 0.618 * diff, 4),
        "78.6%": round(swing_hi - 0.786 * diff, 4),
        "100.0% (Low)": round(swing_lo, 4),
    }

    bb_mid = sma20
    bb_std = _s(close.rolling(20).std())
    bb_upper = _s(bb_mid + 2.0 * bb_std)
    bb_lower = _s(bb_mid - 2.0 * bb_std)
    bb_width = _s(((bb_upper - bb_lower) / _s(bb_mid.replace(0.0, np.nan))) * 100.0)

    log_ret = _s(np.log(close / _s(close.shift(1)))).dropna()
    hv_annual = _f(_f(log_ret.std()) * np.sqrt(252) * 100.0) if len(log_ret) > 5 else 0.0

    if vol_sum > 0:
        tp = _s((high + low + close) / 3.0)
        vwap = _f(_s(tp * volume).sum()) / vol_sum
    else:
        vwap = None

    last_close = _f(close.iloc[-1])
    last_atr = _f(atr.iloc[-1]) if pd.notna(atr.iloc[-1]) else _f(_s(high - low).mean())
    last_bb_w = _f(bb_width.iloc[-1]) if pd.notna(bb_width.iloc[-1]) else 0.0
    bb_clean = bb_width.dropna()
    avg_bb_w = _f(bb_clean.mean()) if not bb_clean.empty else last_bb_w

    if last_bb_w < avg_bb_w * 0.7:
        vol_regime = "Low / Squeeze"
    elif last_bb_w > avg_bb_w * 1.35:
        vol_regime = "High / Expansion"
    else:
        vol_regime = "Normal"

    def _safe(series: pd.Series) -> float | None:
        val = series.iloc[-1]
        return round(_f(val), 4) if pd.notna(val) else None

    return {
        "sufficient": True,
        "count": len(candles),
        "last_close": round(last_close, 4),
        "rsi_14": _safe(rsi),
        "macd": _safe(macd_line),
        "macd_signal": _safe(macd_signal),
        "macd_hist": _safe(macd_hist),
        "stoch_k": _safe(stoch_k),
        "stoch_d": _safe(stoch_d),
        "adx_14": _safe(adx),
        "cci_20": _safe(cci),
        "roc_12": _safe(roc),
        "ema_20": _safe(ema20),
        "ema_50": _safe(ema50),
        "ema_200": _safe(ema200),
        "sma_20": _safe(sma20),
        "sma_50": _safe(sma50),
        "sma_200": _safe(sma200),
        "vwap": round(vwap, 4) if vwap is not None else None,
        "ichimoku_tenkan": _safe(tenkan),
        "ichimoku_kijun": _safe(kijun),
        "ichimoku_senkou_a": _safe(senkou_a),
        "ichimoku_senkou_b": _safe(senkou_b),
        "obv": round(obv_val, 2) if obv_val is not None else None,
        "obv_trend": obv_trend,
        "fibonacci": fib_levels,
        "atr_14": round(last_atr, 4),
        "bb_upper": _safe(bb_upper),
        "bb_middle": _safe(bb_mid),
        "bb_lower": _safe(bb_lower),
        "bb_width_pct": round(last_bb_w, 4),
        "hist_volatility_pct": round(hv_annual, 2),
        "volatility_regime": vol_regime,
    }


def compute_risk_metrics(candles: list[dict]) -> dict:
    if len(candles) < 10:
        return {"sufficient": False}
    df = candles_to_df(candles)
    high = _s(df["high"])
    low = _s(df["low"])
    close = _s(df["close"])
    rets = _s(close.pct_change()).dropna()
    if len(rets) < 5:
        return {"sufficient": False}

    hv_annual = _f(_f(rets.std()) * np.sqrt(252) * 100.0)
    cum_max = _s(close.cummax())
    dd = _s((close - cum_max) / _s(cum_max.replace(0.0, np.nan)) * 100.0)
    max_dd = abs(_f(dd.min()))

    mean_ret = _f(rets.mean())
    std_ret = _f(rets.std())
    sharpe = _f((mean_ret / std_ret) * np.sqrt(252)) if std_ret > 0 else 0.0

    downside = _s(rets[rets < 0])
    down_std = _f(downside.std()) if len(downside) > 1 else 0.0
    sortino = _f((mean_ret / down_std) * np.sqrt(252)) if down_std > 0 else 0.0

    p5 = float(np.percentile(cast(Any, rets), 5))
    var_95 = p5 * 100.0
    tail = _s(rets[rets <= p5])
    cvar_95 = _f(tail.mean()) * 100.0 if len(tail) > 0 else var_95

    last_c = _f(close.iloc[-1])

    def _ret_n(n: int) -> float | None:
        if len(close) > n and _f(close.iloc[-1 - n]) > 0:
            return round((last_c / _f(close.iloc[-1 - n]) - 1.0) * 100.0, 2)
        return None

    return {
        "sufficient": True,
        "hist_volatility_pct": round(hv_annual, 2),
        "max_drawdown_pct": round(max_dd, 2),
        "sharpe_ratio": round(sharpe, 2),
        "sortino_ratio": round(sortino, 2),
        "var_95_daily_pct": round(var_95, 2),
        "cvar_95_daily_pct": round(cvar_95, 2),
        "period_high": round(_f(high.max()), 4),
        "period_low": round(_f(low.min()), 4),
        "return_5bar_pct": _ret_n(5),
        "return_20bar_pct": _ret_n(20),
        "return_60bar_pct": _ret_n(60),
        "return_total_pct": round((last_c / _f(close.iloc[0]) - 1.0) * 100.0, 2) if _f(close.iloc[0]) > 0 else None,
    }
