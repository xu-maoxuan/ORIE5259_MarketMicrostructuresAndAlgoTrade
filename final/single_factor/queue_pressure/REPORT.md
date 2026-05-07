# QueuePressure_30s

## Definition

`QueuePressure_30s = rolling_30s_sum(DeltaBidSize_1 - DeltaAskSize_1) / rolling_30s_sum(abs(DeltaBidSize_1) + abs(DeltaAskSize_1))`, with top-book queue resets set to zero on price changes. BUY triggers with `>=`; SELL triggers with `<=`. Fixed thresholds are `+0.10` and `-0.10`; dynamic thresholds are past-only shifted 8min q85/q15.

## Factor columns

- `QueuePressure_30s`

## Backtest summary

Best experiment by overall spread improvement: `QueuePressure Fixed` with `0.019222`.

| Experiment            |   Buy_Adaptive |   Sell_Adaptive |   Spread_Adaptive |   Buy_Improve |   Sell_Improve |   Spread_Improve |
|:----------------------|---------------:|----------------:|------------------:|--------------:|---------------:|-----------------:|
| QueuePressure Fixed   |        213.478 |         213.384 |         0.0938611 |     0.0119907 |     0.00723148 |        0.0192222 |
| QueuePressure Dynamic |        213.476 |         213.38  |         0.0961296 |     0.0136944 |     0.00325926 |        0.0169537 |

## Per-asset spread improvement

| Asset   |   QueuePressure Dynamic |   QueuePressure Fixed |
|:--------|------------------------:|----------------------:|
| AMZN    |              0.0294074  |            0.030037   |
| GOOG    |              0.0308519  |            0.0389259  |
| INTC    |              0.00344444 |            0.00340741 |
| MSFT    |              0.00411111 |            0.00451852 |

## Trigger / fallback

| Side   | Asset   |   NTrades |   TriggerCount |   FallbackCount |   TriggerRate |   FallbackRate | Experiment            |
|:-------|:--------|----------:|---------------:|----------------:|--------------:|---------------:|:----------------------|
| BUY    | AMZN    |       270 |            247 |              23 |      0.914815 |      0.0851852 | QueuePressure Fixed   |
| SELL   | AMZN    |       270 |            246 |              24 |      0.911111 |      0.0888889 | QueuePressure Fixed   |
| BUY    | GOOG    |       270 |            248 |              22 |      0.918519 |      0.0814815 | QueuePressure Fixed   |
| SELL   | GOOG    |       270 |            241 |              29 |      0.892593 |      0.107407  | QueuePressure Fixed   |
| BUY    | INTC    |       270 |            242 |              28 |      0.896296 |      0.103704  | QueuePressure Fixed   |
| SELL   | INTC    |       270 |            222 |              48 |      0.822222 |      0.177778  | QueuePressure Fixed   |
| BUY    | MSFT    |       270 |            231 |              39 |      0.855556 |      0.144444  | QueuePressure Fixed   |
| SELL   | MSFT    |       270 |            246 |              24 |      0.911111 |      0.0888889 | QueuePressure Fixed   |
| BUY    | AMZN    |       270 |            193 |              77 |      0.714815 |      0.285185  | QueuePressure Dynamic |
| SELL   | AMZN    |       270 |            202 |              68 |      0.748148 |      0.251852  | QueuePressure Dynamic |
| BUY    | GOOG    |       270 |            189 |              81 |      0.7      |      0.3       | QueuePressure Dynamic |
| SELL   | GOOG    |       270 |            187 |              83 |      0.692593 |      0.307407  | QueuePressure Dynamic |
| BUY    | INTC    |       270 |            184 |              86 |      0.681481 |      0.318519  | QueuePressure Dynamic |
| SELL   | INTC    |       270 |            160 |             110 |      0.592593 |      0.407407  | QueuePressure Dynamic |
| BUY    | MSFT    |       270 |            185 |              85 |      0.685185 |      0.314815  | QueuePressure Dynamic |
| SELL   | MSFT    |       270 |            195 |              75 |      0.722222 |      0.277778  | QueuePressure Dynamic |

## Outputs

- `data/`: slim gzipped factor data, per-minute execution detail, and cumulative-vs-upper tables.
- `tables/`: CSV tables for sanity, quantile validation, and backtest results.
- `figures/`: factor, quantile, compact dashboard, and cumulative-vs-upper plots.
