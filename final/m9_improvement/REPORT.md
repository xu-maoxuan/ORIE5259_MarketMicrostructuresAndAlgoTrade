# M9 Improvement Research

## Methods

M10 Opportunity + Urgency Rescue: keeps M9's main routing, but replaces pure urgency rescue with a 50/50 blend of current opportunity and predictive urgency.

M10.1 Urgency + Opportunity Boost: keeps urgency as the main score and only lets opportunity add a small boost when the current execution opportunity is strong.

M10.2 ConflictAware OpportunityUrgency: starts from urgency, penalizes weak-urgency/weak-opportunity conflicts, and boosts ticks where both urgency and opportunity are strong.

M10.3 Opportunity-Assisted Urgency Threshold: keeps the M9 urgency score unchanged, but lowers the rescue threshold when current opportunity is strong.

M10.4 Context-Aware Conflict Fusion: extends M10.2 with normalized decision context: time pressure, urgency agreement, adverse trend, liquidity thinness, and event activity.

M10.5 Context-Assisted Urgency Threshold: keeps M9 urgency unchanged, but lowers the rescue threshold when decision context and opportunity are both supportive.

M11 Regime Opportunity + Urgency Rescue: keeps M10's opportunity layer, but switches urgency factor weights by market regime: extreme imbalance, wide spread, active flow, or normal.

## Headline

B validation spread improvement: `0.039250`.
M9 validation spread improvement: `0.043222`.
M10 validation spread improvement: `0.041417`.
M10.1 validation spread improvement: `0.043167`.
M10.2 validation spread improvement: `0.043389`.
M10.3 validation spread improvement: `0.043139`.
M10.4 validation spread improvement: `0.043694`.
M10.5 validation spread improvement: `0.043194`.
M11 validation spread improvement: `0.040139`.
Best validation method: `M10.4 Context-Aware Conflict Fusion` with `0.043694`.

## Validation Overall

| Experiment                                   |   Buy_Adaptive |   Sell_Adaptive |   Spread_Adaptive |   Buy_Improve |   Sell_Improve |   Spread_Improve |
|:---------------------------------------------|---------------:|----------------:|------------------:|--------------:|---------------:|-----------------:|
| B Baseline AssetAware SpreadMPQ              |        212.217 |         212.163 |         0.0543333 |     0.018     |      0.02125   |        0.03925   |
| M9 TrainIC PredictiveUrgency Rescue          |        212.215 |         212.164 |         0.0503611 |     0.02075   |      0.0224722 |        0.0432222 |
| M10 Opportunity + Urgency Rescue             |        212.217 |         212.164 |         0.0521667 |     0.0186944 |      0.0227222 |        0.0414167 |
| M10.1 Urgency + Opportunity Boost            |        212.215 |         212.165 |         0.0504167 |     0.0201944 |      0.0229722 |        0.0431667 |
| M10.2 ConflictAware OpportunityUrgency       |        212.215 |         212.165 |         0.0501944 |     0.0205833 |      0.0228056 |        0.0433889 |
| M10.3 Opportunity-Assisted Urgency Threshold |        212.215 |         212.165 |         0.0504444 |     0.0201667 |      0.0229722 |        0.0431389 |
| M10.4 Context-Aware Conflict Fusion          |        212.215 |         212.165 |         0.0498889 |     0.02075   |      0.0229444 |        0.0436944 |
| M10.5 Context-Assisted Urgency Threshold     |        212.215 |         212.164 |         0.0503889 |     0.02075   |      0.0224444 |        0.0431944 |
| M11 Regime Opportunity + Urgency Rescue      |        212.217 |         212.164 |         0.0534444 |     0.018     |      0.0221389 |        0.0401389 |

## Full Overall

