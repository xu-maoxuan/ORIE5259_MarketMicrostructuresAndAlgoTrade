# Creative Fusion Signal Track

This experiment explores signal fusion beyond the simple B asset-aware router.
All new features and candidate definitions are local to `final/creative_fusion/run_creative_fusion.py`.

## Candidate Ideas

- `B AssetAware SpreadMPQ`: baseline comparator from the prior combined strategy.
- `F1 RegimeGate MPQ Rescue`: spread compression only in wide/liquid spread regimes, then late MPQ and best-so-far rescue.
- `F2 SoftRank Fusion Q75`: asset-aware weighted fusion of causal rank-bucket normalized signals.
- `F3 Hierarchical Confirm Q65`: primary signal must pass a causal confirmation filter before it can trade.
- `F4 TimePressure Rank Q72`: rank fusion with threshold relaxation after minute-progress cutoffs and best-so-far opportunity.

## New Causal Features

- Rolling spread rank bucket and spread-compression rank bucket.
- Top-of-book depth imbalance.
- Microprice velocity over 20 ticks, scaled by current spread.
- 30-second signed liquidity replenishment from new limit orders.
- Best-so-far opportunity rank inside the current minute.

All rolling quantile cutoffs are shifted through `causal_rolling_quantile`; score thresholds are calibrated on the first 2/3 of minutes and then reused on validation.

## Development Split

Each asset is split by minute: first 2/3 train, last 1/3 validation.

## Validation Headline

Best validation spread improvement: `B AssetAware SpreadMPQ` = `0.039250`.
Best creative fusion idea: `F2 SoftRank Fusion Q75` = `0.026139`.
Creative delta versus B baseline: `-0.013111`.

## Validation Overall

| Experiment                  |   Buy_Adaptive |   Sell_Adaptive |   Spread_Adaptive |   Buy_Improve |   Sell_Improve |   Spread_Improve |
|:----------------------------|---------------:|----------------:|------------------:|--------------:|---------------:|-----------------:|
| B AssetAware SpreadMPQ      |        212.217 |         212.163 |         0.0543333 |    0.018      |     0.02125    |       0.03925    |
| F1 RegimeGate MPQ Rescue    |        212.232 |         212.144 |         0.0881389 |    0.00330556 |     0.00213889 |       0.00544444 |
| F2 SoftRank Fusion Q75      |        212.22  |         212.152 |         0.0674444 |    0.0156389  |     0.0105     |       0.0261389  |
| F3 Hierarchical Confirm Q65 |        212.241 |         212.136 |         0.104833  |   -0.00544444 |    -0.00580556 |      -0.01125    |
| F4 TimePressure Rank Q72    |        212.223 |         212.153 |         0.0699722 |    0.0125556  |     0.0110556  |       0.0236111  |

## Train Overall

| Experiment                  |   Buy_Adaptive |   Sell_Adaptive |   Spread_Adaptive |   Buy_Improve |   Sell_Improve |   Spread_Improve |
|:----------------------------|---------------:|----------------:|------------------:|--------------:|---------------:|-----------------:|
| B AssetAware SpreadMPQ      |        214.08  |         214.017 |         0.0622083 |   0.0368889   |     0.0237361  |       0.060625   |
| F1 RegimeGate MPQ Rescue    |        214.101 |         213.987 |         0.114     |   0.015125    |    -0.00629167 |       0.00883333 |
| F2 SoftRank Fusion Q75      |        214.093 |         214.009 |         0.0842917 |   0.0230972   |     0.0154444  |       0.0385417  |
| F3 Hierarchical Confirm Q65 |        214.117 |         213.985 |         0.132181  |  -0.000208333 |    -0.00913889 |      -0.00934722 |
| F4 TimePressure Rank Q72    |        214.092 |         214.007 |         0.0855417 |   0.0244444   |     0.0128472  |       0.0372917  |

## Validation Per-Asset Spread Improvement

| Asset   |   B AssetAware SpreadMPQ |   F1 RegimeGate MPQ Rescue |   F2 SoftRank Fusion Q75 |   F3 Hierarchical Confirm Q65 |   F4 TimePressure Rank Q72 |
|:--------|-------------------------:|---------------------------:|-------------------------:|------------------------------:|---------------------------:|
| AMZN    |               0.0491111  |               -0.000666667 |               0.0351111  |                   -0.0203333  |                 0.029      |
| GOOG    |               0.0978889  |                0.0152222   |               0.061      |                   -0.0345556  |                 0.0581111  |
| INTC    |               0.00577778 |                0.00444444  |               0.005      |                    0.00588889 |                 0.00444444 |
| MSFT    |               0.00422222 |                0.00277778  |               0.00344444 |                    0.004      |                 0.00288889 |

## Validation Trigger / Fallback

