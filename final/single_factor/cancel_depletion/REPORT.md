# CancelDepletionPressure_30s

## Definition

`CancelDeleteFlag = max(PartialCancel, FullDelete)`. `CancelDepletionPressure_30s = rolling_30s_sum(-Direction * Size * CancelDeleteFlag) / rolling_30s_sum(Size * CancelDeleteFlag)`. Positive values mean ask-side liquidity depletion pressure; negative values mean bid-side depletion pressure. BUY triggers with `>=`; SELL triggers with `<=`. Fixed thresholds are `+0.10` and `-0.10`; dynamic thresholds are past-only shifted 30min q85/q15.

## Factor columns

- `CancelDepletionPressure_30s`

## Backtest summary

Best experiment by overall spread improvement: `CancelDepletion Fixed` with `0.005574`.

| Experiment              |   Buy_Adaptive |   Sell_Adaptive |   Spread_Adaptive |   Buy_Improve |   Sell_Improve |   Spread_Improve |
|:------------------------|---------------:|----------------:|------------------:|--------------:|---------------:|-----------------:|
| CancelDepletion Fixed   |        213.483 |         213.376 |          0.107509 |    0.00626852 |   -0.000694444 |       0.00557407 |
| CancelDepletion Dynamic |        213.482 |         213.372 |          0.110519 |    0.00737037 |   -0.00480556  |       0.00256481 |

## Per-asset spread improvement

| Asset   |   CancelDepletion Dynamic |   CancelDepletion Fixed |
|:--------|--------------------------:|------------------------:|
| AMZN    |               -0.00218519 |             0.000222222 |
| GOOG    |                0.0154074  |             0.0232963   |
| INTC    |               -0.00107407 |            -0.000185185 |
| MSFT    |               -0.00188889 |            -0.00103704  |

## Trigger / fallback

| Side   | Asset   |   NTrades |   TriggerCount |   FallbackCount |   TriggerRate |   FallbackRate | Experiment              |
|:-------|:--------|----------:|---------------:|----------------:|--------------:|---------------:|:------------------------|
| BUY    | AMZN    |       270 |            175 |              95 |      0.648148 |      0.351852  | CancelDepletion Fixed   |
| SELL   | AMZN    |       270 |            216 |              54 |      0.8      |      0.2       | CancelDepletion Fixed   |
| BUY    | GOOG    |       270 |            223 |              47 |      0.825926 |      0.174074  | CancelDepletion Fixed   |
| SELL   | GOOG    |       270 |            237 |              33 |      0.877778 |      0.122222  | CancelDepletion Fixed   |
| BUY    | INTC    |       270 |            225 |              45 |      0.833333 |      0.166667  | CancelDepletion Fixed   |
| SELL   | INTC    |       270 |            257 |              13 |      0.951852 |      0.0481481 | CancelDepletion Fixed   |
| BUY    | MSFT    |       270 |            248 |              22 |      0.918519 |      0.0814815 | CancelDepletion Fixed   |
| SELL   | MSFT    |       270 |            240 |              30 |      0.888889 |      0.111111  | CancelDepletion Fixed   |
| BUY    | AMZN    |       270 |            138 |             132 |      0.511111 |      0.488889  | CancelDepletion Dynamic |
| SELL   | AMZN    |       270 |            160 |             110 |      0.592593 |      0.407407  | CancelDepletion Dynamic |
| BUY    | GOOG    |       270 |            149 |             121 |      0.551852 |      0.448148  | CancelDepletion Dynamic |
| SELL   | GOOG    |       270 |            140 |             130 |      0.518519 |      0.481481  | CancelDepletion Dynamic |
| BUY    | INTC    |       270 |            153 |             117 |      0.566667 |      0.433333  | CancelDepletion Dynamic |
| SELL   | INTC    |       270 |            127 |             143 |      0.47037  |      0.52963   | CancelDepletion Dynamic |
| BUY    | MSFT    |       270 |            152 |             118 |      0.562963 |      0.437037  | CancelDepletion Dynamic |
| SELL   | MSFT    |       270 |            179 |              91 |      0.662963 |      0.337037  | CancelDepletion Dynamic |

## Outputs

- `data/`: slim gzipped factor data, per-minute execution detail, and cumulative-vs-upper tables.
- `tables/`: CSV tables for sanity, quantile validation, and backtest results.
- `figures/`: factor, quantile, compact dashboard, and cumulative-vs-upper plots.