| Experiment                                   |   Buy_Adaptive |   Sell_Adaptive |   Spread_Adaptive |   Buy_Improve |   Sell_Improve |   Spread_Improve |
|:---------------------------------------------|---------------:|----------------:|------------------:|--------------:|---------------:|-----------------:|
| B Baseline AssetAware SpreadMPQ              |        213.459 |         213.399 |         0.0595833 |     0.0305926 |      0.0229074 |        0.0535    |
| M9 TrainIC PredictiveUrgency Rescue          |        213.457 |         213.401 |         0.0564907 |     0.0322778 |      0.0243148 |        0.0565926 |
| M10 Opportunity + Urgency Rescue             |        213.458 |         213.401 |         0.0569444 |     0.0316204 |      0.0245185 |        0.0561389 |
| M10.1 Urgency + Opportunity Boost            |        213.457 |         213.401 |         0.0563611 |     0.0321574 |      0.0245648 |        0.0567222 |
| M10.2 ConflictAware OpportunityUrgency       |        213.457 |         213.401 |         0.0562778 |     0.0324074 |      0.0243981 |        0.0568056 |
| M10.3 Opportunity-Assisted Urgency Threshold |        213.458 |         213.401 |         0.0565926 |     0.0319907 |      0.0245    |        0.0564907 |
| M10.4 Context-Aware Conflict Fusion          |        213.457 |         213.401 |         0.0561667 |     0.0325    |      0.0244167 |        0.0569167 |
| M10.5 Context-Assisted Urgency Threshold     |        213.457 |         213.401 |         0.0564444 |     0.0323333 |      0.0243056 |        0.0566389 |
| M11 Regime Opportunity + Urgency Rescue      |        213.458 |         213.401 |         0.0565    |     0.0319907 |      0.0245926 |        0.0565833 |

## Validation Per-Asset Spread Improvement

| Asset   |   B Baseline AssetAware SpreadMPQ |   M10 Opportunity + Urgency Rescue |   M10.1 Urgency + Opportunity Boost |   M10.2 ConflictAware OpportunityUrgency |   M10.3 Opportunity-Assisted Urgency Threshold |   M10.4 Context-Aware Conflict Fusion |   M10.5 Context-Assisted Urgency Threshold |   M11 Regime Opportunity + Urgency Rescue |   M9 TrainIC PredictiveUrgency Rescue |
|:--------|----------------------------------:|-----------------------------------:|------------------------------------:|-----------------------------------------:|-----------------------------------------------:|--------------------------------------:|-------------------------------------------:|------------------------------------------:|--------------------------------------:|
| AMZN    |                        0.0491111  |                         0.052      |                          0.0525556  |                               0.0523333  |                                     0.0517778  |                            0.0527778  |                                 0.0517778  |                                0.0475556  |                            0.0518889  |
| GOOG    |                        0.0978889  |                         0.0973333  |                          0.103556   |                               0.104778   |                                     0.104556   |                            0.105333   |                                 0.104444   |                                0.0966667  |                            0.104444   |
| INTC    |                        0.00577778 |                         0.00877778 |                          0.00877778 |                               0.00866667 |                                     0.00866667 |                            0.00877778 |                                 0.00866667 |                                0.00877778 |                            0.00866667 |
| MSFT    |                        0.00422222 |                         0.00755556 |                          0.00777778 |                               0.00777778 |                                     0.00755556 |                            0.00788889 |                                 0.00788889 |                                0.00755556 |                            0.00788889 |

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

## Regime Urgency Components

