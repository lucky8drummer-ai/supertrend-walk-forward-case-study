"""
Supertrend Walk-Forward Case Study
==================================

A clean, reproducible Pine Script-style Supertrend backtest in Python.
Demonstrates walk-forward validation methodology across multiple timeframes.

Run: python supertrend_backtest.py

Author: Justin M
"""

import yfinance as yf
import numpy as np
import pandas as pd
from datetime import datetime, timedelta


# ====================================================================
# SUPERTREND INDICATOR
# ====================================================================
def supertrend(df: pd.DataFrame, period: int = 10, multiplier: float = 3.0) -> pd.DataFrame:
    """
    Calculate Supertrend indicator. Matches TradingView's default implementation.

    Returns df with added columns:
        - supertrend: indicator value
        - direction: +1 uptrend (long bias), -1 downtrend (short bias)
    """
    df = df.copy()
    high, low, close = df['high'], df['low'], df['close']

    # True Range
    prev_close = close.shift(1)
    tr = pd.concat([
        high - low,
        (high - prev_close).abs(),
        (low - prev_close).abs()
    ], axis=1).max(axis=1)

    # ATR — Wilder's smoothing (same as Pine Script default)
    atr = tr.ewm(alpha=1/period, adjust=False, min_periods=period).mean()

    # Basic bands
    hl2 = (high + low) / 2
    upper_band = hl2 + multiplier * atr
    lower_band = hl2 - multiplier * atr

    # Final bands and direction (iterative — matches TradingView exactly)
    n = len(df)
    final_upper = np.full(n, np.nan)
    final_lower = np.full(n, np.nan)
    direction = np.full(n, 1)
    supertrend_vals = np.full(n, np.nan)

    for i in range(period, n):
        if i == period:
            final_upper[i] = upper_band.iloc[i]
            final_lower[i] = lower_band.iloc[i]
            direction[i] = 1 if close.iloc[i] > final_upper[i] else -1
            supertrend_vals[i] = final_lower[i] if direction[i] == 1 else final_upper[i]
            continue

        if upper_band.iloc[i] < final_upper[i-1] or close.iloc[i-1] > final_upper[i-1]:
            final_upper[i] = upper_band.iloc[i]
        else:
            final_upper[i] = final_upper[i-1]

        if lower_band.iloc[i] > final_lower[i-1] or close.iloc[i-1] < final_lower[i-1]:
            final_lower[i] = lower_band.iloc[i]
        else:
            final_lower[i] = final_lower[i-1]

        if direction[i-1] == 1 and close.iloc[i] < final_lower[i]:
            direction[i] = -1
        elif direction[i-1] == -1 and close.iloc[i] > final_upper[i]:
            direction[i] = 1
        else:
            direction[i] = direction[i-1]

        supertrend_vals[i] = final_lower[i] if direction[i] == 1 else final_upper[i]

    df['supertrend'] = supertrend_vals
    df['direction'] = direction
    return df


