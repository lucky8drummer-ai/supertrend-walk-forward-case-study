"""
Generate equity curve charts and comparison visualization
for the Supertrend case study.
"""
import pickle
import matplotlib.pyplot as plt
import matplotlib
import pandas as pd
import numpy as np

# Clean, professional style
matplotlib.rcParams['font.family'] = 'DejaVu Sans'
matplotlib.rcParams['axes.spines.top'] = False
matplotlib.rcParams['axes.spines.right'] = False

with open('/home/claude/backtest_results.pkl', 'rb') as f:
    results = pickle.load(f)


# ====================================================================
# CHART 1: Equity curves per timeframe (3 subplots)
# ====================================================================
fig, axes = plt.subplots(3, 1, figsize=(10, 11))
fig.suptitle('Supertrend on SPY: Equity Curves Across Timeframes\nWalk-Forward Split (50/50)',
             fontsize=14, fontweight='bold', y=0.995)

for ax, (tf_key, tf_data) in zip(axes, results.items()):
    in_trades = tf_data['in_sample']['trades']
    out_trades = tf_data['out_sample']['trades']

    if len(in_trades) > 0:
        in_eq = in_trades['pnl'].cumsum()
        ax.plot(in_trades['exit_time'], in_eq, color='#2563eb', linewidth=1.5,
                label=f'In-Sample (PF {tf_data["in_sample"]["metrics"]["profit_factor"]:.2f})')

    if len(out_trades) > 0:
        # Continue equity from where in-sample ended
        in_final = in_eq.iloc[-1] if len(in_trades) > 0 else 0
        out_eq = out_trades['pnl'].cumsum() + in_final
        ax.plot(out_trades['exit_time'], out_eq, color='#dc2626', linewidth=1.5,
                label=f'Out-of-Sample (PF {tf_data["out_sample"]["metrics"]["profit_factor"]:.2f})')

    ax.axhline(y=0, color='gray', linestyle='--', alpha=0.5, linewidth=0.8)

    # Mark the walk-forward split
    if len(in_trades) > 0:
        split_time = in_trades['exit_time'].iloc[-1]
        ax.axvline(x=split_time, color='black', linestyle=':', alpha=0.6, linewidth=1)
        ax.text(split_time, ax.get_ylim()[1] * 0.95, ' walk-forward split',
                fontsize=9, va='top', color='black', alpha=0.7)

    ax.set_title(f'{tf_data["label"]} Timeframe', fontsize=11, loc='left', fontweight='bold')
    ax.set_ylabel('Cumulative P&L ($)', fontsize=10)
    ax.legend(loc='best', fontsize=9, frameon=False)
    ax.grid(True, alpha=0.2)
    ax.tick_params(labelsize=9)

plt.tight_layout()
plt.savefig('/home/claude/chart_equity_curves.png', dpi=150, bbox_inches='tight', facecolor='white')
plt.close()
print("Saved: chart_equity_curves.png")


# ====================================================================
# CHART 2: PF comparison bar chart
# ====================================================================
fig, ax = plt.subplots(figsize=(9, 5))

tfs = ['5-Minute', '15-Minute', '60-Minute']
in_pfs = [results['5min']['in_sample']['metrics']['profit_factor'],
          results['15min']['in_sample']['metrics']['profit_factor'],
          results['60min']['in_sample']['metrics']['profit_factor']]
out_pfs = [results['5min']['out_sample']['metrics']['profit_factor'],
           results['15min']['out_sample']['metrics']['profit_factor'],
           results['60min']['out_sample']['metrics']['profit_factor']]

x = np.arange(len(tfs))
width = 0.35

bars1 = ax.bar(x - width/2, in_pfs, width, label='In-Sample', color='#2563eb', alpha=0.85)
bars2 = ax.bar(x + width/2, out_pfs, width, label='Out-of-Sample', color='#dc2626', alpha=0.85)

# Reference line at PF = 1.0 (breakeven) and 1.5 (typical deploy threshold)
ax.axhline(y=1.0, color='gray', linestyle='--', alpha=0.6, linewidth=1, label='Breakeven (PF = 1.0)')
ax.axhline(y=1.5, color='green', linestyle='--', alpha=0.4, linewidth=1, label='Typical deploy threshold (PF = 1.5)')

# Value labels on bars
for bars in [bars1, bars2]:
    for bar in bars:
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height + 0.02,
                f'{height:.2f}', ha='center', va='bottom', fontsize=10, fontweight='bold')

ax.set_xlabel('Timeframe', fontsize=11)
ax.set_ylabel('Profit Factor', fontsize=11)
ax.set_title('Profit Factor by Timeframe: In-Sample vs Out-of-Sample\nAll configurations fail the deploy threshold',
             fontsize=12, fontweight='bold', loc='left')
ax.set_xticks(x)
ax.set_xticklabels(tfs)
ax.legend(loc='upper right', fontsize=9, frameon=False)
ax.grid(True, alpha=0.2, axis='y')
ax.set_ylim(0, 2.0)

plt.tight_layout()
plt.savefig('/home/claude/chart_pf_comparison.png', dpi=150, bbox_inches='tight', facecolor='white')
plt.close()
print("Saved: chart_pf_comparison.png")


# ====================================================================
# CHART 3: P&L by timeframe
# ====================================================================
fig, ax = plt.subplots(figsize=(9, 5))

in_pnls = [results['5min']['in_sample']['metrics']['total_pnl'],
           results['15min']['in_sample']['metrics']['total_pnl'],
           results['60min']['in_sample']['metrics']['total_pnl']]
out_pnls = [results['5min']['out_sample']['metrics']['total_pnl'],
            results['15min']['out_sample']['metrics']['total_pnl'],
            results['60min']['out_sample']['metrics']['total_pnl']]

bars1 = ax.bar(x - width/2, in_pnls, width, label='In-Sample', color='#2563eb', alpha=0.85)
bars2 = ax.bar(x + width/2, out_pnls, width, label='Out-of-Sample', color='#dc2626', alpha=0.85)

ax.axhline(y=0, color='black', linestyle='-', linewidth=0.8)

for bars, vals in [(bars1, in_pnls), (bars2, out_pnls)]:
    for bar, v in zip(bars, vals):
        h = bar.get_height()
        offset = -10 if h < 0 else 5
        va = 'top' if h < 0 else 'bottom'
        ax.text(bar.get_x() + bar.get_width()/2., h + offset,
                f'${v:.0f}', ha='center', va=va, fontsize=10, fontweight='bold')

ax.set_xlabel('Timeframe', fontsize=11)
ax.set_ylabel('Total P&L ($)', fontsize=11)
ax.set_title('Total P&L by Timeframe: In-Sample vs Out-of-Sample\nAll configurations lose money in both windows',
             fontsize=12, fontweight='bold', loc='left')
ax.set_xticks(x)
ax.set_xticklabels(tfs)
ax.legend(loc='upper right', fontsize=9, frameon=False)
ax.grid(True, alpha=0.2, axis='y')

plt.tight_layout()
plt.savefig('/home/claude/chart_pnl_comparison.png', dpi=150, bbox_inches='tight', facecolor='white')
plt.close()
print("Saved: chart_pnl_comparison.png")

print("\nAll charts generated successfully.")
