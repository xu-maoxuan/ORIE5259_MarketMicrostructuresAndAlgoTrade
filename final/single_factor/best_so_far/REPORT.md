# Best-So-Far Edge

## Definition

Within each minute, `PrevBestAskSoFar` is the previous cumulative minimum ask and `PrevBestBidSoFar` is the previous cumulative maximum bid. `BuyBestSoFarEdge = PrevBestAskSoFar - AskPrice_1`; `SellBestSoFarEdge = BidPrice_1 - PrevBestBidSoFar`. The first tick in each minute is NaN, so it cannot trigger. Fixed thresholds use `> 0`; dynamic thresholds are past-only shifted 1000-tick q99.7.

## Factor columns

- `BuyBestSoFarEdge`
- `SellBestSoFarEdge`

## Backtest summary

Best experiment by overall spread improvement: `BestSoFar Dynamic` with `0.012491`.

| Experiment        |   Buy_Adaptive |   Sell_Adaptive |   Spread_Adaptive |   Buy_Improve |   Sell_Improve |   Spread_Improve |
|:------------------|---------------:|----------------:|------------------:|--------------:|---------------:|-----------------:|
| BestSoFar Fixed   |        213.483 |         213.374 |          0.109343 |    0.00658333 |    -0.00284259 |       0.00374074 |
| BestSoFar Dynamic |        213.478 |         213.378 |          0.100593 |    0.0110833  |     0.00140741 |       0.0124907  |

## Per-asset spread improvement

| Asset   |   BestSoFar Dynamic |   BestSoFar Fixed |
|:--------|--------------------:|------------------:|
| AMZN    |         0.00485185  |       -0.00362963 |
| GOOG    |         0.0468519   |        0.0221111  |
| INTC    |        -0.00122222  |       -0.00177778 |
| MSFT    |        -0.000518519 |       -0.00174074 |

## Trigger / fallback

| Side   | Asset   |   NTrades |   TriggerCount |   FallbackCount |   TriggerRate |   FallbackRate | Experiment        |
|:-------|:--------|----------:|---------------:|----------------:|--------------:|---------------:|:------------------|
| BUY    | AMZN    |       270 |            231 |              39 |      0.855556 |       0.144444 | BestSoFar Fixed   |
| SELL   | AMZN    |       270 |            224 |              46 |      0.82963  |       0.17037  | BestSoFar Fixed   |
| BUY    | GOOG    |       270 |            230 |              40 |      0.851852 |       0.148148 | BestSoFar Fixed   |
| SELL   | GOOG    |       270 |            222 |              48 |      0.822222 |       0.177778 | BestSoFar Fixed   |
| BUY    | INTC    |       270 |            134 |             136 |      0.496296 |       0.503704 | BestSoFar Fixed   |
| SELL   | INTC    |       270 |            123 |             147 |      0.455556 |       0.544444 | BestSoFar Fixed   |
| BUY    | MSFT    |       270 |            149 |             121 |      0.551852 |       0.448148 | BestSoFar Fixed   |
| SELL   | MSFT    |       270 |            141 |             129 |      0.522222 |       0.477778 | BestSoFar Fixed   |
| BUY    | AMZN    |       270 |            210 |              60 |      0.777778 |       0.222222 | BestSoFar Dynamic |
| SELL   | AMZN    |       270 |            195 |              75 |      0.722222 |       0.277778 | BestSoFar Dynamic |
| BUY    | GOOG    |       270 |            171 |              99 |      0.633333 |       0.366667 | BestSoFar Dynamic |
| SELL   | GOOG    |       270 |            182 |              88 |      0.674074 |       0.325926 | BestSoFar Dynamic |
| BUY    | INTC    |       270 |            161 |             109 |      0.596296 |       0.403704 | BestSoFar Dynamic |
| SELL   | INTC    |       270 |            164 |             106 |      0.607407 |       0.392593 | BestSoFar Dynamic |
| BUY    | MSFT    |       270 |            178 |              92 |      0.659259 |       0.340741 | BestSoFar Dynamic |
| SELL   | MSFT    |       270 |            184 |              86 |      0.681481 |       0.318519 | BestSoFar Dynamic |

## Outputs

- `data/`: slim gzipped factor data, per-minute execution detail, and cumulative-vs-upper tables.
- `tables/`: CSV tables for sanity, quantile validation, and backtest results.
- `figures/`: factor, quantile, compact dashboard, and cumulative-vs-upper plots.
