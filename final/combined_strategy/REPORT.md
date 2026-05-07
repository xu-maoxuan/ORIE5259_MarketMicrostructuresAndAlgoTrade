# Combined Strategy Prototype

This folder implements the first simple combinations from the final milestone work plan.

## Candidates

- `A MPQ Global Fixed`: global MPQ backbone.
- `B AssetAware SpreadMPQ`: AMZN/GOOG use SpreadCompression dynamic; INTC/MSFT use MPQ fixed.
- `C Layered MPQ Rescue 67pct`: primary router plus late-minute MPQ/BookSlope rescue.
- `C Layered Multi Rescue 67pct`: adds a small extra QueuePressure rescue on INTC/MSFT.
- `D Vote 2of4`, `D Vote 3of4`, `D Vote 3of5 Opportunity`: simple nonnegative voting scores.
- `E EqualWeight ZScore Q70/Q80`: asset-aware equal-weight ensemble after past-only z-score scaling.

Equal-weight selected signals: AMZN/GOOG use spread compression, MPQ, book slope, and best-so-far; INTC/MSFT use MPQ, queue pressure, book slope, and best-so-far.

## Development Split

Each asset is split by minute: first 2/3 for development train, last 1/3 for validation.
Features and thresholds are still computed point-in-time before the split evaluation.

## Validation Winner

Best validation spread improvement: `B AssetAware SpreadMPQ` = `0.039250`.

## Validation Overall

| Experiment                   |   Buy_Adaptive |   Sell_Adaptive |   Spread_Adaptive |   Buy_Improve |   Sell_Improve |   Spread_Improve |
|:-----------------------------|---------------:|----------------:|------------------:|--------------:|---------------:|-----------------:|
| A MPQ Global Fixed           |        212.223 |         212.148 |         0.0748056 |    0.0122222  |     0.00655556 |        0.0187778 |
| B AssetAware SpreadMPQ       |        212.217 |         212.163 |         0.0543333 |    0.018      |     0.02125    |        0.03925   |
| C Layered MPQ Rescue 67pct   |        212.217 |         212.163 |         0.0546667 |    0.0181389  |     0.0207778  |        0.0389167 |
| C Layered Multi Rescue 67pct |        212.217 |         212.162 |         0.0546667 |    0.0182222  |     0.0206944  |        0.0389167 |
| D Vote 2of4                  |        212.22  |         212.159 |         0.0615556 |    0.0151111  |     0.0169167  |        0.0320278 |
| D Vote 3of4                  |        212.214 |         212.157 |         0.0568333 |    0.0212778  |     0.0154722  |        0.03675   |
| D Vote 3of5 Opportunity      |        212.217 |         212.161 |         0.0553333 |    0.0185556  |     0.0196944  |        0.03825   |
| E EqualWeight ZScore Q70     |        212.227 |         212.148 |         0.0795833 |    0.00797222 |     0.00602778 |        0.014     |
| E EqualWeight ZScore Q80     |        212.223 |         212.153 |         0.0699167 |    0.0121667  |     0.0115     |        0.0236667 |

## Full In-Sample Overall

| Experiment                   |   Buy_Adaptive |   Sell_Adaptive |   Spread_Adaptive |   Buy_Improve |   Sell_Improve |   Spread_Improve |
|:-----------------------------|---------------:|----------------:|------------------:|--------------:|---------------:|-----------------:|
| A MPQ Global Fixed           |        213.473 |         213.385 |         0.0874815 |     0.0166759 |     0.00892593 |        0.0256019 |
| B AssetAware SpreadMPQ       |        213.459 |         213.399 |         0.0595833 |     0.0305926 |     0.0229074  |        0.0535    |
| C Layered MPQ Rescue 67pct   |        213.458 |         213.399 |         0.0591111 |     0.0311019 |     0.0228704  |        0.0539722 |
| C Layered Multi Rescue 67pct |        213.458 |         213.399 |         0.0593889 |     0.0309907 |     0.0227037  |        0.0536944 |
| D Vote 2of4                  |        213.468 |         213.394 |         0.0740741 |     0.0214907 |     0.0175185  |        0.0390093 |
| D Vote 3of4                  |        213.461 |         213.392 |         0.0695185 |     0.0281852 |     0.0153796  |        0.0435648 |
| D Vote 3of5 Opportunity      |        213.461 |         213.395 |         0.0656574 |     0.0288333 |     0.0185926  |        0.0474259 |
| E EqualWeight ZScore Q70     |        213.478 |         213.384 |         0.094463  |     0.0114444 |     0.00717593 |        0.0186204 |
| E EqualWeight ZScore Q80     |        213.474 |         213.388 |         0.0852778 |     0.0158704 |     0.0119352  |        0.0278056 |

