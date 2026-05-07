# SpreadCompression_60s

## Definition

`PastMedianSpread_60s = rolling_60s_median(Spread).shift(1)`.

`SpreadCompression_60s = (PastMedianSpread_60s - Spread) / PastMedianSpread_60s`.

BUY and SELL both trigger when current spread is tighter than the threshold. Fixed threshold is `0.05`; dynamic threshold is past-only shifted 300s q90.

## Factor columns

- `SpreadCompression_60s`

## Backtest summary

Best experiment by overall spread improvement: `SpreadCompression Dynamic` with `0.050361`.

| Experiment                |   Buy_Adaptive |   Sell_Adaptive |   Spread_Adaptive |   Buy_Improve |   Sell_Improve |   Spread_Improve |
|:--------------------------|---------------:|----------------:|------------------:|--------------:|---------------:|-----------------:|
| SpreadCompression Fixed   |        213.475 |         213.385 |         0.0904167 |     0.0142593 |     0.00840741 |        0.0226667 |
| SpreadCompression Dynamic |        213.461 |         213.398 |         0.0627222 |     0.0288889 |     0.0214722  |        0.0503611 |

## Per-asset spread improvement

| Asset   |   SpreadCompression Dynamic |   SpreadCompression Fixed |
|:--------|----------------------------:|--------------------------:|
| AMZN    |                 0.0678889   |               0.0296667   |
| GOOG    |                 0.133296    |               0.0607407   |
| INTC    |                 0.000185185 |               0.000148148 |
| MSFT    |                 7.40741e-05 |               0.000111111 |

## Trigger / fallback

| Side   | Asset   |   NTrades |   TriggerCount |   FallbackCount |   TriggerRate |   FallbackRate | Experiment                |
|:-------|:--------|----------:|---------------:|----------------:|--------------:|---------------:|:--------------------------|
| BUY    | AMZN    |       270 |            270 |               0 |     1         |      0         | SpreadCompression Fixed   |
| SELL   | AMZN    |       270 |            270 |               0 |     1         |      0         | SpreadCompression Fixed   |
| BUY    | GOOG    |       270 |            270 |               0 |     1         |      0         | SpreadCompression Fixed   |
| SELL   | GOOG    |       270 |            270 |               0 |     1         |      0         | SpreadCompression Fixed   |
| BUY    | INTC    |       270 |             34 |             236 |     0.125926  |      0.874074  | SpreadCompression Fixed   |
| SELL   | INTC    |       270 |             34 |             236 |     0.125926  |      0.874074  | SpreadCompression Fixed   |
| BUY    | MSFT    |       270 |             20 |             250 |     0.0740741 |      0.925926  | SpreadCompression Fixed   |
| SELL   | MSFT    |       270 |             20 |             250 |     0.0740741 |      0.925926  | SpreadCompression Fixed   |
| BUY    | AMZN    |       270 |            252 |              18 |     0.933333  |      0.0666667 | SpreadCompression Dynamic |
| SELL   | AMZN    |       270 |            252 |              18 |     0.933333  |      0.0666667 | SpreadCompression Dynamic |
| BUY    | GOOG    |       270 |            238 |              32 |     0.881481  |      0.118519  | SpreadCompression Dynamic |
| SELL   | GOOG    |       270 |            238 |              32 |     0.881481  |      0.118519  | SpreadCompression Dynamic |
| BUY    | INTC    |       270 |            205 |              65 |     0.759259  |      0.240741  | SpreadCompression Dynamic |
| SELL   | INTC    |       270 |            205 |              65 |     0.759259  |      0.240741  | SpreadCompression Dynamic |
| BUY    | MSFT    |       270 |            222 |              48 |     0.822222  |      0.177778  | SpreadCompression Dynamic |
| SELL   | MSFT    |       270 |            222 |              48 |     0.822222  |      0.177778  | SpreadCompression Dynamic |

## Outputs

- `data/`: slim gzipped factor data, per-minute execution detail, and cumulative-vs-upper tables.
- `tables/`: CSV tables for sanity, quantile validation, and backtest results.
- `figures/`: factor, quantile, compact dashboard, and cumulative-vs-upper plots.
