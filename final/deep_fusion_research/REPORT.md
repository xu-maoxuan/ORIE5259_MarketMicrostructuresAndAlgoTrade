# Deep Fusion Research

## Research Loop

Method 1: broad all-family rank fusion. This tests whether many weak signals can be averaged after causal rank normalization.

Method 2: train-selected per-asset/per-side router. This lets each asset and side choose the strongest candidate from the expanded idea-family pool.

Method 3: primary plus late secondary rescue. This uses the train-selected primary first, then allows the best different-family signal after 67% of the minute.

Method 4: B-anchored small-asset replacement. After Method 1/2/3 showed that replacing AMZN/GOOG spread hurts, this keeps B on AMZN/GOOG and only swaps INTC/MSFT to MPQ soft dynamic signals.

Method 5: B-anchored small-asset MPQ with WDI late rescue. This tests whether a different imbalance family can help small assets only after the minute is late.

Method 6: robust large-asset spread expert plus small-asset MPQ/WDI. This keeps the Method 5 small-asset fusion, but allows AMZN/GOOG to replace B's spread anchor only when a spread expert is stable across two internal train subperiods.

Method 7: confirmed spread deadline router. This keeps spread as the large-asset main signal, requires MPQ/WDI auxiliary confirmation in the early part of a minute, then releases the plain spread anchor after the deadline.

Method 8: large-anchor small weighted expert vote. This preserves the large-asset spread anchor and blends several small-asset experts with train-improvement weights instead of a hard priority order.

Method 9: train-IC predictive urgency rescue. This learns per-asset/per-side factor weights from train Spearman IC to within-minute adverse price movement, then uses the weighted urgency state as a rescue after half of the minute.

The loop stops at the best validation method because the remaining obvious changes are mostly controlled parameter tuning rather than new fusion logic.

## Headline

B validation spread improvement: `0.039250`.
Best validation method: `M9 TrainIC PredictiveUrgency Rescue` with `0.043222`.
Validation lift versus B: `0.003972`.

## Validation Overall

| Experiment                                 |   Buy_Adaptive |   Sell_Adaptive |   Spread_Adaptive |   Buy_Improve |   Sell_Improve |   Spread_Improve |
|:-------------------------------------------|---------------:|----------------:|------------------:|--------------:|---------------:|-----------------:|
| B Baseline AssetAware SpreadMPQ            |        212.217 |         212.163 |         0.0543333 |    0.018      |      0.02125   |        0.03925   |
| M1 Broad Rank Fusion Q75                   |        212.226 |         212.154 |         0.07175   |    0.00938889 |      0.0124444 |        0.0218333 |
| M1 Broad Rank Fusion Q85                   |        212.22  |         212.157 |         0.0628889 |    0.0153333  |      0.0153611 |        0.0306944 |
| M2 TrainSelected PerSide                   |        212.219 |         212.159 |         0.0596667 |    0.0165     |      0.0174167 |        0.0339167 |
| M3 Primary + Late Secondary                |        212.218 |         212.161 |         0.0576389 |    0.017      |      0.0189444 |        0.0359444 |
| M4 BAnchor Small MPQSoftQ90                |        212.217 |         212.164 |         0.0526389 |    0.0188056  |      0.0221389 |        0.0409444 |
| M5 BAnchor Small MPQSoft + WDI Rescue      |        212.217 |         212.164 |         0.0525833 |    0.0188056  |      0.0221944 |        0.041     |
| M6 RobustLarge Spread + Small MPQWDI       |        212.218 |         212.165 |         0.0531111 |    0.0176667  |      0.0228056 |        0.0404722 |
| M7 ConfirmedSpread Deadline + Small MPQWDI |        212.217 |         212.158 |         0.0589444 |    0.0185278  |      0.0161111 |        0.0346389 |
| M8 LargeAnchor Small WeightedVote          |        212.217 |         212.164 |         0.0530833 |    0.0183611  |      0.0221389 |        0.0405    |
| M9 TrainIC PredictiveUrgency Rescue        |        212.215 |         212.164 |         0.0503611 |    0.02075    |      0.0224722 |        0.0432222 |

