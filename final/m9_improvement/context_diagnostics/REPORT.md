# Context Signal Diagnostics

## What Was Tested

The standalone context score is built from normalized 0-1 features: time pressure, urgency-factor agreement, within-minute adverse trend, liquidity thinness, and event activity.

This diagnostic checks distribution, time-series behavior, predictive IC to future adverse move, quantile monotonicity, and a context-only execution strategy.

## Headline

Context-only validation spread improvement: `0.002194`.
Best validation method in this diagnostic: `M9 TrainIC PredictiveUrgency Rescue` with `0.043222`.

## Validation Overall

| Experiment                          |   Buy_Adaptive |   Sell_Adaptive |   Spread_Adaptive |   Buy_Improve |   Sell_Improve |   Spread_Improve |
|:------------------------------------|---------------:|----------------:|------------------:|--------------:|---------------:|-----------------:|
| B Baseline AssetAware SpreadMPQ     |        212.217 |         212.163 |         0.0543333 |    0.018      |    0.02125     |       0.03925    |
| M9 TrainIC PredictiveUrgency Rescue |        212.215 |         212.164 |         0.0503611 |    0.02075    |    0.0224722   |       0.0432222  |
| ContextOnly Q80 AfterHalf           |        212.233 |         212.142 |         0.0913889 |    0.00197222 |    0.000222222 |       0.00219444 |

## Validation Per-Asset Spread Improvement

| Asset   |   B Baseline AssetAware SpreadMPQ |   ContextOnly Q80 AfterHalf |   M9 TrainIC PredictiveUrgency Rescue |
|:--------|----------------------------------:|----------------------------:|--------------------------------------:|
| AMZN    |                        0.0491111  |                  0.00466667 |                            0.0518889  |
| GOOG    |                        0.0978889  |                 -0.00344444 |                            0.104444   |
| INTC    |                        0.00577778 |                  0.00288889 |                            0.00866667 |
| MSFT    |                        0.00422222 |                  0.00466667 |                            0.00788889 |

## Context Validation IC

| Asset   | Side   | Score                     | Target                     |   ValidationSpearmanIC |      N |
|:--------|:-------|:--------------------------|:---------------------------|-----------------------:|-------:|
| AMZN    | BUY    | DecisionContext_BUYScore  | BuyAdverseMoveToMinuteEnd  |             0.139037   |  46797 |
| AMZN    | SELL   | DecisionContext_SELLScore | SellAdverseMoveToMinuteEnd |             0.108442   |  46797 |
| GOOG    | BUY    | DecisionContext_BUYScore  | BuyAdverseMoveToMinuteEnd  |            -0.00169792 |  27982 |
| GOOG    | SELL   | DecisionContext_SELLScore | SellAdverseMoveToMinuteEnd |             0.0165809  |  27982 |
| INTC    | BUY    | DecisionContext_BUYScore  | BuyAdverseMoveToMinuteEnd  |             0.298387   | 114504 |
| INTC    | SELL   | DecisionContext_SELLScore | SellAdverseMoveToMinuteEnd |             0.216687   | 114504 |
| MSFT    | BUY    | DecisionContext_BUYScore  | BuyAdverseMoveToMinuteEnd  |             0.143547   | 113433 |
| MSFT    | SELL   | DecisionContext_SELLScore | SellAdverseMoveToMinuteEnd |             0.129887   | 113433 |

## Context Quantile Validation

