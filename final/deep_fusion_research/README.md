# Deep Fusion Research

This folder expands the final milestone signal pool beyond one representative factor per idea.

Run from the project root:

```bash
python final/deep_fusion_research/run_deep_fusion_research.py
```

The script follows an iterative research loop:

1. Build a richer factor library across spread, fair-price, imbalance, opportunity, order-flow, and calmness ideas.
2. Try broad causal rank fusion.
3. Diagnose whether broad fusion dilutes strong families.
4. Try train-selected per-asset/per-side routing.
5. Try primary plus delayed secondary rescue from a different family.

Outputs:

- `tables/`: candidate diagnostics, method comparisons, selected signals, trigger/fallback tables.
- `figures/`: method comparison bars, compact dashboards, cumulative-vs-upper plots.
- `data/`: rich factor exports and validation execution details.
- `REPORT.md`: generated research notes and conclusions.