## Train Overall

| Experiment                                 |   Buy_Adaptive |   Sell_Adaptive |   Spread_Adaptive |   Buy_Improve |   Sell_Improve |   Spread_Improve |
|:-------------------------------------------|---------------:|----------------:|------------------:|--------------:|---------------:|-----------------:|
| B Baseline AssetAware SpreadMPQ            |        214.08  |         214.017 |         0.0622083 |     0.0368889 |     0.0237361  |        0.060625  |
| M1 Broad Rank Fusion Q75                   |        214.098 |         214.003 |         0.095125  |     0.0186667 |     0.00904167 |        0.0277083 |
| M1 Broad Rank Fusion Q85                   |        214.099 |         214.003 |         0.0961667 |     0.0172222 |     0.00944444 |        0.0266667 |
| M2 TrainSelected PerSide                   |        214.074 |         214.02  |         0.0536389 |     0.0426667 |     0.0265278  |        0.0691944 |
| M3 Primary + Late Secondary                |        214.073 |         214.02  |         0.0525694 |     0.0435833 |     0.0266806  |        0.0702639 |
| M4 BAnchor Small MPQSoftQ90                |        214.079 |         214.018 |         0.0609028 |     0.0373333 |     0.0245972  |        0.0619306 |
| M5 BAnchor Small MPQSoft + WDI Rescue      |        214.079 |         214.018 |         0.0609306 |     0.0373056 |     0.0245972  |        0.0619028 |
| M6 RobustLarge Spread + Small MPQWDI       |        214.076 |         214.019 |         0.05725   |     0.0405694 |     0.0250139  |        0.0655833 |
| M7 ConfirmedSpread Deadline + Small MPQWDI |        214.077 |         214.007 |         0.0697639 |     0.0393611 |     0.0137083  |        0.0530694 |
| M8 LargeAnchor Small WeightedVote          |        214.079 |         214.018 |         0.0606667 |     0.0375694 |     0.0245972  |        0.0621667 |
| M9 TrainIC PredictiveUrgency Rescue        |        214.079 |         214.019 |         0.0595556 |     0.0380417 |     0.0252361  |        0.0632778 |

## Validation Per-Asset Spread Improvement

| Asset   |   B Baseline AssetAware SpreadMPQ |   M1 Broad Rank Fusion Q75 |   M1 Broad Rank Fusion Q85 |   M2 TrainSelected PerSide |   M3 Primary + Late Secondary |   M4 BAnchor Small MPQSoftQ90 |   M5 BAnchor Small MPQSoft + WDI Rescue |   M6 RobustLarge Spread + Small MPQWDI |   M7 ConfirmedSpread Deadline + Small MPQWDI |   M8 LargeAnchor Small WeightedVote |   M9 TrainIC PredictiveUrgency Rescue |
|:--------|----------------------------------:|---------------------------:|---------------------------:|---------------------------:|------------------------------:|------------------------------:|----------------------------------------:|---------------------------------------:|---------------------------------------------:|------------------------------------:|--------------------------------------:|
| AMZN    |                        0.0491111  |                 0.0252222  |                 0.0384444  |                 0.0393333  |                    0.0412222  |                    0.0491111  |                              0.0491111  |                             0.0425556  |                                   0.0395556  |                           0.0491111 |                            0.0518889  |
| GOOG    |                        0.0978889  |                 0.0543333  |                 0.0736667  |                 0.0802222  |                    0.0861111  |                    0.0978889  |                              0.0978889  |                             0.102333   |                                   0.082      |                           0.0978889 |                            0.104444   |
| INTC    |                        0.00577778 |                 0.005      |                 0.00633333 |                 0.00788889 |                    0.008      |                    0.00866667 |                              0.00877778 |                             0.00877778 |                                   0.00877778 |                           0.008     |                            0.00866667 |
| MSFT    |                        0.00422222 |                 0.00277778 |                 0.00433333 |                 0.00822222 |                    0.00844444 |                    0.00811111 |                              0.00822222 |                             0.00822222 |                                   0.00822222 |                           0.007     |                            0.00788889 |