| Asset   | Side   | Regime            | Factor                            | DirectionForUrgency   |   Weight |   SpearmanIC | Source    |
|:--------|:-------|:------------------|:----------------------------------|:----------------------|---------:|-------------:|:----------|
| AMZN    | BUY    | extreme_imbalance | ExecutionPressure_30s             | low                   | 0.30788  |   -0.11704   | regime_ic |
| AMZN    | BUY    | extreme_imbalance | NewOrderReplenishmentPressure_30s | high                  | 0.267125 |    0.101547  | regime_ic |
| AMZN    | BUY    | extreme_imbalance | PassiveFlowPressure_30s           | high                  | 0.248359 |    0.0944131 | regime_ic |
| AMZN    | BUY    | extreme_imbalance | CancelDepletionPressure_30s       | low                   | 0.176636 |   -0.0671479 | regime_ic |
| AMZN    | BUY    | wide_spread       | BookSlopeImbalance_5              | high                  | 0.415395 |    0.22911   | regime_ic |
| AMZN    | BUY    | wide_spread       | ExecutionPressure_30s             | low                   | 0.279296 |   -0.154045  | regime_ic |
| AMZN    | BUY    | wide_spread       | QueuePressure_30s                 | high                  | 0.152892 |    0.0843271 | regime_ic |
| AMZN    | BUY    | wide_spread       | WeightedDepthImbalance_5          | high                  | 0.152417 |    0.0840651 | regime_ic |
| AMZN    | BUY    | active_flow       | NewOrderReplenishmentPressure_30s | high                  | 0.297261 |    0.189     | regime_ic |
| AMZN    | BUY    | active_flow       | ExecutionPressure_30s             | low                   | 0.245602 |   -0.156155  | regime_ic |
| AMZN    | BUY    | active_flow       | BookSlopeImbalance_5              | high                  | 0.231768 |    0.147359  | regime_ic |
| AMZN    | BUY    | active_flow       | CancelDepletionPressure_30s       | low                   | 0.225369 |   -0.143291  | regime_ic |
| AMZN    | BUY    | normal            | ExecutionPressure_30s             | low                   | 0.357117 |   -0.0906208 | regime_ic |
| AMZN    | BUY    | normal            | NewOrderReplenishmentPressure_30s | high                  | 0.26246  |    0.0666008 | regime_ic |
| AMZN    | BUY    | normal            | CancelDepletionPressure_30s       | low                   | 0.204077 |   -0.051786  | regime_ic |
| AMZN    | BUY    | normal            | BookSlopeImbalance_5              | high                  | 0.176346 |    0.0447489 | regime_ic |
| AMZN    | SELL   | extreme_imbalance | ExecutionPressure_30s             | high                  | 0.406123 |    0.231117  | regime_ic |
| AMZN    | SELL   | extreme_imbalance | PassiveFlowPressure_30s           | low                   | 0.212734 |   -0.121063  | regime_ic |
| AMZN    | SELL   | extreme_imbalance | QueuePressure_30s                 | low                   | 0.191295 |   -0.108862  | regime_ic |
| AMZN    | SELL   | extreme_imbalance | NewOrderReplenishmentPressure_30s | low                   | 0.189849 |   -0.108039  | regime_ic |
| AMZN    | SELL   | wide_spread       | BookSlopeImbalance_5              | low                   | 0.322423 |   -0.243043  | regime_ic |
| AMZN    | SELL   | wide_spread       | ExecutionPressure_30s             | high                  | 0.279932 |    0.211014  | regime_ic |
| AMZN    | SELL   | wide_spread       | PassiveFlowPressure_30s           | low                   | 0.201091 |   -0.151583  | regime_ic |
| AMZN    | SELL   | wide_spread       | QueuePressure_30s                 | low                   | 0.196554 |   -0.148163  | regime_ic |
| AMZN    | SELL   | active_flow       | NewOrderReplenishmentPressure_30s | low                   | 0.301537 |   -0.224949  | regime_ic |
| AMZN    | SELL   | active_flow       | ExecutionPressure_30s             | high                  | 0.247487 |    0.184627  | regime_ic |
| AMZN    | SELL   | active_flow       | CancelDepletionPressure_30s       | high                  | 0.234163 |    0.174687  | regime_ic |
| AMZN    | SELL   | active_flow       | QueuePressure_30s                 | low                   | 0.216813 |   -0.161744  | regime_ic |
| AMZN    | SELL   | normal            | ExecutionPressure_30s             | high                  | 0.3786   |    0.121085  | regime_ic |
| AMZN    | SELL   | normal            | NewOrderReplenishmentPressure_30s | low                   | 0.249125 |   -0.0796758 | regime_ic |
| AMZN    | SELL   | normal            | QueuePressure_30s                 | low                   | 0.187089 |   -0.0598354 | regime_ic |
| AMZN    | SELL   | normal            | CancelDepletionPressure_30s       | high                  | 0.185185 |    0.0592264 | regime_ic |
| GOOG    | BUY    | extreme_imbalance | OBI_5                             | high                  | 0.292389 |    0.110321  | regime_ic |
| GOOG    | BUY    | extreme_imbalance | WeightedDepthImbalance_5          | high                  | 0.245009 |    0.0924445 | regime_ic |
| GOOG    | BUY    | extreme_imbalance | MicropriceEdge_1                  | high                  | 0.23164  |    0.0874004 | regime_ic |
| GOOG    | BUY    | extreme_imbalance | OBI_1                             | high                  | 0.230962 |    0.0871444 | regime_ic |
| GOOG    | BUY    | wide_spread       | BookSlopeImbalance_5              | high                  | 0.318442 |    0.138128  | regime_ic |
| GOOG    | BUY    | wide_spread       | ExecutionPressure_30s             | low                   | 0.260774 |   -0.113113  | regime_ic |
| GOOG    | BUY    | wide_spread       | QueuePressure_30s                 | high                  | 0.226238 |    0.0981329 | regime_ic |
| GOOG    | BUY    | wide_spread       | EventCalmScore                    | high                  | 0.194547 |    0.0843868 | regime_ic |
| GOOG    | BUY    | active_flow       | NewOrderReplenishmentPressure_30s | low                   | 0.276406 |   -0.179581  | regime_ic |
| GOOG    | BUY    | active_flow       | EventCalmScore                    | low                   | 0.243947 |   -0.158492  | regime_ic |
| GOOG    | BUY    | active_flow       | CancelDepletionPressure_30s       | high                  | 0.243401 |    0.158137  | regime_ic |
| GOOG    | BUY    | active_flow       | BookSlopeImbalance_5              | high                  | 0.236246 |    0.153489  | regime_ic |
| GOOG    | BUY    | normal            | ExecutionPressure_30s             | low                   | 0.315917 |   -0.161605  | regime_ic |
| GOOG    | BUY    | normal            | OBI_5                             | high                  | 0.23565  |    0.120545  | regime_ic |
| GOOG    | BUY    | normal            | WeightedDepthImbalance_5          | high                  | 0.228475 |    0.116875  | regime_ic |
| GOOG    | BUY    | normal            | CancelDepletionPressure_30s       | high                  | 0.219957 |    0.112518  | regime_ic |
| GOOG    | SELL   | extreme_imbalance | QueuePressure_30s                 | low                   | 0.277593 |   -0.137343  | regime_ic |
| GOOG    | SELL   | extreme_imbalance | MicropriceEdge_1                  | low                   | 0.251322 |   -0.124345  | regime_ic |
| GOOG    | SELL   | extreme_imbalance | OBI_1                             | low                   | 0.249017 |   -0.123204  | regime_ic |
| GOOG    | SELL   | extreme_imbalance | WeightedDepthImbalance_5          | low                   | 0.222068 |   -0.109871  | regime_ic |
| GOOG    | SELL   | wide_spread       | BookSlopeImbalance_5              | low                   | 0.376329 |   -0.210904  | regime_ic |
| GOOG    | SELL   | wide_spread       | ExecutionPressure_30s             | high                  | 0.236224 |    0.132386  | regime_ic |
| GOOG    | SELL   | wide_spread       | CancelDepletionPressure_30s       | high                  | 0.201572 |    0.112966  | regime_ic |
| GOOG    | SELL   | wide_spread       | NewOrderReplenishmentPressure_30s | low                   | 0.185875 |   -0.104169  | regime_ic |
| GOOG    | SELL   | active_flow       | NewOrderReplenishmentPressure_30s | high                  | 0.299367 |    0.190209  | regime_ic |
| GOOG    | SELL   | active_flow       | BookSlopeImbalance_5              | low                   | 0.239642 |   -0.152262  | regime_ic |
| GOOG    | SELL   | active_flow       | CancelDepletionPressure_30s       | low                   | 0.232259 |   -0.147571  | regime_ic |
| GOOG    | SELL   | active_flow       | EventCalmScore                    | high                  | 0.228732 |    0.145329  | regime_ic |
| GOOG    | SELL   | normal            | ExecutionPressure_30s             | high                  | 0.40739  |    0.191252  | regime_ic |
| GOOG    | SELL   | normal            | BookSlopeImbalance_5              | low                   | 0.225958 |   -0.106078  | regime_ic |
| GOOG    | SELL   | normal            | CancelDepletionPressure_30s       | low                   | 0.190633 |   -0.0894943 | regime_ic |
| GOOG    | SELL   | normal            | OBI_5                             | low                   | 0.176019 |   -0.0826335 | regime_ic |
| INTC    | BUY    | extreme_imbalance | WeightedDepthImbalance_5          | high                  | 0.281487 |    0.433308  | regime_ic |
| INTC    | BUY    | extreme_imbalance | OBI_5                             | high                  | 0.274573 |    0.422666  | regime_ic |
| INTC    | BUY    | extreme_imbalance | MicropriceEdge_1                  | high                  | 0.22197  |    0.341691  | regime_ic |
| INTC    | BUY    | extreme_imbalance | OBI_1                             | high                  | 0.22197  |    0.34169   | regime_ic |
| INTC    | BUY    | wide_spread       | PassiveFlowPressure_30s           | high                  | 0.344897 |    0.223628  | regime_ic |
| INTC    | BUY    | wide_spread       | WeightedDepthImbalance_5          | high                  | 0.25954  |    0.168283  | regime_ic |
| INTC    | BUY    | wide_spread       | OBI_5                             | high                  | 0.210542 |    0.136514  | regime_ic |
| INTC    | BUY    | wide_spread       | QueuePressure_30s                 | high                  | 0.185021 |    0.119966  | regime_ic |
| INTC    | BUY    | active_flow       | CancelDepletionPressure_30s       | high                  | 0.343516 |    0.160481  | regime_ic |
| INTC    | BUY    | active_flow       | PassiveFlowPressure_30s           | high                  | 0.245352 |    0.114621  | regime_ic |
| INTC    | BUY    | active_flow       | MicropriceEdge_1                  | high                  | 0.205567 |    0.0960352 | regime_ic |
| INTC    | BUY    | active_flow       | OBI_1                             | high                  | 0.205565 |    0.0960343 | regime_ic |
| INTC    | BUY    | normal            | MicropriceEdge_1                  | high                  | 0.260807 |    0.209392  | regime_ic |
| INTC    | BUY    | normal            | OBI_1                             | high                  | 0.260804 |    0.20939   | regime_ic |
| INTC    | BUY    | normal            | PassiveFlowPressure_30s           | high                  | 0.25603  |    0.205557  | regime_ic |
| INTC    | BUY    | normal            | BookSlopeImbalance_5              | high                  | 0.222358 |    0.178523  | regime_ic |
| INTC    | SELL   | extreme_imbalance | WeightedDepthImbalance_5          | low                   | 0.283045 |   -0.444031  | regime_ic |
| INTC    | SELL   | extreme_imbalance | OBI_5                             | low                   | 0.280862 |   -0.440607  | regime_ic |
| INTC    | SELL   | extreme_imbalance | MicropriceEdge_1                  | low                   | 0.218047 |   -0.342065  | regime_ic |
| INTC    | SELL   | extreme_imbalance | OBI_1                             | low                   | 0.218047 |   -0.342064  | regime_ic |
| INTC    | SELL   | wide_spread       | PassiveFlowPressure_30s           | low                   | 0.28997  |   -0.214978  | regime_ic |
| INTC    | SELL   | wide_spread       | WeightedDepthImbalance_5          | low                   | 0.266273 |   -0.19741   | regime_ic |
| INTC    | SELL   | wide_spread       | OBI_5                             | low                   | 0.250643 |   -0.185822  | regime_ic |
| INTC    | SELL   | wide_spread       | OBI_1                             | low                   | 0.193114 |   -0.143171  | regime_ic |
| INTC    | SELL   | active_flow       | CancelDepletionPressure_30s       | low                   | 0.298594 |   -0.143899  | regime_ic |
| INTC    | SELL   | active_flow       | MicropriceEdge_1                  | low                   | 0.239149 |   -0.115251  | regime_ic |
| INTC    | SELL   | active_flow       | OBI_1                             | low                   | 0.239149 |   -0.115251  | regime_ic |
| INTC    | SELL   | active_flow       | PassiveFlowPressure_30s           | low                   | 0.223108 |   -0.107521  | regime_ic |
| INTC    | SELL   | normal            | MicropriceEdge_1                  | low                   | 0.264741 |   -0.221793  | regime_ic |
| INTC    | SELL   | normal            | OBI_1                             | low                   | 0.264736 |   -0.221789  | regime_ic |
| INTC    | SELL   | normal            | PassiveFlowPressure_30s           | low                   | 0.25299  |   -0.211949  | regime_ic |
| INTC    | SELL   | normal            | BookSlopeImbalance_5              | low                   | 0.217533 |   -0.182244  | regime_ic |
| MSFT    | BUY    | extreme_imbalance | OBI_1                             | high                  | 0.257807 |    0.258872  | regime_ic |
| MSFT    | BUY    | extreme_imbalance | MicropriceEdge_1                  | high                  | 0.257807 |    0.258872  | regime_ic |
| MSFT    | BUY    | extreme_imbalance | NewOrderReplenishmentPressure_30s | high                  | 0.252102 |    0.253143  | regime_ic |
| MSFT    | BUY    | extreme_imbalance | QueuePressure_30s                 | high                  | 0.232283 |    0.233242  | regime_ic |
| MSFT    | BUY    | wide_spread       | NewOrderReplenishmentPressure_30s | high                  | 0.250989 |    0.187188  | regime_ic |
| MSFT    | BUY    | wide_spread       | QueuePressure_30s                 | high                  | 0.250041 |    0.186481  | regime_ic |
| MSFT    | BUY    | wide_spread       | OBI_1                             | high                  | 0.249485 |    0.186067  | regime_ic |
| MSFT    | BUY    | wide_spread       | MicropriceEdge_1                  | high                  | 0.249485 |    0.186066  | regime_ic |
| MSFT    | BUY    | active_flow       | BookSlopeImbalance_5              | high                  | 0.341025 |    0.170083  | regime_ic |
| MSFT    | BUY    | active_flow       | PassiveFlowPressure_30s           | low                   | 0.2347   |   -0.117054  | regime_ic |
| MSFT    | BUY    | active_flow       | MicropriceEdge_1                  | high                  | 0.212139 |    0.105802  | regime_ic |
| MSFT    | BUY    | active_flow       | OBI_1                             | high                  | 0.212136 |    0.105801  | regime_ic |
| MSFT    | BUY    | normal            | BookSlopeImbalance_5              | high                  | 0.319304 |    0.153815  | regime_ic |
| MSFT    | BUY    | normal            | OBI_1                             | high                  | 0.247837 |    0.119388  | regime_ic |
| MSFT    | BUY    | normal            | MicropriceEdge_1                  | high                  | 0.247836 |    0.119388  | regime_ic |
| MSFT    | BUY    | normal            | EventCalmScore                    | high                  | 0.185023 |    0.0891292 | regime_ic |
| MSFT    | SELL   | extreme_imbalance | MicropriceEdge_1                  | low                   | 0.266504 |   -0.243696  | regime_ic |
| MSFT    | SELL   | extreme_imbalance | OBI_1                             | low                   | 0.266504 |   -0.243696  | regime_ic |
| MSFT    | SELL   | extreme_imbalance | NewOrderReplenishmentPressure_30s | low                   | 0.241549 |   -0.220877  | regime_ic |
| MSFT    | SELL   | extreme_imbalance | ExecutionPressure_30s             | high                  | 0.225444 |    0.20615   | regime_ic |
| MSFT    | SELL   | wide_spread       | NewOrderReplenishmentPressure_30s | low                   | 0.262907 |   -0.18866   | regime_ic |
| MSFT    | SELL   | wide_spread       | QueuePressure_30s                 | low                   | 0.250386 |   -0.179675  | regime_ic |
| MSFT    | SELL   | wide_spread       | OBI_1                             | low                   | 0.243354 |   -0.174629  | regime_ic |
| MSFT    | SELL   | wide_spread       | MicropriceEdge_1                  | low                   | 0.243353 |   -0.174629  | regime_ic |
| MSFT    | SELL   | active_flow       | BookSlopeImbalance_5              | low                   | 0.343836 |   -0.172166  | regime_ic |
| MSFT    | SELL   | active_flow       | PassiveFlowPressure_30s           | high                  | 0.240481 |    0.120414  | regime_ic |
| MSFT    | SELL   | active_flow       | MicropriceEdge_1                  | low                   | 0.207843 |   -0.104072  | regime_ic |
| MSFT    | SELL   | active_flow       | OBI_1                             | low                   | 0.207841 |   -0.10407   | regime_ic |
| MSFT    | SELL   | normal            | BookSlopeImbalance_5              | low                   | 0.344644 |   -0.167744  | regime_ic |
| MSFT    | SELL   | normal            | OBI_1                             | low                   | 0.246831 |   -0.120137  | regime_ic |
| MSFT    | SELL   | normal            | MicropriceEdge_1                  | low                   | 0.246827 |   -0.120135  | regime_ic |
| MSFT    | SELL   | normal            | EventCalmScore                    | low                   | 0.161698 |   -0.0787014 | regime_ic |

## Interpretation

- M10 beats B but does not beat M9 on validation. Adding opportunity as a flat 50/50 blend helps AMZN and INTC slightly, but it weakens GOOG because the extra opportunity requirement filters out some useful urgency rescues.
- M10.1/M10.2/M10.3 test softer multi-feature fusion: opportunity can boost, moderate, or lower the threshold of urgency, while urgency remains the primary adverse-move signal.
- M10.4/M10.5 add task-context features on a normalized 0-1 scale. This checks whether urgency/opportunity should be trusted more when time pressure, signal agreement, adverse trend, liquidity thinness, and event activity line up.
- M10.4 is the best validation result in this branch. The improvement is still modest, but it is directionally meaningful because the context features improve both AMZN/GOOG and preserve INTC/MSFT.
- M11 is close to M9 on the full sample, but weaker on validation. The regime-specific IC weights fit train sub-states, yet the regime partitions are still too noisy to transfer cleanly.
- For this branch, the best path is M10.4-style context-aware fusion rather than flat averaging or hard regime partitioning.

## Outputs

- `tables/`: full/validation comparisons, component tables, trigger/fallback tables.
- `figures/`: full and validation compact dashboards plus cumulative-vs-upper plots.
- `data/`: factor exports and execution details.
