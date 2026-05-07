# MPQ: MicropriceEdge_1 with QueuePressure_30s confirmation

## Definition

`Microprice_1 = (AskPrice_1 * BidSize_1 + BidPrice_1 * AskSize_1) / (BidSize_1 + AskSize_1)`.

`MicropriceEdge_1 = (Microprice_1 - MidPrice) / Spread`.

`QueuePressure_30s` is the rolling top-book replenishment/depletion pressure. BUY keeps `MicropriceEdge_1` only when `QueuePressure_30s >= 0` and triggers with `>=`; SELL keeps it only when `QueuePressure_30s <= 0` and triggers with `<=`. Fixed thresholds are `+0.10` and `-0.10`; dynamic thresholds are past-only shifted 8min q85/q15 with expanding warm-up.

## Factor columns

- `MicropriceEdge_1`
- `QueuePressure_30s`

## Backtest summary

Best experiment by overall spread improvement: `MPQ Fixed` with `0.025602`.

| Experiment   |   Buy_Adaptive |   Sell_Adaptive |   Spread_Adaptive |   Buy_Improve |   Sell_Improve |   Spread_Improve |
|:-------------|---------------:|----------------:|------------------:|--------------:|---------------:|-----------------:|
| MPQ Fixed    |        213.473 |         213.385 |         0.0874815 |     0.0166759 |     0.00892593 |        0.0256019 |
| MPQ Dynamic  |        213.471 |         213.384 |         0.0875278 |     0.0184352 |     0.00712037 |        0.0255556 |

## Per-asset spread improvement

| Asset   |   MPQ Dynamic |   MPQ Fixed |
|:--------|--------------:|------------:|
| AMZN    |    0.0324074  |  0.028037   |
| GOOG    |    0.0526667  |  0.0615556  |
| INTC    |    0.00796296 |  0.00603704 |
| MSFT    |    0.00918519 |  0.00677778 |

## Trigger / fallback

| Side   | Asset   |   NTrades |   TriggerCount |   FallbackCount |   TriggerRate |   FallbackRate | Experiment   |
|:-------|:--------|----------:|---------------:|----------------:|--------------:|---------------:|:-------------|
| BUY    | AMZN    |       270 |            256 |              14 |      0.948148 |      0.0518519 | MPQ Fixed    |
| SELL   | AMZN    |       270 |            245 |              25 |      0.907407 |      0.0925926 | MPQ Fixed    |
| BUY    | GOOG    |       270 |            246 |              24 |      0.911111 |      0.0888889 | MPQ Fixed    |
| SELL   | GOOG    |       270 |            241 |              29 |      0.892593 |      0.107407  | MPQ Fixed    |
| BUY    | INTC    |       270 |            221 |              49 |      0.818519 |      0.181481  | MPQ Fixed    |
| SELL   | INTC    |       270 |            197 |              73 |      0.72963  |      0.27037   | MPQ Fixed    |
| BUY    | MSFT    |       270 |            226 |              44 |      0.837037 |      0.162963  | MPQ Fixed    |
| SELL   | MSFT    |       270 |            241 |              29 |      0.892593 |      0.107407  | MPQ Fixed    |
| BUY    | AMZN    |       270 |            216 |              54 |      0.8      |      0.2       | MPQ Dynamic  |
| SELL   | AMZN    |       270 |            220 |              50 |      0.814815 |      0.185185  | MPQ Dynamic  |
| BUY    | GOOG    |       270 |            205 |              65 |      0.759259 |      0.240741  | MPQ Dynamic  |
| SELL   | GOOG    |       270 |            199 |              71 |      0.737037 |      0.262963  | MPQ Dynamic  |
| BUY    | INTC    |       270 |            194 |              76 |      0.718519 |      0.281481  | MPQ Dynamic  |
| SELL   | INTC    |       270 |            183 |              87 |      0.677778 |      0.322222  | MPQ Dynamic  |
| BUY    | MSFT    |       270 |            213 |              57 |      0.788889 |      0.211111  | MPQ Dynamic  |
| SELL   | MSFT    |       270 |            222 |              48 |      0.822222 |      0.177778  | MPQ Dynamic  |

## Outputs

- `data/`: slim gzipped factor data, per-minute execution detail, and cumulative-vs-upper tables.
- `tables/`: CSV tables for sanity, quantile validation, and backtest results.
- `figures/`: factor, quantile, compact dashboard, and cumulative-vs-upper plots.
