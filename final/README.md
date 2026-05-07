# Final Milestone Workspace

This folder is the script-first workspace for final milestone work.

## Structure

- `common/`: reusable data, factor, validation, backtest, router, and output utilities.
- `upper_line/`: non-causal within-minute best bid/ask ceiling benchmark.
- `single_factor/`: standardized reproductions of milestone single-factor ideas.
- `combined_strategy/`: first simple signal-combination candidates from the work plan.
- `b_deeper_optimization/`: deeper optimization around strategy B's Spread/MPQ asset-aware structure.
- `creative_fusion/`: alternative signal-fusion ideas beyond the simple B router.
- `deep_fusion_research/`: iterative multi-factor fusion research with method diagnostics.

## Run

Run the upper-line benchmark:

```bash
python final/upper_line/run_upper_line.py
```

Run all single-factor reproductions:

```bash
python final/single_factor/run_all_single_factors.py
```

Run the combined strategy prototype:

```bash
python final/combined_strategy/run_combined_strategies.py
```

Run B-deeper optimization:

```bash
python final/b_deeper_optimization/run_b_deeper_optimization.py
```

Run creative fusion experiments:

```bash
python final/creative_fusion/run_creative_fusion.py
```

Run deep fusion research:

```bash
python final/deep_fusion_research/run_deep_fusion_research.py
```

All outputs stay under `final/`; raw CSV inputs are never modified.
Signal and strategy result bundles include cumulative comparison plots against TWAP baseline and the upper-line ceiling.
