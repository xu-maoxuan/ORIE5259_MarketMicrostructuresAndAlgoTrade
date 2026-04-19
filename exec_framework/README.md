# exec_framework

Factor-first execution backtest framework (TWAP baseline vs adaptive).

Detailed framework spec: `FRAMEWORK_DETAIL.md`.

## Core idea

You design/compute factor columns yourself.  
The framework only needs standard factor columns to run:

- `buy_signal_col`, `buy_threshold_col`, `buy_op`
- `sell_signal_col`, `sell_threshold_col`, `sell_op`

Then one function call returns:

- per-asset backtest results
- overall (all-assets) TWAP-vs-adaptive summary
- trigger/fallback rates
- compact dashboard plots

## Improvement sign convention

All improvement outputs are aligned to **"higher is better"**:

- BUY improvement = `TWAP - Adaptive` (adaptive buys cheaper -> positive)
- SELL improvement = `Adaptive - TWAP` (adaptive sells higher -> positive)
- SPREAD improvement = `TWAP_spread - Adaptive_spread` (adaptive spread is tighter -> positive)

## Quick Multi-Asset Example

```python
from exec_framework import run_factor_experiment, plot_compact_dashboard

# asset_frames: dict[str, DataFrame], already containing factor/threshold columns.
res = run_factor_experiment(
    asset_frames=asset_frames,
    factor_name="OBI Dynamic",
    buy_signal_col="OBI_5",
    buy_threshold_col="OBI_BuyDynThreshold",
    buy_op="<=",
    sell_signal_col="OBI_5",
    sell_threshold_col="OBI_SellDynThreshold",
    sell_op=">=",
    fallback="last",
    minute_col="Minute",
)

print(res.per_asset_table)   # AMZN/GOOG/INTC/MSFT each
print(res.overall_table)     # aggregated across all assets
plot_compact_dashboard(res)
```
