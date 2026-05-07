# ML Execute Test

## Goal

Convert score_test model scores into a causal sequential execution process. At each tick, the strategy only sees current and past information. It executes immediately when the current score crosses a pre-calibrated or causal threshold; otherwise it keeps waiting until fallback at the last tick.

## Trigger Methods

- `FixedQ80`: per asset/side/model train 80% score quantile.
- `ProgressQ`: train progress-bucket thresholds. Early uses q90, middle uses q80, late uses q65.
- `RollingQ85`: causal rolling 30-minute q85 threshold on past scores, filled by train q80 during warmup.

## Headline

Best validation execute test: `Execute ML1 Ridge NegativeRegret Ranker RollingQ85` with spread improvement `0.037194`.

## Validation Overall

| Experiment                                                |   Buy_Adaptive |   Sell_Adaptive |   Spread_Adaptive |   Buy_Improve |   Sell_Improve |   Spread_Improve |
|:----------------------------------------------------------|---------------:|----------------:|------------------:|--------------:|---------------:|-----------------:|
| Execute ML1 Ridge NegativeRegret Ranker RollingQ85        |        212.216 |         212.16  |         0.0563889 |    0.0194167  |     0.0177778  |        0.0371944 |
| Execute ML1 Ridge NegativeRegret Ranker ProgressQ         |        212.217 |         212.156 |         0.0614167 |    0.0184167  |     0.01375    |        0.0321667 |
| Execute ML2 HistGB NegativeRegret Ranker RollingQ85       |        212.222 |         212.159 |         0.063     |    0.0129722  |     0.0176111  |        0.0305833 |
| Execute ML1 Ridge NegativeRegret Ranker FixedQ80          |        212.218 |         212.149 |         0.0686667 |    0.01725    |     0.00766667 |        0.0249167 |
| Execute ML4 XGBoost NegativeRegret Ranker FixedQ80        |        212.219 |         212.15  |         0.0695    |    0.016      |     0.00808333 |        0.0240833 |
| Execute ML4 XGBoost NegativeRegret Ranker RollingQ85      |        212.224 |         212.154 |         0.0703333 |    0.0111667  |     0.0120833  |        0.02325   |
| Execute ML2 HistGB NegativeRegret Ranker ProgressQ        |        212.225 |         212.153 |         0.0718333 |    0.0101944  |     0.0115556  |        0.02175   |
| Execute ML4 XGBoost NegativeRegret Ranker ProgressQ       |        212.223 |         212.15  |         0.0726944 |    0.0124722  |     0.00841667 |        0.0208889 |
| Execute ML2 HistGB NegativeRegret Ranker FixedQ80         |        212.225 |         212.15  |         0.0745278 |    0.0108333  |     0.00822222 |        0.0190556 |
| Execute ML3 RandomForest NegativeRegret Ranker FixedQ80   |        212.225 |         212.15  |         0.0746389 |    0.0103056  |     0.00863889 |        0.0189444 |
| Execute ML3 RandomForest NegativeRegret Ranker ProgressQ  |        212.225 |         212.149 |         0.0758889 |    0.0104167  |     0.00727778 |        0.0176944 |
| Execute ML3 RandomForest NegativeRegret Ranker RollingQ85 |        212.226 |         212.148 |         0.0783889 |    0.00922222 |     0.00597222 |        0.0151944 |

## Full Overall