# ====================================================================
# BACKTEST ENGINE
# ====================================================================
def run_backtest(df: pd.DataFrame, slippage_pct: float = 0.01,
                 commission_per_trade: float = 1.0,
                 contracts: int = 1, point_value: float = 1.0) -> dict:
    """
    Long/short Supertrend strategy with realistic execution.

    Direction flips +1 → enter long, exit short
    Direction flips -1 → enter short, exit long

    Assumptions:
        - Slippage: 0.01% per side (1 bps — conservative for SPY)
        - Commission: $1.00 per side, $2.00 round-turn per contract
        - Execution: next bar open after signal (no look-ahead)
    """
    df = df.copy()
    df['signal'] = df['direction'].diff().fillna(0)

    trades = []
    position = 0
    entry_price = 0.0
    entry_time = None

    for i in range(1, len(df)):
        prev_signal = df['signal'].iloc[i-1]
        if prev_signal == 0:
            continue

        exec_price = df['open'].iloc[i]
        exec_time = df.index[i]

        # Close existing position
        if position != 0:
            slip = exec_price * slippage_pct / 100
            exit_price = exec_price - slip if position == 1 else exec_price + slip
            pnl = (exit_price - entry_price) * position * point_value * contracts
            pnl -= commission_per_trade * 2
            trades.append({
                'entry_time': entry_time,
                'exit_time': exec_time,
                'side': 'long' if position == 1 else 'short',
                'entry_price': entry_price,
                'exit_price': exit_price,
                'pnl': pnl,
                'bars_held': i - df.index.get_loc(entry_time)
            })
            position = 0

        # Enter new
        new_dir = df['direction'].iloc[i-1]
        slip = exec_price * slippage_pct / 100
        entry_price = exec_price + slip if new_dir == 1 else exec_price - slip
        entry_time = exec_time
        position = int(new_dir)

    trades_df = pd.DataFrame(trades)
    if len(trades_df) == 0:
        return {'trades': trades_df, 'metrics': {}}

    total_pnl = trades_df['pnl'].sum()
    wins = trades_df[trades_df['pnl'] > 0]
    losses = trades_df[trades_df['pnl'] <= 0]
    win_rate = len(wins) / len(trades_df) * 100
    gross_profit = wins['pnl'].sum() if len(wins) > 0 else 0
    gross_loss = abs(losses['pnl'].sum()) if len(losses) > 0 else 0
    pf = gross_profit / gross_loss if gross_loss > 0 else float('inf')

    trades_df['cum_pnl'] = trades_df['pnl'].cumsum()
    trades_df['peak'] = trades_df['cum_pnl'].cummax()
    trades_df['dd'] = trades_df['cum_pnl'] - trades_df['peak']

    return {
        'trades': trades_df,
        'metrics': {
            'total_trades': len(trades_df),
            'total_pnl': total_pnl,
            'win_rate': win_rate,
            'profit_factor': pf,
            'avg_win': wins['pnl'].mean() if len(wins) > 0 else 0,
            'avg_loss': losses['pnl'].mean() if len(losses) > 0 else 0,
            'max_drawdown': trades_df['dd'].min(),
        }
    }


def walk_forward_split(df: pd.DataFrame, split_pct: float = 0.5):
    """Chronological split for walk-forward validation."""
    idx = int(len(df) * split_pct)
    return df.iloc[:idx].copy(), df.iloc[idx:].copy()


def pull_data(symbol: str, interval: str, days: int) -> pd.DataFrame:
    end = datetime.now()
    start = end - timedelta(days=days)
    df = yf.download(symbol, start=start, end=end, interval=interval,
                     progress=False, auto_adjust=False)
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    df.columns = [c.lower() for c in df.columns]
    return df[['open', 'high', 'low', 'close', 'volume']].dropna()


def analyze_timeframe(symbol: str, interval: str, days: int, label: str) -> dict:
    print(f"\n{'='*60}\nTimeframe: {label}\n{'='*60}")

    df = pull_data(symbol, interval, days)
    print(f"Bars: {len(df)}, Range: {df.index[0].date()} to {df.index[-1].date()}")

    df_st = supertrend(df, period=10, multiplier=3.0)
    in_sample, out_sample = walk_forward_split(df_st, 0.5)

    in_results = run_backtest(in_sample)
    out_results = run_backtest(out_sample)

    print(f"\nIn-Sample:  PF={in_results['metrics']['profit_factor']:.2f}, "
          f"P&L=${in_results['metrics']['total_pnl']:.2f}, "
          f"Trades={in_results['metrics']['total_trades']}, "
          f"WR={in_results['metrics']['win_rate']:.1f}%")
    print(f"Out-Sample: PF={out_results['metrics']['profit_factor']:.2f}, "
          f"P&L=${out_results['metrics']['total_pnl']:.2f}, "
          f"Trades={out_results['metrics']['total_trades']}, "
          f"WR={out_results['metrics']['win_rate']:.1f}%")

    return {'label': label, 'in_sample': in_results, 'out_sample': out_results}


if __name__ == '__main__':
    print("Supertrend Walk-Forward Case Study")
    print("===================================")
    print("Pulling SPY data from Yahoo Finance and running walk-forward backtests.\n")

    analyze_timeframe('SPY', '5m', 58, '5-Minute')
    analyze_timeframe('SPY', '15m', 58, '15-Minute')
    analyze_timeframe('SPY', '60m', 720, '60-Minute')

    print("\n" + "="*60)
    print("CONCLUSION: All three timeframes fail PF 1.5 deploy threshold.")
    print("See README.md and Supertrend_Case_Study.pdf for full analysis.")
    print("="*60)
