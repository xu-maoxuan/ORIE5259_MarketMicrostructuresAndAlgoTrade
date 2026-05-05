# Final Milestone Work Plan

This plan is based on:

- `proj_report/milestone1/upload/milestone1_report_v4_standalone.html`
- `proj_report/milestone1/upload/milestone1_slides.html`
- `proj_report/project_plan.md`, from `# Project Plan` onward
- Existing notebooks under `Signals/`
- Existing framework under `exec_framework/`

The goal is not to keep adding decorative signals. The goal is to turn the Milestone 1 signal exploration into one clear, robust, point-in-time final execution algorithm that can be rerun on both the current training data and the future out-of-sample files.

## 1. What Milestone 1 Already Established

### Strong signal families

| Family | Best current result | Main lesson | Final milestone role |
|---|---:|---|---|
| Spread cost-state | SpreadCompression_60s dynamic q90, spread improve about `0.0502` | Strong on AMZN/GOOG where spread varies; structurally near-zero on INTC/MSFT because spread is tick-constrained | Use as primary cost signal for AMZN/GOOG only, unless validation rejects it |
| Fair-price pressure | MPQ fixed, spread improve about `0.0256` | Cross-asset positive; microprice edge plus queue-pressure confirmation doubles base microprice improvement | Use as the main cross-asset directional backbone |
| Imbalance | BookSlope dynamic about `0.0275`; QueuePressure fixed about `0.0192` | Multiple independent book-state channels exist; threshold regime must match signal property | Use as candidate secondary or confirmation layer |

### Exploratory families

| Family | Milestone 1 result | Final milestone treatment |
|---|---|---|
| Intra-minute opportunity | Best-so-far dynamic about `0.0114`, unstable and asset-dependent | Test only as a late-minute or tie-break execution layer |
| Order-flow events | Cancel Depletion fixed about `0.0056`; quantile predictability but weak dollar edge | Test only as optional filter/confirmation, not standalone |
| Calmness | BUY often positive, SELL often negative | Test side-specific filter, especially BUY-side only; avoid symmetric gating unless validation supports it |

### Data facts that matter

Current training files cover 270 minutes from about 09:30 to 13:59 for each asset.

| Asset | Rows | Minutes | Mean spread | Spread uniqueness |
|---|---:|---:|---:|---:|
| AMZN | 175,338 | 270 | 0.1414 | 116 |
| GOOG | 100,048 | 270 | 0.3239 | 243 |
| INTC | 430,718 | 270 | 0.0125 | 7 |
| MSFT | 443,425 | 270 | 0.0124 | 8 |

This confirms the main structural split: AMZN/GOOG have exploitable spread variation; INTC/MSFT have high tick frequency but almost no spread-state variation.

## 2. Final Milestone Requirements Translated Into Work

The final work must produce:

- A finalized execution algorithm with unambiguous rules, parameters, and implementation.
- Deeper exploration of 1-3 strong ideas from Milestone 1, not a shallow expansion of many new weak ideas.
- A combined strategy, either by asset routing, signal combination, regime switching, or layered logic.
- Clear in-sample and out-of-sample performance tables for BUY, SELL, and SPREAD improvement by asset and overall.
- Clean plots and tables suitable for the final 2-page report and 18-minute presentation.
- Point-in-time feature/threshold computation with no future leakage.
- A clean, end-to-end automated workflow that can run again when OOS data arrives.

## 3. Core Research Direction

The recommended final direction is a two-layer research program:

1. Build a high-confidence asset-aware router from the strongest Milestone 1 signals.
2. Test whether a modest layered or score-based combination improves validation performance without introducing overfit.

This keeps depth on the strongest signals while still exploring different combination structures.

## 4. Candidate Final Algorithms

### Candidate A: Global MPQ Backbone

Purpose: establish a robust final baseline that is better than a fragile per-asset optimizer.

Rule:

- BUY: execute when `MicropriceEdge_1 >= 0.10` and `QueuePressure_30s >= 0`.
- SELL: execute when `MicropriceEdge_1 <= -0.10` and `QueuePressure_30s <= 0`.
- Fallback: `last`.

Why keep it:

- Milestone 1 showed 4/4 assets positive.
- Fixed threshold tied dynamic on spread improvement and is more interpretable.
- This is the cleanest "single algorithm" candidate.

### Candidate B: Asset-Aware Router

Purpose: use the structural split discovered in Milestone 1.

Initial rule:

- AMZN/GOOG: use `SpreadCompression_60s` with strict dynamic q90 threshold.
- INTC/MSFT: use MPQ fixed.
- Fallback: `last`.

