# BookSlopeImbalance_5

## Definition

`AskSlope_5` and `BidSlope_5` are visible-size weighted average distances from the best ask/bid to deeper book levels. `BookSlopeImbalance_5 = (AskSlope_5 - BidSlope_5) / (AskSlope_5 + BidSlope_5)`. Positive values mean the ask ladder is relatively steeper/thinner. BUY triggers with `>=`; SELL triggers with `<=`. Fixed thresholds are `+0.05` and `-0.05`; dynamic thresholds are past-only shifted 1000-tick q85/q15.

## Factor columns

- `BookSlopeImbalance_5`

## Backtest summary

Best experiment by overall spread improvement: `BookSlope Dynamic` with `0.027463`.

| Experiment        |   Buy_Adaptive |   Sell_Adaptive |   Spread_Adaptive |   Buy_Improve |   Sell_Improve |   Spread_Improve |
|:------------------|---------------:|----------------:|------------------:|--------------:|---------------:|-----------------:|
| BookSlope Fixed   |        213.478 |         213.385 |         0.0935185 |     0.0112593 |     0.00830556 |        0.0195648 |
| BookSlope Dynamic |        213.474 |         213.388 |         0.0856204 |     0.0155556 |     0.0119074  |        0.027463  |

## Per-asset spread improvement

| Asset   |   BookSlope Dynamic |   BookSlope Fixed |
|:--------|--------------------:|------------------:|
| AMZN    |          0.0417037  |        0.0211481  |
| GOOG    |          0.0604074  |        0.0468889  |
| INTC    |          0.00403704 |        0.00522222 |
| MSFT    |          0.0037037  |        0.005      |

## Trigger / fallback

| Side   | Asset   |   NTrades |   TriggerCount |   FallbackCount |   TriggerRate |   FallbackRate | Experiment        |
|:-------|:--------|----------:|---------------:|----------------:|--------------:|---------------:|:------------------|
| BUY    | AMZN    |       270 |            268 |               2 |      0.992593 |     0.00740741 | BookSlope Fixed   |
| SELL   | AMZN    |       270 |            269 |               1 |      0.996296 |     0.0037037  | BookSlope Fixed   |
| BUY    | GOOG    |       270 |            266 |               4 |      0.985185 |     0.0148148  | BookSlope Fixed   |
| SELL   | GOOG    |       270 |            270 |               0 |      1        |     0          | BookSlope Fixed   |
| BUY    | INTC    |       270 |            241 |              29 |      0.892593 |     0.107407   | BookSlope Fixed   |
| SELL   | INTC    |       270 |            231 |              39 |      0.855556 |     0.144444   | BookSlope Fixed   |
| BUY    | MSFT    |       270 |            240 |              30 |      0.888889 |     0.111111   | BookSlope Fixed   |
| SELL   | MSFT    |       270 |            264 |               6 |      0.977778 |     0.0222222  | BookSlope Fixed   |
| BUY    | AMZN    |       270 |            253 |              17 |      0.937037 |     0.062963   | BookSlope Dynamic |
| SELL   | AMZN    |       270 |            262 |               8 |      0.97037  |     0.0296296  | BookSlope Dynamic |
| BUY    | GOOG    |       270 |            249 |              21 |      0.922222 |     0.0777778  | BookSlope Dynamic |
| SELL   | GOOG    |       270 |            257 |              13 |      0.951852 |     0.0481481  | BookSlope Dynamic |
| BUY    | INTC    |       270 |            259 |              11 |      0.959259 |     0.0407407  | BookSlope Dynamic |
| SELL   | INTC    |       270 |            240 |              30 |      0.888889 |     0.111111   | BookSlope Dynamic |
| BUY    | MSFT    |       270 |            262 |               8 |      0.97037  |     0.0296296  | BookSlope Dynamic |
| SELL   | MSFT    |       270 |            262 |               8 |      0.97037  |     0.0296296  | BookSlope Dynamic |

## Outputs

- `data/`: slim gzipped factor data, per-minute execution detail, and cumulative-vs-upper tables.
- `tables/`: CSV tables for sanity, quantile validation, and backtest results.
- `figures/`: factor, quantile, compact dashboard, and cumulative-vs-upper plots.
