# EventCalmScore

## Definition

`CurrentEventIntensity_10s = rolling_10s_sum(Size * any_event_flag)`. `PastMedianEventIntensity_60s = rolling_60s_median(CurrentEventIntensity_10s).shift(1)`. `EventCalmScore = log1p(PastMedianEventIntensity_60s) - log1p(CurrentEventIntensity_10s)`. It is a non-directional calmness gate: BUY and SELL both trigger with `>=`. Fixed threshold is `0.0`; dynamic threshold is past-only shifted 60min q95.

## Factor columns

- `EventCalmScore`

## Backtest summary

Best experiment by overall spread improvement: `EventCalm Dynamic` with `0.004778`.

| Experiment        |   Buy_Adaptive |   Sell_Adaptive |   Spread_Adaptive |   Buy_Improve |   Sell_Improve |   Spread_Improve |
|:------------------|---------------:|----------------:|------------------:|--------------:|---------------:|-----------------:|
| EventCalm Fixed   |        213.485 |         213.376 |          0.109213 |    0.00403704 |   -0.000166667 |       0.00387037 |
| EventCalm Dynamic |        213.479 |         213.371 |          0.108306 |    0.0101574  |   -0.00537963  |       0.00477778 |

## Per-asset spread improvement

| Asset   |   EventCalm Dynamic |   EventCalm Fixed |
|:--------|--------------------:|------------------:|
| AMZN    |         0.00674074  |       0.00662963  |
| GOOG    |         0.0121481   |       0.00862963  |
| INTC    |         0.000111111 |       0.000111111 |
| MSFT    |         0.000111111 |       0.000111111 |

## Trigger / fallback

| Side   | Asset   |   NTrades |   TriggerCount |   FallbackCount |   TriggerRate |   FallbackRate | Experiment        |
|:-------|:--------|----------:|---------------:|----------------:|--------------:|---------------:|:------------------|
| BUY    | AMZN    |       270 |            270 |               0 |      1        |       0        | EventCalm Fixed   |
| SELL   | AMZN    |       270 |            270 |               0 |      1        |       0        | EventCalm Fixed   |
| BUY    | GOOG    |       270 |            270 |               0 |      1        |       0        | EventCalm Fixed   |
| SELL   | GOOG    |       270 |            270 |               0 |      1        |       0        | EventCalm Fixed   |
| BUY    | INTC    |       270 |            270 |               0 |      1        |       0        | EventCalm Fixed   |
| SELL   | INTC    |       270 |            270 |               0 |      1        |       0        | EventCalm Fixed   |
| BUY    | MSFT    |       270 |            270 |               0 |      1        |       0        | EventCalm Fixed   |
| SELL   | MSFT    |       270 |            270 |               0 |      1        |       0        | EventCalm Fixed   |
| BUY    | AMZN    |       270 |            226 |              44 |      0.837037 |       0.162963 | EventCalm Dynamic |
| SELL   | AMZN    |       270 |            226 |              44 |      0.837037 |       0.162963 | EventCalm Dynamic |
| BUY    | GOOG    |       270 |            200 |              70 |      0.740741 |       0.259259 | EventCalm Dynamic |
| SELL   | GOOG    |       270 |            200 |              70 |      0.740741 |       0.259259 | EventCalm Dynamic |
| BUY    | INTC    |       270 |            227 |              43 |      0.840741 |       0.159259 | EventCalm Dynamic |
| SELL   | INTC    |       270 |            227 |              43 |      0.840741 |       0.159259 | EventCalm Dynamic |
| BUY    | MSFT    |       270 |            227 |              43 |      0.840741 |       0.159259 | EventCalm Dynamic |
| SELL   | MSFT    |       270 |            227 |              43 |      0.840741 |       0.159259 | EventCalm Dynamic |

## Outputs

- `data/`: slim gzipped factor data, per-minute execution detail, and cumulative-vs-upper tables.
- `tables/`: CSV tables for sanity, quantile validation, and backtest results.
- `figures/`: factor, quantile, compact dashboard, and cumulative-vs-upper plots.