## Selected Primary/Secondary Signals

| Asset   | Side   | Primary                    | PrimaryFamily   | Secondary            | SecondaryFamily   |
|:--------|:-------|:---------------------------|:----------------|:---------------------|:------------------|
| AMZN    | BUY    | SpreadCompression 60s Q95  | spread          | BookSlope Q90        | imbalance         |
| AMZN    | SELL   | SpreadCompression 30s Q90  | spread          | BookSlope Q90        | imbalance         |
| GOOG    | BUY    | SpreadCompression 30s Q95  | spread          | RollingQuoteEdge Q80 | opportunity       |
| GOOG    | SELL   | SpreadCompression 120s Q90 | spread          | MPQ Soft Q90         | fairprice         |
| INTC    | BUY    | WDI5 Q90                   | imbalance       | MPQ Soft Q90         | fairprice         |
| INTC    | SELL   | MPQ Soft Q90               | fairprice       | OBI1 Q90             | imbalance         |
| MSFT    | BUY    | WDI5 Q90                   | imbalance       | MPQ Strict Fixed010  | fairprice         |
| MSFT    | SELL   | MPQ Soft Q90               | fairprice       | ResearchRank Q85     | fusion            |

## Robust Large-Asset Spread Selection

| Asset   | Side   | Selected                   | Reason                               |   TrainHalf1Improve |   TrainHalf2Improve |   StableImprove |   MeanImprove |   RobustScore |   AnchorRobustScore |
|:--------|:-------|:---------------------------|:-------------------------------------|--------------------:|--------------------:|----------------:|--------------:|--------------:|--------------------:|
| AMZN    | BUY    | SpreadCompression 60s Q95  | robust_score_beats_or_matches_anchor |           0.0385556 |           0.0636667 |       0.0385556 |     0.0511111 |    0.0322778  |          0.0169722  |
| AMZN    | SELL   | SpreadCompression 120s Q95 | robust_score_beats_or_matches_anchor |           0.0553333 |           0.0152222 |       0.0152222 |     0.0352778 |    0.00519444 |         -0.00144444 |
| GOOG    | BUY    | SpreadCompression 60s Q90  | robust_score_beats_or_matches_anchor |           0.111556  |           0.0887778 |       0.0887778 |     0.100167  |    0.0830833  |          0.0830833  |
| GOOG    | SELL   | SpreadCompression 120s Q80 | robust_score_beats_or_matches_anchor |           0.062     |           0.0508889 |       0.0508889 |     0.0564444 |    0.0481111  |          0.0230833  |

## Small-Asset Weighted Vote Components

| Asset   | Side   | Family    | Candidate                 |    Weight |   TrainImprove |   ValidationImproveDiagnostic |   TrainTriggerRate |
|:--------|:-------|:----------|:--------------------------|----------:|---------------:|------------------------------:|-------------------:|
| INTC    | BUY    | imbalance | WDI5 Q90                  | 0.376471  |    0.00533333  |                   0.00411111  |           0.688889 |
| INTC    | BUY    | fairprice | MPQ Soft Q90              | 0.372549  |    0.00527778  |                   0.00488889  |           0.855556 |
| INTC    | BUY    | orderflow | PassiveFlow Q90           | 0.25098   |    0.00355556  |                   0.00222222  |           0.705556 |
| INTC    | SELL   | fairprice | MPQ Soft Q90              | 0.471698  |    0.00416667  |                   0.00377778  |           0.711111 |
| INTC    | SELL   | imbalance | OBI1 Q90                  | 0.433962  |    0.00383333  |                   0.00377778  |           0.883333 |
| INTC    | SELL   | orderflow | PassiveFlow Q90           | 0.0943396 |    0.000833333 |                   0.000555556 |           0.677778 |
| MSFT    | BUY    | imbalance | WDI5 Q90                  | 0.378549  |    0.00666667  |                   0.00388889  |           0.811111 |
| MSFT    | BUY    | fairprice | MPQ Strict Fixed010       | 0.37224   |    0.00655556  |                   0.00277778  |           0.738889 |
| MSFT    | BUY    | orderflow | PassiveFlow Q90           | 0.249211  |    0.00438889  |                   0.000888889 |           0.7      |
| MSFT    | SELL   | fairprice | MPQ Soft Q90              | 0.609756  |    0.00416667  |                   0.00433333  |           0.9      |
| MSFT    | SELL   | imbalance | WDI5 Q90                  | 0.349593  |    0.00238889  |                   0.00366667  |           0.744444 |
| MSFT    | SELL   | spread    | SpreadCompression 60s Q85 | 0.0406504 |    0.000277778 |                  -0.000111111 |           0.877778 |

