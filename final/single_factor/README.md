# Single-Factor Reproduction

This folder converts milestone signal notebooks into reproducible Python scripts.

Each idea folder contains:

- `run_*.py`: end-to-end script for that signal.
- `data/`: gzipped slim factor data, per-minute execution details, and cumulative-vs-upper tables.
- `tables/`: sanity checks, quantile validation, backtest, trigger/fallback CSVs.
- `figures/`: factor plots, quantile validation plots, compact dashboards, cumulative-vs-upper plots.
- `REPORT.md`: generated summary of definitions and results.

Run everything from the project root:

```bash
python final/single_factor/run_all_single_factors.py
```

Run one idea:

```bash
python final/single_factor/mpq/run_mpq.py
```