## Validation Per-Asset Spread Improvement

| Asset   |   A MPQ Global Fixed |   B AssetAware SpreadMPQ |   C Layered MPQ Rescue 67pct |   C Layered Multi Rescue 67pct |   D Vote 2of4 |   D Vote 3of4 |   D Vote 3of5 Opportunity |   E EqualWeight ZScore Q70 |   E EqualWeight ZScore Q80 |
|:--------|---------------------:|-------------------------:|-----------------------------:|-------------------------------:|--------------:|--------------:|--------------------------:|---------------------------:|---------------------------:|
| AMZN    |           0.0135556  |               0.0491111  |                   0.051      |                     0.0504444  |    0.0323333  |    0.0377778  |                0.0433333  |                 0.00811111 |                 0.0201111  |
| GOOG    |           0.0515556  |               0.0978889  |                   0.0958889  |                     0.0964444  |    0.0858889  |    0.097      |                0.098      |                 0.0423333  |                 0.0666667  |
| INTC    |           0.00577778 |               0.00577778 |                   0.00522222 |                     0.00522222 |    0.00588889 |    0.00666667 |                0.00722222 |                 0.00322222 |                 0.00488889 |
| MSFT    |           0.00422222 |               0.00422222 |                   0.00355556 |                     0.00355556 |    0.004      |    0.00555556 |                0.00444444 |                 0.00233333 |                 0.003      |

## Validation Trigger / Fallback

