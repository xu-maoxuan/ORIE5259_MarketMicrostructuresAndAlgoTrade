# B Deeper Optimization

This folder directly optimizes combined-strategy B:

- AMZN and GOOG keep the SpreadCompression idea, testing causal window, quantile, fixed, and z-score variants.
- INTC and MSFT keep the MPQ idea, testing fixed thresholds, dynamic thresholds, queue-confirmation modes, and small local MPQ ensembles.

Evaluation uses the first two-thirds of minutes as train and the last one-third as validation. Candidate selection is by train spread improvement, then reported on validation against the original B router.

Run from the repository root:

```bash
python final/b_deeper_optimization/run_b_deeper_optimization.py
```

Generated outputs:

- `REPORT.md`: headline train/validation findings.
- `tables/`: train, validation, full, per-asset, trigger/fallback, and candidate manifest tables.
- `figures/`: comparison bars plus compact dashboards and cumulative-vs-upper plots for selected candidates.
- `data/`: factor snapshots and per-minute execution details for selected candidates.
