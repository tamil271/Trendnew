import math
import numpy as np
import pandas as pd
from app.engines.indicators import candles_to_df, compute_rsi


def run_backtest(
    candles: list[dict],
    strategy: str = "ema_crossover",
    initial_capital: float = 10000.0,
    stop_loss_pct: float = 2.0,
    take_profit_pct: float = 4.0,
    commission_pct: float = 0.05,
    slippage_bps: float = 5.0,
    position_size_pct: float = 100.0,
) -> dict:
    """Look-ahead-free bar-by-bar backtester. Signals on bar i close execute on bar i+1 open."""
    if len(candles) < 35:
        return {"error": "At least 35 candles required for backtesting."}

    df = candles_to_df(candles)
    df["ema_fast"] = df["close"].ewm(span=9, adjust=False).mean()
    df["ema_slow"] = df["close"].ewm(span=21, adjust=False).mean()
    df["rsi"] = compute_rsi(df["close"], 14)

    capital = initial_capital
    equity_curve = []
    trades = []
    position = None  # {"entry_price", "entry_time", "qty", "stop", "tp"}

    slip = slippage_bps / 10000.0
    comm = commission_pct / 100.0

    for i in range(21, len(df)):
        row = df.iloc[i]
        prev = df.iloc[i - 1]
        prev2 = df.iloc[i - 2]
        ts = str(candles[i]["timestamp"])

        # 1. Check exits on current bar using OHLC
        if position is not None:
            exit_price = None
            if row["low"] <= position["stop"]:
                exit_price = position["stop"] * (1.0 - slip)
            elif row["high"] >= position["tp"]:
                exit_price = position["tp"] * (1.0 - slip)
            elif strategy == "ema_crossover" and prev["ema_fast"] < prev["ema_slow"] and prev2["ema_fast"] >= prev2["ema_slow"]:
                exit_price = float(row["open"]) * (1.0 - slip)
            elif strategy == "rsi_reversion" and pd.notna(prev["rsi"]) and prev["rsi"] > 65.0:
                exit_price = float(row["open"]) * (1.0 - slip)

            if exit_price is not None:
                gross = (exit_price - position["entry_price"]) * position["qty"]
                fees = (position["entry_price"] * position["qty"] * comm) + (exit_price * position["qty"] * comm)
                net_pnl = gross - fees
                capital += net_pnl
                trades.append({
                    "side": "LONG",
                    "entry_time": position["entry_time"],
                    "exit_time": ts,
                    "entry_price": round(position["entry_price"], 4),
                    "exit_price": round(exit_price, 4),
                    "quantity": round(position["qty"], 6),
                    "pnl": round(net_pnl, 2),
                    "fees": round(fees, 2),
                })
                position = None

        # 2. Check entry signal from bar i-1 (no look-ahead!) -> execute at bar i open
        if position is None:
            enter_long = False
            if strategy == "ema_crossover":
                enter_long = bool(prev["ema_fast"] > prev["ema_slow"] and prev2["ema_fast"] <= prev2["ema_slow"])
            elif strategy == "rsi_reversion":
                enter_long = bool(pd.notna(prev["rsi"]) and prev["rsi"] < 35.0)
            elif strategy == "breakout":
                rolling_high = df["high"].iloc[max(0, i - 20) : i].max()
                enter_long = bool(prev["close"] > rolling_high)

            if enter_long:
                entry_p = float(row["open"]) * (1.0 + slip)
                alloc = capital * (position_size_pct / 100.0)
                qty = alloc / entry_p
                position = {
                    "entry_price": entry_p,
                    "entry_time": ts,
                    "qty": qty,
                    "stop": entry_p * (1.0 - stop_loss_pct / 100.0),
                    "tp": entry_p * (1.0 + take_profit_pct / 100.0),
                }

        mark_equity = capital
        if position is not None:
            mark_equity += (float(row["close"]) - position["entry_price"]) * position["qty"]
        equity_curve.append({"timestamp": ts, "equity": round(mark_equity, 2)})

    # Metrics
    equities = [e["equity"] for e in equity_curve] or [initial_capital]
    peak = equities[0]
    max_dd = 0.0
    for eq in equities:
        peak = max(peak, eq)
        dd = (peak - eq) / peak * 100.0 if peak > 0 else 0.0
        max_dd = max(max_dd, dd)

    wins = [t["pnl"] for t in trades if t["pnl"] > 0]
    losses = [abs(t["pnl"]) for t in trades if t["pnl"] < 0]
    win_rate = (len(wins) / len(trades) * 100.0) if trades else 0.0
    profit_factor = (sum(wins) / sum(losses)) if losses else (float(len(wins)) if wins else 0.0)

    returns = pd.Series(equities).pct_change().dropna()
    sharpe = float((returns.mean() / returns.std()) * math.sqrt(252)) if len(returns) > 2 and returns.std() > 0 else 0.0
    total_return_pct = ((equities[-1] - initial_capital) / initial_capital) * 100.0

    return {
        "strategy": strategy,
        "initial_capital": initial_capital,
        "final_equity": round(equities[-1], 2),
        "total_return_pct": round(total_return_pct, 2),
        "total_trades": len(trades),
        "win_rate_pct": round(win_rate, 2),
        "profit_factor": round(profit_factor, 2),
        "max_drawdown_pct": round(max_dd, 2),
        "sharpe_ratio": round(sharpe, 2),
        "trades": trades,
        "equity_curve": equity_curve,
    }