| Side   | Asset   |   NTrades |   TriggerCount |   FallbackCount |   TriggerRate |   FallbackRate | Experiment                   |
|:-------|:--------|----------:|---------------:|----------------:|--------------:|---------------:|:-----------------------------|
| BUY    | AMZN    |        90 |             82 |               8 |      0.911111 |      0.0888889 | A MPQ Global Fixed           |
| SELL   | AMZN    |        90 |             80 |              10 |      0.888889 |      0.111111  | A MPQ Global Fixed           |
| BUY    | GOOG    |        90 |             82 |               8 |      0.911111 |      0.0888889 | A MPQ Global Fixed           |
| SELL   | GOOG    |        90 |             76 |              14 |      0.844444 |      0.155556  | A MPQ Global Fixed           |
| BUY    | INTC    |        90 |             64 |              26 |      0.711111 |      0.288889  | A MPQ Global Fixed           |
| SELL   | INTC    |        90 |             63 |              27 |      0.7      |      0.3       | A MPQ Global Fixed           |
| BUY    | MSFT    |        90 |             72 |              18 |      0.8      |      0.2       | A MPQ Global Fixed           |
| SELL   | MSFT    |        90 |             82 |               8 |      0.911111 |      0.0888889 | A MPQ Global Fixed           |
| BUY    | AMZN    |        90 |             82 |               8 |      0.911111 |      0.0888889 | B AssetAware SpreadMPQ       |
| SELL   | AMZN    |        90 |             82 |               8 |      0.911111 |      0.0888889 | B AssetAware SpreadMPQ       |
| BUY    | GOOG    |        90 |             77 |              13 |      0.855556 |      0.144444  | B AssetAware SpreadMPQ       |
| SELL   | GOOG    |        90 |             77 |              13 |      0.855556 |      0.144444  | B AssetAware SpreadMPQ       |
| BUY    | INTC    |        90 |             64 |              26 |      0.711111 |      0.288889  | B AssetAware SpreadMPQ       |
| SELL   | INTC    |        90 |             63 |              27 |      0.7      |      0.3       | B AssetAware SpreadMPQ       |
| BUY    | MSFT    |        90 |             72 |              18 |      0.8      |      0.2       | B AssetAware SpreadMPQ       |
| SELL   | MSFT    |        90 |             82 |               8 |      0.911111 |      0.0888889 | B AssetAware SpreadMPQ       |
| BUY    | AMZN    |        90 |             90 |               0 |      1        |      0         | C Layered MPQ Rescue 67pct   |
| SELL   | AMZN    |        90 |             86 |               4 |      0.955556 |      0.0444444 | C Layered MPQ Rescue 67pct   |
| BUY    | GOOG    |        90 |             84 |               6 |      0.933333 |      0.0666667 | C Layered MPQ Rescue 67pct   |
| SELL   | GOOG    |        90 |             86 |               4 |      0.955556 |      0.0444444 | C Layered MPQ Rescue 67pct   |
| BUY    | INTC    |        90 |             82 |               8 |      0.911111 |      0.0888889 | C Layered MPQ Rescue 67pct   |
| SELL   | INTC    |        90 |             79 |              11 |      0.877778 |      0.122222  | C Layered MPQ Rescue 67pct   |
| BUY    | MSFT    |        90 |             87 |               3 |      0.966667 |      0.0333333 | C Layered MPQ Rescue 67pct   |
| SELL   | MSFT    |        90 |             88 |               2 |      0.977778 |      0.0222222 | C Layered MPQ Rescue 67pct   |
| BUY    | AMZN    |        90 |             90 |               0 |      1        |      0         | C Layered Multi Rescue 67pct |
| SELL   | AMZN    |        90 |             88 |               2 |      0.977778 |      0.0222222 | C Layered Multi Rescue 67pct |
| BUY    | GOOG    |        90 |             88 |               2 |      0.977778 |      0.0222222 | C Layered Multi Rescue 67pct |
| SELL   | GOOG    |        90 |             89 |               1 |      0.988889 |      0.0111111 | C Layered Multi Rescue 67pct |
| BUY    | INTC    |        90 |             86 |               4 |      0.955556 |      0.0444444 | C Layered Multi Rescue 67pct |
| SELL   | INTC    |        90 |             80 |              10 |      0.888889 |      0.111111  | C Layered Multi Rescue 67pct |
| BUY    | MSFT    |        90 |             87 |               3 |      0.966667 |      0.0333333 | C Layered Multi Rescue 67pct |
| SELL   | MSFT    |        90 |             88 |               2 |      0.977778 |      0.0222222 | C Layered Multi Rescue 67pct |
| BUY    | AMZN    |        90 |             88 |               2 |      0.977778 |      0.0222222 | D Vote 2of4                  |
| SELL   | AMZN    |        90 |             81 |               9 |      0.9      |      0.1       | D Vote 2of4                  |
| BUY    | GOOG    |        90 |             81 |               9 |      0.9      |      0.1       | D Vote 2of4                  |
| SELL   | GOOG    |        90 |             84 |               6 |      0.933333 |      0.0666667 | D Vote 2of4                  |
| BUY    | INTC    |        90 |             82 |               8 |      0.911111 |      0.0888889 | D Vote 2of4                  |
| SELL   | INTC    |        90 |             79 |              11 |      0.877778 |      0.122222  | D Vote 2of4                  |
| BUY    | MSFT    |        90 |             86 |               4 |      0.955556 |      0.0444444 | D Vote 2of4                  |
| SELL   | MSFT    |        90 |             88 |               2 |      0.977778 |      0.0222222 | D Vote 2of4                  |
| BUY    | AMZN    |        90 |             69 |              21 |      0.766667 |      0.233333  | D Vote 3of4                  |
| SELL   | AMZN    |        90 |             63 |              27 |      0.7      |      0.3       | D Vote 3of4                  |
| BUY    | GOOG    |        90 |             62 |              28 |      0.688889 |      0.311111  | D Vote 3of4                  |
| SELL   | GOOG    |        90 |             64 |              26 |      0.711111 |      0.288889  | D Vote 3of4                  |
| BUY    | INTC    |        90 |             53 |              37 |      0.588889 |      0.411111  | D Vote 3of4                  |
| SELL   | INTC    |        90 |             55 |              35 |      0.611111 |      0.388889  | D Vote 3of4                  |
| BUY    | MSFT    |        90 |             56 |              34 |      0.622222 |      0.377778  | D Vote 3of4                  |
| SELL   | MSFT    |        90 |             73 |              17 |      0.811111 |      0.188889  | D Vote 3of4                  |
| BUY    | AMZN    |        90 |             80 |              10 |      0.888889 |      0.111111  | D Vote 3of5 Opportunity      |
| SELL   | AMZN    |        90 |             70 |              20 |      0.777778 |      0.222222  | D Vote 3of5 Opportunity      |
| BUY    | GOOG    |        90 |             71 |              19 |      0.788889 |      0.211111  | D Vote 3of5 Opportunity      |
| SELL   | GOOG    |        90 |             71 |              19 |      0.788889 |      0.211111  | D Vote 3of5 Opportunity      |
| BUY    | INTC    |        90 |             68 |              22 |      0.755556 |      0.244444  | D Vote 3of5 Opportunity      |
| SELL   | INTC    |        90 |             68 |              22 |      0.755556 |      0.244444  | D Vote 3of5 Opportunity      |
| BUY    | MSFT    |        90 |             67 |              23 |      0.744444 |      0.255556  | D Vote 3of5 Opportunity      |
| SELL   | MSFT    |        90 |             82 |               8 |      0.911111 |      0.0888889 | D Vote 3of5 Opportunity      |
| BUY    | AMZN    |        90 |             89 |               1 |      0.988889 |      0.0111111 | E EqualWeight ZScore Q70     |
| SELL   | AMZN    |        90 |             89 |               1 |      0.988889 |      0.0111111 | E EqualWeight ZScore Q70     |
| BUY    | GOOG    |        90 |             89 |               1 |      0.988889 |      0.0111111 | E EqualWeight ZScore Q70     |
| SELL   | GOOG    |        90 |             90 |               0 |      1        |      0         | E EqualWeight ZScore Q70     |
| BUY    | INTC    |        90 |             85 |               5 |      0.944444 |      0.0555556 | E EqualWeight ZScore Q70     |
| SELL   | INTC    |        90 |             85 |               5 |      0.944444 |      0.0555556 | E EqualWeight ZScore Q70     |
| BUY    | MSFT    |        90 |             87 |               3 |      0.966667 |      0.0333333 | E EqualWeight ZScore Q70     |
| SELL   | MSFT    |        90 |             89 |               1 |      0.988889 |      0.0111111 | E EqualWeight ZScore Q70     |
| BUY    | AMZN    |        90 |             89 |               1 |      0.988889 |      0.0111111 | E EqualWeight ZScore Q80     |
| SELL   | AMZN    |        90 |             89 |               1 |      0.988889 |      0.0111111 | E EqualWeight ZScore Q80     |
| BUY    | GOOG    |        90 |             89 |               1 |      0.988889 |      0.0111111 | E EqualWeight ZScore Q80     |
| SELL   | GOOG    |        90 |             89 |               1 |      0.988889 |      0.0111111 | E EqualWeight ZScore Q80     |
| BUY    | INTC    |        90 |             79 |              11 |      0.877778 |      0.122222  | E EqualWeight ZScore Q80     |
| SELL   | INTC    |        90 |             79 |              11 |      0.877778 |      0.122222  | E EqualWeight ZScore Q80     |
| BUY    | MSFT    |        90 |             86 |               4 |      0.955556 |      0.0444444 | E EqualWeight ZScore Q80     |
| SELL   | MSFT    |        90 |             89 |               1 |      0.988889 |      0.0111111 | E EqualWeight ZScore Q80     |

## Outputs

- `data/`: core factor data, per-minute execution details, and cumulative-vs-upper tables.
- `tables/`: full/train/validation comparison and trigger tables.
- `figures/`: candidate comparison bars, compact dashboards, and cumulative-vs-upper plots.
