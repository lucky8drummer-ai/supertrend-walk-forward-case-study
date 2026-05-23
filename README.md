# Supertrend Walk-Forward Case Study

A clean, reproducible demonstration of why walk-forward validation matters in systematic trading research.

**TL;DR:** The default Supertrend strategy (period 10, multiplier 3) loses money on SPY across all three timeframes tested (5min, 15min, 60min) in both in-sample and out-of-sample windows. Profit factor never exceeds 0.78. The lesson is not about Supertrend — it is about why every strategy claim deserves a walk-forward gate before a single dollar of capital is committed.

---

## Why This Case Study Exists

Search YouTube for "Supertrend strategy" and you will find hundreds of videos claiming the indicator produces consistent profits. Most of them show a chart with green arrows that look like wins and stop the analysis there.

That is not analysis. It is selection bias. The chart was chosen because the strategy happened to work on it. Run the same strategy on a different period, a different timeframe, or a different instrument and the green arrows look very different.

This repository does something simple: it tests Supertrend honestly. We use freely available SPY data, a standard configuration that anyone can reproduce, realistic commission and slippage assumptions, and a walk-forward split that holds out data for validation. Then we look at what actually happens.

---

## Setup

**Strategy:** Standard Supertrend, the same configuration as the default in TradingView and most public implementations:
- ATR period: 10
- Multiplier: 3.0
- Logic: long when direction flips up, short when direction flips down (stop-and-reverse, always in the market)

**Instrument:** SPY (SPDR S&P 500 ETF), pulled from Yahoo Finance — a free, publicly auditable data source.

**Timeframes tested:**

| Timeframe | Bars | Range |
|---|---|---|
| 5-Minute | ~3,120 | ~2 months |
| 15-Minute | ~1,040 | ~2 months |
| 60-Minute | ~3,431 | ~2 years |

**Execution assumptions:**
- Slippage: 0.01% per side (one basis point — conservative for SPY's tight spreads)
- Commission: $1.00 per trade per side ($2.00 round-turn)
- Execution: next-bar open after signal
- Position sizing: one share/contract per trade

**Walk-forward split:** A chronological 50/50 split. The first half is the in-sample window — where, in a real workflow, parameters would be tuned. The second half is out-of-sample — held back to test whether the strategy's edge survives on data it has never seen.

---

## Results

### Profit Factor by Timeframe

| Timeframe | In-Sample PF | Out-of-Sample PF | Verdict |
|---|---|---|---|
| 5-Minute | 0.78 | 0.17 | Fail / Catastrophic fail |
| 15-Minute | 0.64 | 0.54 | Fail / Fail |
| 60-Minute | 0.75 | 0.47 | Fail / Fail |

### Total P&L by Timeframe

| Timeframe | In-Sample | Out-of-Sample |
|---|---|---|
| 5-Minute | -$19 | -$106 |
| 15-Minute | -$22 | -$11 |
| 60-Minute | -$72 | -$171 |

### Detailed Metrics

| Metric | 5min IS | 5min OOS | 15min IS | 15min OOS | 60min IS | 60min OOS |
|---|---|---|---|---|---|---|
| Trades | 35 | 42 | 13 | 11 | 53 | 59 |
| Total P&L | -$19.08 | -$106.19 | -$21.97 | -$11.32 | -$71.74 | -$171.15 |
| Win Rate | 28.57% | 19.05% | 15.38% | 27.27% | 32.08% | 20.34% |
| Profit Factor | 0.78 | 0.17 | 0.64 | 0.54 | 0.75 | 0.47 |
| Avg Win | $6.59 | $2.78 | $19.48 | $4.47 | $12.36 | $12.81 |
| Avg Loss | -$3.40 | -$3.78 | -$5.54 | -$3.09 | -$7.83 | -$6.91 |
| Max DD | -$43.65 | -$102.57 | -$37.93 | -$17.21 | -$128.08 | -$207.48 |

*IS = in-sample. OOS = out-of-sample. Max DD = peak-to-trough drawdown.*

---

## What This Actually Means

### 1. The strategy has no edge.
Win rates between 19% and 32%. Profit factors between 0.17 and 0.78. The strategy loses money on every timeframe in every window. This is not bad luck or a difficult market period — it is consistent absence of edge across two years of out-of-sample data on the 60-minute timeframe.

### 2. Walk-forward validation caught it.
Even in-sample, none of the configurations passed a PF 1.5 deploy threshold. But notice what happened in the 5-minute window: the in-sample equity curve briefly went positive before turning over. A careless researcher who looked at only the first three weeks would have seen $20 of profit and concluded the strategy worked. The walk-forward split — showing both halves — eliminates that mistake.

### 3. More timeframes did not save it.
A common reflex when a strategy fails is to try another timeframe. The thinking goes: "Maybe Supertrend just needs the right context." All three timeframes here failed. Trying twenty more would not change the conclusion — it would just be parameter search disguised as exploration. Without a structural reason to expect the strategy to work, more tests are not analysis. They are hope.

### 4. The methodology matters more than the result.
The point of this exercise is not that Supertrend is bad. The point is that **any** strategy claim deserves this level of scrutiny before capital is committed. A clean backtest, a held-out window, honest assumptions, and a willingness to look at the result and say "no" — that is the bar. Strategies that survive this gate are the ones worth running. Strategies that do not, are not.

---

## What I Would Do Next

If a client brought me Supertrend and asked "why isn't it working," the answer would not be "tune the multiplier" or "try a different timeframe." The answer would be a methodology conversation:

- **Add a regime filter.** Supertrend is a trend-following strategy. It bleeds capital in chop. Test whether the strategy has edge in trend regimes (high ADX, EMA-stack confirmation) and only loses in flat ones.
- **Test on instruments where trend-following has structural edge.** SPY is mean-reverting over short timeframes. Try commodities, FX, or instruments with clear macro drivers.
- **Stop pretending stop-and-reverse is risk management.** A proper risk framework includes flat periods, position sizing as a function of confidence, daily drawdown caps, and force-close windows.
- **Or, accept the result.** Sometimes the right answer is that the strategy does not work and there is no way to fix it. Walking away from a losing idea is a skill.

---

## Reproducing These Results

```bash
# Install dependencies
pip install yfinance pandas numpy matplotlib

# Run the backtest
python supertrend_backtest.py

# Generate the charts
python make_charts.py
```

All data is pulled fresh from Yahoo Finance at runtime. Results may vary slightly as the data window shifts forward in time, but the methodology and conclusions are stable.

---

## File Structure

```
.
├── README.md                  # This file
├── supertrend_backtest.py     # Backtester + walk-forward logic
├── make_charts.py             # Visualization
└── Supertrend_Case_Study.pdf  # Full case study writeup
```

---

## About

I am a systematic trading developer specializing in TradingView, Pine Script, and Python automation for live broker execution. I run a live automated futures trading operation across multiple prop firm accounts, so I have debugged the problems that do not show up until real money is on the line.

If you have a TradingView strategy you want validated properly — or a strategy that already works and you want it running live on a broker with real risk controls — that is the work I do.

**Find me on Upwork:** [Justin M — Pine Script & Python Developer](https://www.upwork.com)

---

*License: MIT. Use freely. Attribution appreciated but not required.*
