# Combined Strategy Prototype

This folder implements simple combinations from the final milestone work plan.

Run from the project root:

```bash
python final/combined_strategy/run_combined_strategies.py
```

Current candidate families:

- MPQ global backbone.
- Asset-aware SpreadCompression/MPQ router.
- Layered routers with late-minute rescue.
- Vote-score combinations.
- Equal-weight z-score ensemble with asset-aware signal selection.

The script writes:

- `data/`: core factor data, per-minute execution details, and cumulative-vs-upper tables for full in-sample runs.
- `tables/`: full/train/validation candidate comparisons, per-asset tables, trigger/fallback tables, split metadata.
- `figures/`: candidate comparison charts, compact dashboards, and cumulative-vs-upper plots.
- `REPORT.md`: generated research summary.