| Asset   | Side   |   BucketLowToHigh |   ScoreMean |   AdverseMoveMean |   PositiveAdverseRatio |   Count |
|:--------|:-------|------------------:|------------:|------------------:|-----------------------:|--------:|
| AMZN    | BUY    |                 0 |    0.256623 |      -0.00859936  |               0.423504 |    9360 |
| AMZN    | BUY    |                 1 |    0.365075 |      -0.00691206  |               0.42013  |    9359 |
| AMZN    | BUY    |                 2 |    0.4515   |      -0.0162881   |               0.353136 |    9359 |
| AMZN    | BUY    |                 3 |    0.547377 |       0.00536062  |               0.418741 |    9359 |
| AMZN    | BUY    |                 4 |    0.688459 |       0.0354327   |               0.521047 |    9360 |
| AMZN    | SELL   |                 0 |    0.244592 |      -0.0450411   |               0.456468 |    9361 |
| AMZN    | SELL   |                 1 |    0.360907 |      -0.00940586  |               0.409382 |    9358 |
| AMZN    | SELL   |                 2 |    0.441537 |      -0.00407843  |               0.37472  |    9359 |
| AMZN    | SELL   |                 3 |    0.536614 |       0.00598355  |               0.391495 |    9359 |
| AMZN    | SELL   |                 4 |    0.671166 |       0.0108376   |               0.382585 |    9360 |
| GOOG    | BUY    |                 0 |    0.259064 |      -0.0255941   |               0.462033 |    5597 |
| GOOG    | BUY    |                 1 |    0.37213  |      -0.00264117  |               0.422087 |    5596 |
| GOOG    | BUY    |                 2 |    0.457544 |      -0.0129396   |               0.36812  |    5596 |
| GOOG    | BUY    |                 3 |    0.547413 |      -0.0239796   |               0.30361  |    5596 |
| GOOG    | BUY    |                 4 |    0.669783 |      -0.0191656   |               0.295158 |    5597 |
| GOOG    | SELL   |                 0 |    0.256723 |      -0.0161122   |               0.468823 |    5597 |
| GOOG    | SELL   |                 1 |    0.370709 |      -0.00174053  |               0.458363 |    5596 |
| GOOG    | SELL   |                 2 |    0.446361 |       0.00960865  |               0.448892 |    5596 |
| GOOG    | SELL   |                 3 |    0.524488 |       0.00558435  |               0.410829 |    5596 |
| GOOG    | SELL   |                 4 |    0.653431 |       0.0106521   |               0.313204 |    5597 |
| INTC    | BUY    |                 0 |    0.267075 |      -0.0054264   |               0.154884 |   22901 |
| INTC    | BUY    |                 1 |    0.37932  |      -0.00533164  |               0.11279  |   22901 |
| INTC    | BUY    |                 2 |    0.478158 |      -0.00223275  |               0.167162 |   22900 |
| INTC    | BUY    |                 3 |    0.581103 |       0.000300424 |               0.180123 |   22901 |
| INTC    | BUY    |                 4 |    0.722054 |       0.00272914  |               0.255535 |   22901 |
| INTC    | SELL   |                 0 |    0.258542 |      -0.000839701 |               0.281734 |   22901 |
| INTC    | SELL   |                 1 |    0.369159 |      -0.00267587  |               0.166543 |   22901 |
| INTC    | SELL   |                 2 |    0.44938  |      -0.000377293 |               0.217205 |   22900 |
| INTC    | SELL   |                 3 |    0.544754 |       0.00172132  |               0.273787 |   22901 |
| INTC    | SELL   |                 4 |    0.716555 |       0.00377101  |               0.329505 |   22901 |
| MSFT    | BUY    |                 0 |    0.272039 |      -0.00242959  |               0.298056 |   22687 |
| MSFT    | BUY    |                 1 |    0.381298 |      -0.00132901  |               0.2688   |   22686 |
| MSFT    | BUY    |                 2 |    0.475475 |       0.000159122 |               0.235906 |   22687 |
| MSFT    | BUY    |                 3 |    0.572311 |       0.000887772 |               0.280658 |   22686 |
| MSFT    | BUY    |                 4 |    0.71341  |       0.00235818  |               0.312514 |   22687 |
| MSFT    | SELL   |                 0 |    0.249445 |      -0.00597479  |               0.221316 |   22687 |
| MSFT    | SELL   |                 1 |    0.356531 |      -0.00242176  |               0.241559 |   22686 |
| MSFT    | SELL   |                 2 |    0.441934 |       0.000291356 |               0.282012 |   22687 |
| MSFT    | SELL   |                 3 |    0.544412 |      -0.000521908 |               0.266772 |   22686 |
| MSFT    | SELL   |                 4 |    0.702368 |      -0.000500727 |               0.222198 |   22687 |

## Distribution Summary