Why this is promising:

- It uses spread where spread has real variation.
- It avoids forcing a spread strategy onto tick-constrained assets.
- It is simple enough to defend in a final presentation.

Risk:

- Per-asset routing can look like overfit unless selected using train/validation discipline.

### Candidate C: Layered Router With Secondary Rescue Signal

Purpose: reduce harmful fallback while preserving primary signal quality.

Initial rule:

- For AMZN/GOOG, try SpreadCompression first.
- If no primary trigger after a late-minute cutoff, allow MPQ or BookSlope if directional pressure agrees.
- For INTC/MSFT, try MPQ first.
- If no MPQ trigger after a late-minute cutoff, allow BookSlope dynamic or QueuePressure fixed if direction agrees.
- If still no trigger, fallback to `last`.

Parameters to test:

- Late-minute cutoff: 50%, 67%, 75% of minute progress.
- Secondary signal choice: MPQ only, BookSlope only, MPQ OR BookSlope.

Why this is worth testing:

- Milestone 1 repeatedly found that fallback artifacts can dominate.
- A controlled rescue layer may reduce forced last-tick executions without relaxing the primary signal too much.

Risk:

- "Earliest of multiple signals" can lower execution quality if it admits noisy triggers.
- Must separately decompose signal-triggered minutes vs fallback minutes.

### Candidate D: Small Score/Voting Model

Purpose: test signal-level combination without building an opaque ML model.

Possible BUY score:

```text
BuyScore =
  w_spread * rank_past(SpreadCompression_60s)
+ w_mpq    * MPQ_BuyConfirm
+ w_bs     * rank_past(BookSlopeImbalance_5)
+ w_qp     * rank_past(QueuePressure_30s)
```

SELL score uses the corresponding negative-direction ranks/signals.

Constraints:

- Use only a small nonnegative weight grid.
- Use past-only rolling or expanding ranks, shifted by one tick.
- Tune weights on development training only.
- Select only if validation clearly improves and per-asset behavior remains stable.

Default expectation:

- This is a research candidate, not the default final answer. If it only marginally improves in-sample, reject it.

## 5. Development Split and Validation Protocol

Because official OOS data arrives late, current data should be split internally during development.

Primary split:

- Development train: first two-thirds of minutes, about 09:30-12:29.
- Development validation: last one-third of minutes, about 12:30-13:59.

Robustness checks:

- Walk-forward slices: train on earlier windows, validate on later contiguous windows.
- Per-asset validation, not just overall validation.
- Trigger/fallback decomposition for each asset and side.
- Fallback-only vs signal-triggered improvement decomposition.

Final reporting protocol:

- After the final algorithm is frozen, report current full training files as in-sample.
- When OOS files arrive, run the exact same frozen code and report OOS without retuning.

## 6. Signal Deepening Tasks

### SpreadCompression deepening

Focus assets:

- AMZN
- GOOG

Parameter grid:

- Past median window: 30s, 60s, 120s.
- Dynamic quantile: q80, q85, q90, q95.
- Dynamic threshold window: 180s, 300s, 600s.
- Strict vs deadline-relaxed.

Decision:

- Keep strict dynamic q90 if it remains validation-best or near-best with higher stability.
- Reject DDL if the trigger-rate gain costs too much spread improvement.
- Never interpret INTC/MSFT spread result as real alpha unless signal-triggered minutes show improvement.

### MPQ deepening

Focus assets:

- All four assets.

Parameter grid:

- MicropriceEdge fixed threshold: 0.05, 0.10, 0.15.
- QueuePressure window: 10s, 30s, 60s.
- Confirmation gate: strict sign gate vs small soft gate.
- Fixed vs dynamic threshold only as a stability check.

Decision:

- Prefer fixed if validation spread is tied with dynamic.
- Require BUY and SELL to both remain reasonable.
- Check whether threshold should be symmetric or side-specific.

### Imbalance deepening

Signals:

- QueuePressure fixed.
- BookSlope dynamic.
- WDI dynamic only as a weaker reference.

Tasks:

- Correlation and overlap analysis against MPQ.
- Trigger overlap: how often does BookSlope catch minutes MPQ misses?
- Conditional improvement: does BookSlope improve MPQ fallback minutes?

Decision:

- Use imbalance as secondary layer only if it adds validation improvement beyond MPQ and does not degrade SELL.

### Exploratory filter deepening

Signals:

- EventCalmScore.
- QuoteAge.
- CancelDepletionPressure or another representative order-flow event signal.
- Best-so-far opportunity edge.

Treatment:

- Do not use as standalone final algorithm.
- Test as BUY-only calmness filter if it improves BUY without damaging spread.
- Test opportunity edge as late-minute rescue only.
- Reject if validation shows sell-side asymmetry or trigger/fallback artifacts.

## 7. Engineering Plan

### New notebook

Create:

```text
Signals/Final/final_strategy_execution.ipynb
```

Notebook sections:

1. Final strategy objective and Milestone 1 carry-over.
2. Data loading, train/validation split, and sanity checks.
3. Reusable factor computation functions.
4. Reproduce key Milestone 1 baselines.
5. Candidate A: MPQ global.
6. Candidate B: asset-aware router.
7. Candidate C: layered router.
8. Candidate D: score/voting model.
9. Validation comparison and final selection.
10. Frozen final algorithm.
11. Full in-sample run.
12. OOS run hook for future data.
13. Final tables and plots for report.

### Reusable code

If the final router can be contained cleanly in the notebook, keep it there to avoid unnecessary framework changes.

Modify `exec_framework` only if needed for reusable functionality such as:

- `run_router_experiment(asset_frames, specs_by_asset)`
- custom per-minute trigger priority logic
- signal-vs-fallback decomposition tables

If modified, update `exec_framework/README.md` or `exec_framework/FRAMEWORK_DETAIL.md` and run smoke checks on all four assets.

### Output artifacts

Recommended output folder:

```text
proj_report/final_milestone/
```

Expected files later:

- `final_milestone_work_plan.md`
- `final_strategy_result_summary.md`
- `results/final_overall_comparison.csv`
- `results/final_per_asset_comparison.csv`
- `results/final_trigger_fallback.csv`
- `figures/final_compact_dashboard.png`
- `figures/final_per_asset_detail_*.png`

## 8. Final Algorithm Selection Criteria

Primary metric:

- Validation `Spread_ImproveMean`, because it combines buy and sell execution quality.

Required checks:

- Overall validation spread improvement is positive and competitive with Milestone 1 best signals.
- Per-asset spread improvement is not driven by one asset only.
- BUY and SELL do not show severe asymmetry unless explicitly justified.
- Trigger rate is not degenerate: avoid near 0% and near 100% unless mechanism supports it.
- Fallback does not dominate the result.
- Signal-triggered minutes show real improvement, not just fallback artifacts.
- Dynamic thresholds are past-only and shifted.
- No full-sample quantile fill in causal backtests.

Tie-breakers:

- Simpler rule wins over complex rule.
- Stable per-asset behavior wins over higher but concentrated overall result.
- Fixed threshold wins over dynamic if performance is tied and the signal is already composite.

## 9. Main Risks and Controls

| Risk | Why it matters | Control |
|---|---|---|
| Overfitting per-asset routes | Asset-aware routing can memorize Milestone 1 | Use train/validation selection and freeze before OOS |
| Fallback artifact | Last-tick fallback can mimic alpha in trending periods | Report signal-triggered vs fallback decomposition |
| Tick-size compression | INTC/MSFT dollar edge is tiny even with directional signal | Judge relative stability and avoid spread-only logic |
| Dynamic threshold leakage | Rolling thresholds can accidentally see current/future data | Use rolling/expanding history with `shift(1)` and no global fill |
| SELL-side degradation | Several calmness/order-flow signals helped BUY but hurt SELL | Test BUY and SELL separately; allow side-specific filters |
| Too many model choices | Final result can become a maze | Limit final candidates and predefine rejection criteria |

## 10. Immediate Next Steps

1. Create `Signals/Final/final_strategy_execution.ipynb`.
2. Extract or reimplement clean factor functions for SpreadCompression, MPQ, QueuePressure, BookSlope, and selected filters.
3. Add a development train/validation splitter based on minute time.
4. Reproduce the main Milestone 1 baselines inside the final notebook as a regression check.
5. Implement Candidate A and Candidate B first.
6. Add Candidate C only after fallback decomposition is available.
7. Add Candidate D only if A/B/C leave clear room for improvement.
8. Freeze the final algorithm before OOS data arrives.

## 11. Expected Final Narrative

The likely final story should be:

- Milestone 1 found that market microstructure signals work, but only when the signal mechanism matches the asset's microstructure.
- Spread compression is excellent for wide-spread assets but structurally weak for tick-constrained assets.
- MPQ is the robust cross-asset directional backbone.
- Imbalance can add value as a secondary layer if it covers MPQ's missed minutes.
- Exploratory signals taught us where prediction fails to become execution edge, so they are used only as cautious filters.
- The final algorithm is therefore not a single magic factor, but a disciplined asset-aware execution system with point-in-time rules and OOS-ready code.