| Side   | Asset   |   NTrades |   TriggerCount |   FallbackCount |   TriggerRate |   FallbackRate | Experiment                  |
|:-------|:--------|----------:|---------------:|----------------:|--------------:|---------------:|:----------------------------|
| BUY    | AMZN    |        90 |             82 |               8 |      0.911111 |      0.0888889 | B AssetAware SpreadMPQ      |
| SELL   | AMZN    |        90 |             82 |               8 |      0.911111 |      0.0888889 | B AssetAware SpreadMPQ      |
| BUY    | GOOG    |        90 |             77 |              13 |      0.855556 |      0.144444  | B AssetAware SpreadMPQ      |
| SELL   | GOOG    |        90 |             77 |              13 |      0.855556 |      0.144444  | B AssetAware SpreadMPQ      |
| BUY    | INTC    |        90 |             64 |              26 |      0.711111 |      0.288889  | B AssetAware SpreadMPQ      |
| SELL   | INTC    |        90 |             63 |              27 |      0.7      |      0.3       | B AssetAware SpreadMPQ      |
| BUY    | MSFT    |        90 |             72 |              18 |      0.8      |      0.2       | B AssetAware SpreadMPQ      |
| SELL   | MSFT    |        90 |             82 |               8 |      0.911111 |      0.0888889 | B AssetAware SpreadMPQ      |
| BUY    | AMZN    |        90 |             81 |               9 |      0.9      |      0.1       | F1 RegimeGate MPQ Rescue    |
| SELL   | AMZN    |        90 |             71 |              19 |      0.788889 |      0.211111  | F1 RegimeGate MPQ Rescue    |
| BUY    | GOOG    |        90 |             82 |               8 |      0.911111 |      0.0888889 | F1 RegimeGate MPQ Rescue    |
| SELL   | GOOG    |        90 |             75 |              15 |      0.833333 |      0.166667  | F1 RegimeGate MPQ Rescue    |
| BUY    | INTC    |        90 |             89 |               1 |      0.988889 |      0.0111111 | F1 RegimeGate MPQ Rescue    |
| SELL   | INTC    |        90 |             89 |               1 |      0.988889 |      0.0111111 | F1 RegimeGate MPQ Rescue    |
| BUY    | MSFT    |        90 |             90 |               0 |      1        |      0         | F1 RegimeGate MPQ Rescue    |
| SELL   | MSFT    |        90 |             90 |               0 |      1        |      0         | F1 RegimeGate MPQ Rescue    |
| BUY    | AMZN    |        90 |             90 |               0 |      1        |      0         | F2 SoftRank Fusion Q75      |
| SELL   | AMZN    |        90 |             89 |               1 |      0.988889 |      0.0111111 | F2 SoftRank Fusion Q75      |
| BUY    | GOOG    |        90 |             90 |               0 |      1        |      0         | F2 SoftRank Fusion Q75      |
| SELL   | GOOG    |        90 |             89 |               1 |      0.988889 |      0.0111111 | F2 SoftRank Fusion Q75      |
| BUY    | INTC    |        90 |             75 |              15 |      0.833333 |      0.166667  | F2 SoftRank Fusion Q75      |
| SELL   | INTC    |        90 |             70 |              20 |      0.777778 |      0.222222  | F2 SoftRank Fusion Q75      |
| BUY    | MSFT    |        90 |             76 |              14 |      0.844444 |      0.155556  | F2 SoftRank Fusion Q75      |
| SELL   | MSFT    |        90 |             85 |               5 |      0.944444 |      0.0555556 | F2 SoftRank Fusion Q75      |
| BUY    | AMZN    |        90 |             66 |              24 |      0.733333 |      0.266667  | F3 Hierarchical Confirm Q65 |
| SELL   | AMZN    |        90 |             69 |              21 |      0.766667 |      0.233333  | F3 Hierarchical Confirm Q65 |
| BUY    | GOOG    |        90 |             69 |              21 |      0.766667 |      0.233333  | F3 Hierarchical Confirm Q65 |
| SELL   | GOOG    |        90 |             69 |              21 |      0.766667 |      0.233333  | F3 Hierarchical Confirm Q65 |
| BUY    | INTC    |        90 |             66 |              24 |      0.733333 |      0.266667  | F3 Hierarchical Confirm Q65 |
| SELL   | INTC    |        90 |             66 |              24 |      0.733333 |      0.266667  | F3 Hierarchical Confirm Q65 |
| BUY    | MSFT    |        90 |             73 |              17 |      0.811111 |      0.188889  | F3 Hierarchical Confirm Q65 |
| SELL   | MSFT    |        90 |             84 |               6 |      0.933333 |      0.0666667 | F3 Hierarchical Confirm Q65 |
| BUY    | AMZN    |        90 |             90 |               0 |      1        |      0         | F4 TimePressure Rank Q72    |
| SELL   | AMZN    |        90 |             90 |               0 |      1        |      0         | F4 TimePressure Rank Q72    |
| BUY    | GOOG    |        90 |             90 |               0 |      1        |      0         | F4 TimePressure Rank Q72    |
| SELL   | GOOG    |        90 |             90 |               0 |      1        |      0         | F4 TimePressure Rank Q72    |
| BUY    | INTC    |        90 |             83 |               7 |      0.922222 |      0.0777778 | F4 TimePressure Rank Q72    |
| SELL   | INTC    |        90 |             83 |               7 |      0.922222 |      0.0777778 | F4 TimePressure Rank Q72    |
| BUY    | MSFT    |        90 |             85 |               5 |      0.944444 |      0.0555556 | F4 TimePressure Rank Q72    |
| SELL   | MSFT    |        90 |             85 |               5 |      0.944444 |      0.0555556 | F4 TimePressure Rank Q72    |

## Interpretation

- Positive improvement means adaptive execution beats TWAP; larger is better for BUY, SELL, and SPREAD.
- B remains the strongest validation strategy in this focused run; among new ideas, `F2 SoftRank Fusion Q75` is the most promising creative track.
- Very high fallback rates indicate a candidate is selective; this is acceptable only when the executed minutes still improve over TWAP.

## Outputs

- `tables/`: split comparisons, per-candidate validation tables, factor sanity, and train-calibrated score thresholds.
- `figures/`: split comparison bars plus compact dashboard and cumulative-vs-upper plots for each validation candidate.
- `data/`: slim creative factor exports and per-minute execution details.
