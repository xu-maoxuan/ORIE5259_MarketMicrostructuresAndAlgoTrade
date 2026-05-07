# B Deeper Optimization Report

## Objective

Directly optimize combined-strategy B while preserving its asset-aware structure: AMZN/GOOG use SpreadCompression variants; INTC/MSFT use MPQ variants.

All rolling thresholds and z-scores are causal: current-tick decisions use shifted prior observations.

## Candidate Search

- Spread axis: 30s/60s/120s median windows, q80/q85/q90/q95 dynamic thresholds, fixed 0.05, and a 60s causal z-score variant.
- MPQ axis: fixed 0.05/0.10/0.15/0.20, dynamic q80/q85/q90, strict/soft/no queue confirmation, and MPQ+Queue+BookSlope local ensembles.
- Evaluation split: first 2/3 minutes train, last 1/3 validation for each asset.

## Train Selection

Best train candidate: `SpreadBase + MPQSoft DynQ90` with train spread improvement `0.062028`.
Validation spread improvement for that train-selected candidate: `0.040833`.
Baseline B validation spread improvement: `0.039250`.
Validation delta versus B: `0.001583`.

## Validation Top Candidates

| Experiment                       |   Buy_Adaptive |   Sell_Adaptive |   Spread_Adaptive |   Buy_Improve |   Sell_Improve |   Spread_Improve |
|:---------------------------------|---------------:|----------------:|------------------:|--------------:|---------------:|-----------------:|
| SpreadBase + MPQSoft DynQ90      |        212.216 |         212.164 |         0.05275   |     0.0188333 |      0.022     |        0.0408333 |
| SpreadBase + MPQQueueBook EnsQ90 |        212.217 |         212.164 |         0.0529722 |     0.0186389 |      0.0219722 |        0.0406111 |
| SpreadBase + MPQSoft DynQ85      |        212.217 |         212.163 |         0.0531389 |     0.0187222 |      0.0217222 |        0.0404444 |
| SpreadBase + MPQSoft T20         |        212.217 |         212.163 |         0.0532778 |     0.0186111 |      0.0216944 |        0.0403056 |
| SpreadBase + MPQQueueBook EnsQ85 |        212.217 |         212.164 |         0.0533889 |     0.0184167 |      0.0217778 |        0.0401944 |
| SpreadBase + MPQSoft DynQ80      |        212.217 |         212.163 |         0.0536944 |     0.0183611 |      0.0215278 |        0.0398889 |
| SpreadBase + MPQSoft T15         |        212.217 |         212.163 |         0.0539444 |     0.0183056 |      0.0213333 |        0.0396389 |
| SpreadWin120s Q95 + MPQBase      |        212.21  |         212.156 |         0.0539722 |     0.0254444 |      0.0141667 |        0.0396111 |

## Validation Per-Asset: Baseline vs Train Pick

| Experiment                      | Asset   |   Buy_ImproveMean |   Sell_ImproveMean |   Spread_ImproveMean |
|:--------------------------------|:--------|------------------:|-------------------:|---------------------:|
| B Baseline AssetAware SpreadMPQ | AMZN    |        0.0244444  |         0.0246667  |           0.0491111  |
| B Baseline AssetAware SpreadMPQ | GOOG    |        0.0421111  |         0.0557778  |           0.0978889  |
| B Baseline AssetAware SpreadMPQ | INTC    |        0.00311111 |         0.00266667 |           0.00577778 |
| B Baseline AssetAware SpreadMPQ | MSFT    |        0.00233333 |         0.00188889 |           0.00422222 |
| SpreadBase + MPQSoft DynQ90     | AMZN    |        0.0244444  |         0.0246667  |           0.0491111  |
| SpreadBase + MPQSoft DynQ90     | GOOG    |        0.0421111  |         0.0557778  |           0.0978889  |
| SpreadBase + MPQSoft DynQ90     | INTC    |        0.00488889 |         0.00333333 |           0.00822222 |
| SpreadBase + MPQSoft DynQ90     | MSFT    |        0.00388889 |         0.00422222 |           0.00811111 |

## Validation Trigger/Fallback: Baseline vs Train Pick

| Side   | Asset   |   NTrades |   TriggerCount |   FallbackCount |   TriggerRate |   FallbackRate | Experiment                      |
|:-------|:--------|----------:|---------------:|----------------:|--------------:|---------------:|:--------------------------------|
| BUY    | AMZN    |        90 |             82 |               8 |      0.911111 |      0.0888889 | B Baseline AssetAware SpreadMPQ |
| SELL   | AMZN    |        90 |             82 |               8 |      0.911111 |      0.0888889 | B Baseline AssetAware SpreadMPQ |
| BUY    | GOOG    |        90 |             77 |              13 |      0.855556 |      0.144444  | B Baseline AssetAware SpreadMPQ |
| SELL   | GOOG    |        90 |             77 |              13 |      0.855556 |      0.144444  | B Baseline AssetAware SpreadMPQ |
| BUY    | INTC    |        90 |             64 |              26 |      0.711111 |      0.288889  | B Baseline AssetAware SpreadMPQ |
| SELL   | INTC    |        90 |             63 |              27 |      0.7      |      0.3       | B Baseline AssetAware SpreadMPQ |
| BUY    | MSFT    |        90 |             72 |              18 |      0.8      |      0.2       | B Baseline AssetAware SpreadMPQ |
| SELL   | MSFT    |        90 |             82 |               8 |      0.911111 |      0.0888889 | B Baseline AssetAware SpreadMPQ |
| BUY    | AMZN    |        90 |             82 |               8 |      0.911111 |      0.0888889 | SpreadBase + MPQSoft DynQ90     |
| SELL   | AMZN    |        90 |             82 |               8 |      0.911111 |      0.0888889 | SpreadBase + MPQSoft DynQ90     |
| BUY    | GOOG    |        90 |             77 |              13 |      0.855556 |      0.144444  | SpreadBase + MPQSoft DynQ90     |
| SELL   | GOOG    |        90 |             77 |              13 |      0.855556 |      0.144444  | SpreadBase + MPQSoft DynQ90     |
| BUY    | INTC    |        90 |             49 |              41 |      0.544444 |      0.455556  | SpreadBase + MPQSoft DynQ90     |
| SELL   | INTC    |        90 |             51 |              39 |      0.566667 |      0.433333  | SpreadBase + MPQSoft DynQ90     |
| BUY    | MSFT    |        90 |             59 |              31 |      0.655556 |      0.344444  | SpreadBase + MPQSoft DynQ90     |
| SELL   | MSFT    |        90 |             72 |              18 |      0.8      |      0.2       | SpreadBase + MPQSoft DynQ90     |

## Saved Candidate Bundles

- `B Baseline AssetAware SpreadMPQ`
- `SpreadBase + MPQSoft DynQ90`
- `SpreadBase + MPQQueueBook EnsQ90`
- `SpreadBase + MPQSoft DynQ85`

## Interpretation Notes

- Positive improvement is better: BUY = TWAP - Adaptive, SELL = Adaptive - TWAP, SPREAD = TWAP_spread - Adaptive_spread.
- Candidate selection is deliberately train-first; validation is the honest out-of-sample check.
- Trigger rates near zero or one should be inspected in `tables/validation_trigger_fallback.csv` before trusting a variant.