## Predictive Urgency Components

| Asset   | Side   | Factor                            | DirectionForUrgency   |   Weight |   SpearmanIC |     AbsIC |
|:--------|:-------|:----------------------------------|:----------------------|---------:|-------------:|----------:|
| AMZN    | BUY    | ExecutionPressure_30s             | low                   | 0.319534 |   -0.120205  | 0.120205  |
| AMZN    | BUY    | BookSlopeImbalance_5              | high                  | 0.258925 |    0.0974046 | 0.0974046 |
| AMZN    | BUY    | NewOrderReplenishmentPressure_30s | high                  | 0.230748 |    0.0868047 | 0.0868047 |
| AMZN    | BUY    | QueuePressure_30s                 | high                  | 0.190792 |    0.0717735 | 0.0717735 |
| AMZN    | SELL   | ExecutionPressure_30s             | high                  | 0.359216 |    0.172039  | 0.172039  |
| AMZN    | SELL   | NewOrderReplenishmentPressure_30s | low                   | 0.218949 |   -0.104861  | 0.104861  |
| AMZN    | SELL   | BookSlopeImbalance_5              | low                   | 0.214196 |   -0.102585  | 0.102585  |
| AMZN    | SELL   | QueuePressure_30s                 | low                   | 0.207639 |   -0.0994444 | 0.0994444 |
| GOOG    | BUY    | BookSlopeImbalance_5              | high                  | 0.266148 |    0.101952  | 0.101952  |
| GOOG    | BUY    | OBI_5                             | high                  | 0.258256 |    0.0989292 | 0.0989292 |
| GOOG    | BUY    | WeightedDepthImbalance_5          | high                  | 0.252219 |    0.0966164 | 0.0966164 |
| GOOG    | BUY    | ExecutionPressure_30s             | low                   | 0.223377 |   -0.085568  | 0.085568  |
| GOOG    | SELL   | ExecutionPressure_30s             | high                  | 0.344568 |    0.151816  | 0.151816  |
| GOOG    | SELL   | BookSlopeImbalance_5              | low                   | 0.295303 |   -0.13011   | 0.13011   |
| GOOG    | SELL   | WeightedDepthImbalance_5          | low                   | 0.187864 |   -0.0827727 | 0.0827727 |
| GOOG    | SELL   | OBI_5                             | low                   | 0.172266 |   -0.0759003 | 0.0759003 |
| INTC    | BUY    | WeightedDepthImbalance_5          | high                  | 0.264303 |    0.229115  | 0.229115  |
| INTC    | BUY    | MicropriceEdge_1                  | high                  | 0.251499 |    0.218016  | 0.218016  |
| INTC    | BUY    | OBI_1                             | high                  | 0.251497 |    0.218014  | 0.218014  |
| INTC    | BUY    | OBI_5                             | high                  | 0.232701 |    0.20172   | 0.20172   |
| INTC    | SELL   | WeightedDepthImbalance_5          | low                   | 0.256885 |   -0.236498  | 0.236498  |
| INTC    | SELL   | MicropriceEdge_1                  | low                   | 0.254211 |   -0.234037  | 0.234037  |
| INTC    | SELL   | OBI_1                             | low                   | 0.25421  |   -0.234036  | 0.234036  |
| INTC    | SELL   | OBI_5                             | low                   | 0.234695 |   -0.21607   | 0.21607   |
| MSFT    | BUY    | OBI_1                             | high                  | 0.268805 |    0.182636  | 0.182636  |
| MSFT    | BUY    | MicropriceEdge_1                  | high                  | 0.268805 |    0.182636  | 0.182636  |
| MSFT    | BUY    | BookSlopeImbalance_5              | high                  | 0.252594 |    0.171622  | 0.171622  |
| MSFT    | BUY    | NewOrderReplenishmentPressure_30s | high                  | 0.209796 |    0.142543  | 0.142543  |
| MSFT    | SELL   | OBI_1                             | low                   | 0.272733 |   -0.173289  | 0.173289  |
| MSFT    | SELL   | MicropriceEdge_1                  | low                   | 0.272732 |   -0.173289  | 0.173289  |
| MSFT    | SELL   | BookSlopeImbalance_5              | low                   | 0.257879 |   -0.163851  | 0.163851  |
| MSFT    | SELL   | NewOrderReplenishmentPressure_30s | low                   | 0.196655 |   -0.124951  | 0.124951  |