| Asset   | Feature                            |   Count |   NaNRate |     Mean |      Std |   Min |      Q10 |      Q50 |      Q90 |      Max |
|:--------|:-----------------------------------|--------:|----------:|---------:|---------:|------:|---------:|---------:|---------:|---------:|
| AMZN    | DecisionContext_LiquidityThinScore |  175338 |         0 | 0.500206 | 0.302338 |     0 | 0        | 0.6      | 1        | 1        |
| AMZN    | DecisionContext_ActivityScore      |  175338 |         0 | 0.495648 | 0.301228 |     0 | 0        | 0.4      | 0.8      | 1        |
| AMZN    | DecisionContext_BUYAgreementScore  |  175338 |         0 | 0.31053  | 0.279524 |     0 | 0        | 0.25     | 0.75     | 1        |
| AMZN    | DecisionContext_SELLAgreementScore |  175338 |         0 | 0.312254 | 0.279058 |     0 | 0        | 0.25     | 0.75     | 1        |
| AMZN    | DecisionContext_BUYTrendRiskScore  |  175338 |         0 | 0.514174 | 0.312829 |     0 | 0        | 0.6      | 1        | 1        |
| AMZN    | DecisionContext_SELLTrendRiskScore |  175338 |         0 | 0.517402 | 0.314485 |     0 | 0        | 0.6      | 1        | 1        |
| AMZN    | DecisionContext_BUYScore           |  175338 |         0 | 0.455063 | 0.151374 |     0 | 0.266261 | 0.442889 | 0.667651 | 0.952811 |
| AMZN    | DecisionContext_SELLScore          |  175338 |         0 | 0.45614  | 0.152458 |     0 | 0.261624 | 0.446778 | 0.664738 | 0.964552 |
| GOOG    | DecisionContext_LiquidityThinScore |  100048 |         0 | 0.499758 | 0.302784 |     0 | 0        | 0.4      | 1        | 1        |
| GOOG    | DecisionContext_ActivityScore      |  100048 |         0 | 0.491188 | 0.298908 |     0 | 0.2      | 0.4      | 1        | 1        |
| GOOG    | DecisionContext_BUYAgreementScore  |  100048 |         0 | 0.311131 | 0.276941 |     0 | 0        | 0.25     | 0.75     | 1        |
| GOOG    | DecisionContext_SELLAgreementScore |  100048 |         0 | 0.301748 | 0.26845  |     0 | 0        | 0.25     | 0.75     | 1        |
| GOOG    | DecisionContext_BUYTrendRiskScore  |  100048 |         0 | 0.516512 | 0.315224 |     0 | 0        | 0.6      | 1        | 1        |
| GOOG    | DecisionContext_SELLTrendRiskScore |  100048 |         0 | 0.514957 | 0.315636 |     0 | 0        | 0.6      | 1        | 1        |
| GOOG    | DecisionContext_BUYScore           |  100048 |         0 | 0.455168 | 0.140999 |     0 | 0.275111 | 0.447654 | 0.645757 | 0.956969 |
| GOOG    | DecisionContext_SELLScore          |  100048 |         0 | 0.452511 | 0.144289 |     0 | 0.265299 | 0.451049 | 0.64145  | 0.946    |
| INTC    | DecisionContext_LiquidityThinScore |  430718 |         0 | 0.502791 | 0.299051 |     0 | 0.2      | 0.6      | 1        | 1        |
| INTC    | DecisionContext_ActivityScore      |  430718 |         0 | 0.499818 | 0.31088  |     0 | 0        | 0.6      | 1        | 1        |
| INTC    | DecisionContext_BUYAgreementScore  |  430718 |         0 | 0.311156 | 0.401774 |     0 | 0        | 0        | 1        | 1        |
| INTC    | DecisionContext_SELLAgreementScore |  430718 |         0 | 0.301638 | 0.392143 |     0 | 0        | 0        | 1        | 1        |
| INTC    | DecisionContext_BUYTrendRiskScore  |  430718 |         0 | 0.592408 | 0.318247 |     0 | 0.2      | 0.6      | 1        | 1        |
| INTC    | DecisionContext_SELLTrendRiskScore |  430718 |         0 | 0.595612 | 0.308746 |     0 | 0.2      | 0.6      | 1        | 1        |
| INTC    | DecisionContext_BUYScore           |  430718 |         0 | 0.471671 | 0.154233 |     0 | 0.274815 | 0.465621 | 0.68081  | 0.977652 |
| INTC    | DecisionContext_SELLScore          |  430718 |         0 | 0.469932 | 0.163548 |     0 | 0.268182 | 0.456245 | 0.698329 | 0.986861 |
| MSFT    | DecisionContext_LiquidityThinScore |  443425 |         0 | 0.502271 | 0.299167 |     0 | 0        | 0.6      | 1        | 1        |
| MSFT    | DecisionContext_ActivityScore      |  443425 |         0 | 0.498559 | 0.302301 |     0 | 0        | 0.4      | 1        | 1        |
| MSFT    | DecisionContext_BUYAgreementScore  |  443425 |         0 | 0.302956 | 0.352023 |     0 | 0        | 0.25     | 0.75     | 1        |
| MSFT    | DecisionContext_SELLAgreementScore |  443425 |         0 | 0.298236 | 0.351313 |     0 | 0        | 0.25     | 0.75     | 1        |
| MSFT    | DecisionContext_BUYTrendRiskScore  |  443425 |         0 | 0.56757  | 0.321417 |     0 | 0.2      | 0.6      | 1        | 1        |
| MSFT    | DecisionContext_SELLTrendRiskScore |  443425 |         0 | 0.587531 | 0.31304  |     0 | 0.2      | 0.6      | 1        | 1        |
| MSFT    | DecisionContext_BUYScore           |  443425 |         0 | 0.464449 | 0.157167 |     0 | 0.267517 | 0.45408  | 0.677482 | 0.976434 |
| MSFT    | DecisionContext_SELLScore          |  443425 |         0 | 0.467262 | 0.158906 |     0 | 0.263958 | 0.457937 | 0.683756 | 0.98     |