| Experiment                                                |   Buy_Adaptive |   Sell_Adaptive |   Spread_Adaptive |   Buy_Improve |   Sell_Improve |   Spread_Improve |
|:----------------------------------------------------------|---------------:|----------------:|------------------:|--------------:|---------------:|-----------------:|
| Execute ML2 HistGB NegativeRegret Ranker ProgressQ        |        213.45  |         213.398 |         0.0521574 |     0.0394815 |     0.0214444  |        0.0609259 |
| Execute ML2 HistGB NegativeRegret Ranker FixedQ80         |        213.449 |         213.397 |         0.0524815 |     0.040037  |     0.0205648  |        0.0606019 |
| Execute ML2 HistGB NegativeRegret Ranker RollingQ85       |        213.453 |         213.4   |         0.0529907 |     0.0366481 |     0.0234444  |        0.0600926 |
| Execute ML3 RandomForest NegativeRegret Ranker FixedQ80   |        213.454 |         213.397 |         0.0572963 |     0.0353519 |     0.0204352  |        0.055787  |
| Execute ML3 RandomForest NegativeRegret Ranker ProgressQ  |        213.454 |         213.395 |         0.0581389 |     0.0359815 |     0.018963   |        0.0549444 |
| Execute ML3 RandomForest NegativeRegret Ranker RollingQ85 |        213.456 |         213.394 |         0.0618426 |     0.0332963 |     0.0179444  |        0.0512407 |
| Execute ML1 Ridge NegativeRegret Ranker RollingQ85        |        213.455 |         213.392 |         0.0624444 |     0.034713  |     0.0159259  |        0.0506389 |
| Execute ML1 Ridge NegativeRegret Ranker ProgressQ         |        213.455 |         213.39  |         0.0658796 |     0.034     |     0.0132037  |        0.0472037 |
| Execute ML1 Ridge NegativeRegret Ranker FixedQ80          |        213.456 |         213.386 |         0.0705833 |     0.0332407 |     0.00925926 |        0.0425    |
| Execute ML4 XGBoost NegativeRegret Ranker ProgressQ       |        213.464 |         213.388 |         0.0761204 |     0.0250463 |     0.0119167  |        0.036963  |
| Execute ML4 XGBoost NegativeRegret Ranker FixedQ80        |        213.462 |         213.385 |         0.0766759 |     0.0275093 |     0.00889815 |        0.0364074 |
| Execute ML4 XGBoost NegativeRegret Ranker RollingQ85      |        213.465 |         213.387 |         0.0785833 |     0.0243519 |     0.0101481  |        0.0345    |

## Best Execute Trigger By Model

| Method                                 | BestValidationExecuteExperiment                         |   ValidationSpreadImprove |   FullSpreadImprove |
|:---------------------------------------|:--------------------------------------------------------|--------------------------:|--------------------:|
| ML1 Ridge NegativeRegret Ranker        | Execute ML1 Ridge NegativeRegret Ranker RollingQ85      |                 0.0371944 |           0.0506389 |
| ML2 HistGB NegativeRegret Ranker       | Execute ML2 HistGB NegativeRegret Ranker RollingQ85     |                 0.0305833 |           0.0600926 |
| ML3 RandomForest NegativeRegret Ranker | Execute ML3 RandomForest NegativeRegret Ranker FixedQ80 |                 0.0189444 |           0.055787  |
| ML4 XGBoost NegativeRegret Ranker      | Execute ML4 XGBoost NegativeRegret Ranker FixedQ80      |                 0.0240833 |           0.0364074 |

## Score Test vs Execute Test Summary

