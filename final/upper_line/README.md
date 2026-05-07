# Upper Line Benchmark

This folder contains the non-causal ceiling benchmark for the final milestone.

Run:

```bash
python final/upper_line/run_upper_line.py
```

Outputs:

- `data/`: per-minute upper-line execution detail and cumulative comparison data.
- `tables/`: full-sample and validation-split overall, per-asset, trigger/fallback, and ceiling tables.
- `figures/`: full-sample and validation-split compact dashboard and cumulative-vs-upper plots.
- `REPORT.md`: short benchmark summary.

Definition:

- BUY executes at the minimum `AskPrice_1` inside each minute.
- SELL executes at the maximum `BidPrice_1` inside each minute.
- TWAP remains the first tick of the minute.
- This strategy intentionally uses future information and is only a performance ceiling.

Scope note:

- `upper_line_cumulative_vs_upper.png` is the full 270-minute sample.
- `upper_line_validation_cumulative_vs_upper.png` is the last-1/3 validation split, matching files prefixed with `validation_` in strategy folders.
