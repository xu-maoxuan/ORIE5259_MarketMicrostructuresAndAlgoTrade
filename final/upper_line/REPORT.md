# Upper Line Benchmark

This benchmark is intentionally non-causal. It assumes perfect within-minute foresight.

## Definition

- BUY executes at the minimum `AskPrice_1` observed inside the minute.
- SELL executes at the maximum `BidPrice_1` observed inside the minute.
- TWAP baseline remains the first tick of the minute.
- Improvement uses the project convention: higher is better.

## Overall Ceiling

Upper-line spread improvement over TWAP: `0.174407`.

| Metric                  |       TWAP |    Adaptive |   Improvement |
|:------------------------|-----------:|------------:|--------------:|
| Average Buy Price       | 213.489    | 213.394     |     0.0953796 |
| Average Sell Price      | 213.376    | 213.455     |     0.0790278 |
| Average BUY-SELL Spread |   0.113083 |  -0.0613241 |     0.174407  |

## Per-Asset Ceiling

| Asset   |   Buy_ImproveMean |   Sell_ImproveMean |   Spread_ImproveMean |   Buy_TriggerHit |   Sell_TriggerHit |
|:--------|------------------:|-------------------:|---------------------:|-----------------:|------------------:|
| AMZN    |         0.122148  |         0.113111   |            0.235259  |                1 |                 1 |
| GOOG    |         0.237111  |         0.185222   |            0.422333  |                1 |                 1 |
| INTC    |         0.0102222 |         0.00762963 |            0.0178519 |                1 |                 1 |
| MSFT    |         0.012037  |         0.0101481  |            0.0221852 |                1 |                 1 |

## Trigger / Fallback

| Side   | Asset   |   NTrades |   TriggerCount |   FallbackCount |   TriggerRate |   FallbackRate |
|:-------|:--------|----------:|---------------:|----------------:|--------------:|---------------:|
| BUY    | AMZN    |       270 |            270 |               0 |             1 |              0 |
| SELL   | AMZN    |       270 |            270 |               0 |             1 |              0 |
| BUY    | GOOG    |       270 |            270 |               0 |             1 |              0 |
| SELL   | GOOG    |       270 |            270 |               0 |             1 |              0 |
| BUY    | INTC    |       270 |            270 |               0 |             1 |              0 |
| SELL   | INTC    |       270 |            270 |               0 |             1 |              0 |
| BUY    | MSFT    |       270 |            270 |               0 |             1 |              0 |
| SELL   | MSFT    |       270 |            270 |               0 |             1 |              0 |

## Outputs

- `data/`: per-minute upper-line execution detail and cumulative-vs-upper table.
- `tables/`: full-sample and validation-split overall, per-asset, trigger/fallback, and describe tables.
- `figures/`: full-sample and validation-split compact dashboard and cumulative-vs-upper plots.