## Family-Level Diagnostic

| Family      | Side   |   TrainImprove |   ValidationImprove |
|:------------|:-------|---------------:|--------------------:|
| spread      | BUY    |    0.0288463   |         0.0138833   |
| fairprice   | BUY    |    0.0137315   |         0.0135926   |
| fusion      | BUY    |    0.0179444   |         0.0123611   |
| imbalance   | BUY    |    0.0136111   |         0.0103778   |
| orderflow   | BUY    |    0.00879167  |         0.00657639  |
| calmness    | BUY    |    0.0101597   |         0.00177778  |
| opportunity | BUY    |    0.0111319   |         0.0005      |
| spread      | SELL   |    0.0171454   |         0.0157648   |
| fusion      | SELL   |    0.00924306  |         0.0139028   |
| fairprice   | SELL   |    0.0113056   |         0.00648148  |
| imbalance   | SELL   |    0.00253889  |         0.00555556  |
| opportunity | SELL   |   -0.000277778 |         0.0035      |
| calmness    | SELL   |   -0.00655556  |         0.000666667 |
| orderflow   | SELL   |   -0.00869444  |        -0.00167361  |

## Interpretation

- Broad rank averaging is useful as a diagnostic but dilutes the strong spread signal on AMZN/GOOG.
- Raw train-selected per-side routing overfits spread parameters on AMZN/GOOG; high train spread compression variants did not transfer cleanly.
- The best improvement comes from preserving B's spread anchor on AMZN/GOOG and using richer MPQ/queue information only where B was weak: INTC/MSFT.
- WDI late rescue narrowly beats the simpler MPQ-soft replacement; the edge is small, so it should be treated as a secondary refinement rather than the main discovery.
- Robust internal-train spread selection is a cleaner way to let AMZN/GOOG deviate from B: it tests stability before letting an expert replace the anchor.
- Confirmed-spread routing tests auxiliary factors as gates rather than as replacement experts, which is the right direction when the main spread anchor is already strong.
- Weighted small-asset voting tests signal weighting directly; it is useful if MPQ/WDI priority is too brittle, but it must keep trigger rates healthy.
- Predictive urgency moves beyond price-scale grouping: the rescue layer is built from factors that actually predict adverse within-minute price movement in the train segment.
- The selected method still needs later parameter control, but it is a reasonable research candidate: it uses existing idea families, follows the failure diagnosis, and validation confirms improvement over B.

## Outputs

- `tables/`: candidate diagnostics, train/validation comparisons, selection tables, trigger/fallback tables.
- `figures/`: full-sample and validation comparison charts, compact dashboards, cumulative-vs-upper plots.
- `data/`: rich factor exports, full-sample execution details, validation execution details, and cumulative-vs-upper CSVs.
