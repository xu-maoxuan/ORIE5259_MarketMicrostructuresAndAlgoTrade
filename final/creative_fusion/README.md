# Creative Fusion Signal Track

This folder is a self-contained idea track for signal fusion beyond the simple B strategy.

Run:

```bash
python final/creative_fusion/run_creative_fusion.py
```

The script:

- Loads the four fixed assets from the repo root.
- Builds causal features and rank-bucket normalized scores.
- Splits each asset by minute into first 2/3 train and last 1/3 validation.
- Calibrates score thresholds on train only.
- Evaluates B plus four creative fusion candidates.
- Writes `REPORT.md`, CSV tables, compact dashboards, cumulative-vs-upper figures, and execution-detail data.

Candidate set:

- `B AssetAware SpreadMPQ`: baseline comparator.
- `F1 RegimeGate MPQ Rescue`: regime-gated spread compression with late rescue rules.
- `F2 SoftRank Fusion Q75`: weighted rank-bucket normalized score fusion.
- `F3 Hierarchical Confirm Q65`: primary signal plus confirmation filter.
- `F4 TimePressure Rank Q72`: rank score with late-minute threshold relaxation.

All generated artifacts stay under this folder.