| TestType              | Experiment                                                |   Buy_Adaptive |   Sell_Adaptive |   Spread_Adaptive |   Buy_Improve |   Sell_Improve |   Spread_Improve |
|:----------------------|:----------------------------------------------------------|---------------:|----------------:|------------------:|--------------:|---------------:|-----------------:|
| ExecuteTestSequential | Execute ML1 Ridge NegativeRegret Ranker RollingQ85        |        212.216 |         212.16  |        0.0563889  |    0.0194167  |     0.0177778  |        0.0371944 |
| ExecuteTestSequential | Execute ML1 Ridge NegativeRegret Ranker ProgressQ         |        212.217 |         212.156 |        0.0614167  |    0.0184167  |     0.01375    |        0.0321667 |
| ExecuteTestSequential | Execute ML2 HistGB NegativeRegret Ranker RollingQ85       |        212.222 |         212.159 |        0.063      |    0.0129722  |     0.0176111  |        0.0305833 |
| ExecuteTestSequential | Execute ML1 Ridge NegativeRegret Ranker FixedQ80          |        212.218 |         212.149 |        0.0686667  |    0.01725    |     0.00766667 |        0.0249167 |
| ExecuteTestSequential | Execute ML4 XGBoost NegativeRegret Ranker FixedQ80        |        212.219 |         212.15  |        0.0695     |    0.016      |     0.00808333 |        0.0240833 |
| ExecuteTestSequential | Execute ML4 XGBoost NegativeRegret Ranker RollingQ85      |        212.224 |         212.154 |        0.0703333  |    0.0111667  |     0.0120833  |        0.02325   |
| ExecuteTestSequential | Execute ML2 HistGB NegativeRegret Ranker ProgressQ        |        212.225 |         212.153 |        0.0718333  |    0.0101944  |     0.0115556  |        0.02175   |
| ExecuteTestSequential | Execute ML4 XGBoost NegativeRegret Ranker ProgressQ       |        212.223 |         212.15  |        0.0726944  |    0.0124722  |     0.00841667 |        0.0208889 |
| ExecuteTestSequential | Execute ML2 HistGB NegativeRegret Ranker FixedQ80         |        212.225 |         212.15  |        0.0745278  |    0.0108333  |     0.00822222 |        0.0190556 |
| ExecuteTestSequential | Execute ML3 RandomForest NegativeRegret Ranker FixedQ80   |        212.225 |         212.15  |        0.0746389  |    0.0103056  |     0.00863889 |        0.0189444 |
| ExecuteTestSequential | Execute ML3 RandomForest NegativeRegret Ranker ProgressQ  |        212.225 |         212.149 |        0.0758889  |    0.0104167  |     0.00727778 |        0.0176944 |
| ExecuteTestSequential | Execute ML3 RandomForest NegativeRegret Ranker RollingQ85 |        212.226 |         212.148 |        0.0783889  |    0.00922222 |     0.00597222 |        0.0151944 |
| ScoreTestArgmax       | ML1 Ridge NegativeRegret Ranker                           |        212.181 |         212.196 |       -0.0152778  |    0.0541667  |     0.0546944  |        0.108861  |
| ScoreTestArgmax       | ML2 HistGB NegativeRegret Ranker                          |        212.179 |         212.195 |       -0.0150278  |    0.0558333  |     0.0527778  |        0.108611  |
| ScoreTestArgmax       | ML3 RandomForest NegativeRegret Ranker                    |        212.18  |         212.188 |       -0.00775    |    0.0549167  |     0.0464167  |        0.101333  |
| ScoreTestArgmax       | ML4 XGBoost NegativeRegret Ranker                         |        212.191 |         212.181 |        0.00994444 |    0.0448333  |     0.0388056  |        0.0836389 |
| ScoreTestArgmax       | M9 TrainIC PredictiveUrgency Rescue                       |        212.214 |         212.163 |        0.0506111  |    0.0214167  |     0.0215556  |        0.0429722 |
| ScoreTestArgmax       | M10.4 Context-Aware Conflict Fusion                       |        212.214 |         212.163 |        0.0509167  |    0.0210833  |     0.0215833  |        0.0426667 |
| ScoreTestArgmax       | B Baseline AssetAware SpreadMPQ                           |        212.217 |         212.163 |        0.0543333  |    0.018      |     0.02125    |        0.03925   |

## Interpretation

- The execute_test results are the causal version: no within-minute argmax is allowed.
- The gap between score_test and execute_test measures how much performance was coming from the oracle choice of the highest score after seeing the whole minute.
- If a model has strong score_test performance but weak execute_test performance, the score can rank good ticks but the stopping threshold is not yet converting that score efficiently.
- ProgressQ is designed to be more execution-aware: it is stricter early and easier to trigger late, reducing both premature trades and last-tick fallback.
