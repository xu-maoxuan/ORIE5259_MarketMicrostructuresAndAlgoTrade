# Future Improvement Label ML

## Label

This method changes the supervised target from absolute upper-line regret to a now-vs-wait value.

- BUY label = `(remaining median ask from current tick - current ask) / train median spread`.
- SELL label = `(current bid - remaining median bid from current tick) / train median spread`.
- Higher score means current execution is better than the typical remaining opportunity in the minute.

All model features are still current/past tick features; future prices are used only as supervised labels.

## Headline

Best score-test validation method: `ML1 Ridge FutureImprove Ranker` with `0.049028`.
Best execute-test validation method: `Execute ML1 Ridge FutureImprove Ranker ProgressQ` with `0.060056`.

## Score Test Validation

| Experiment                            |   Buy_Adaptive |   Sell_Adaptive |   Spread_Adaptive |   Buy_Improve |   Sell_Improve |   Spread_Improve |
|:--------------------------------------|---------------:|----------------:|------------------:|--------------:|---------------:|-----------------:|
| ML1 Ridge FutureImprove Ranker        |        212.213 |         212.168 |         0.0445556 |     0.0224167 |      0.0266111 |        0.0490278 |
| ML2 HistGB FutureImprove Ranker       |        212.207 |         212.157 |         0.0497222 |     0.0285833 |      0.0152778 |        0.0438611 |
| M9 TrainIC PredictiveUrgency Rescue   |        212.214 |         212.163 |         0.0506111 |     0.0214167 |      0.0215556 |        0.0429722 |
| M10.4 Context-Aware Conflict Fusion   |        212.214 |         212.163 |         0.0509167 |     0.0210833 |      0.0215833 |        0.0426667 |
| B Baseline AssetAware SpreadMPQ       |        212.217 |         212.163 |         0.0543333 |     0.018     |      0.02125   |        0.03925   |
| ML4 XGBoost FutureImprove Ranker      |        212.215 |         212.16  |         0.055     |     0.0205556 |      0.0180278 |        0.0385833 |
| ML3 RandomForest FutureImprove Ranker |        212.215 |         212.156 |         0.0584722 |     0.0205833 |      0.0145278 |        0.0351111 |

## Execute Test Validation

| Experiment                                               |   Buy_Adaptive |   Sell_Adaptive |   Spread_Adaptive |   Buy_Improve |   Sell_Improve |   Spread_Improve |
|:---------------------------------------------------------|---------------:|----------------:|------------------:|--------------:|---------------:|-----------------:|
| Execute ML1 Ridge FutureImprove Ranker ProgressQ         |        212.201 |         212.168 |         0.0335278 |     0.0341111 |      0.0259444 |        0.0600556 |
| Execute ML1 Ridge FutureImprove Ranker RollingQ85        |        212.206 |         212.167 |         0.0395833 |     0.029     |      0.025     |        0.054     |
| Execute ML1 Ridge FutureImprove Ranker FixedQ80          |        212.204 |         212.163 |         0.0408889 |     0.0313333 |      0.0213611 |        0.0526944 |
| Execute ML4 XGBoost FutureImprove Ranker ProgressQ       |        212.21  |         212.163 |         0.0473611 |     0.0248611 |      0.0213611 |        0.0462222 |
| Execute ML4 XGBoost FutureImprove Ranker FixedQ80        |        212.214 |         212.165 |         0.0487222 |     0.0218333 |      0.0230278 |        0.0448611 |
| Execute ML4 XGBoost FutureImprove Ranker RollingQ85      |        212.213 |         212.163 |         0.0494444 |     0.0228333 |      0.0213056 |        0.0441389 |
| Execute ML2 HistGB FutureImprove Ranker ProgressQ        |        212.208 |         212.158 |         0.05025   |     0.0273333 |      0.016     |        0.0433333 |
| Execute ML3 RandomForest FutureImprove Ranker ProgressQ  |        212.21  |         212.158 |         0.0517778 |     0.0251111 |      0.0166944 |        0.0418056 |
| Execute ML2 HistGB FutureImprove Ranker RollingQ85       |        212.212 |         212.155 |         0.0568056 |     0.0232778 |      0.0135    |        0.0367778 |
| Execute ML3 RandomForest FutureImprove Ranker RollingQ85 |        212.215 |         212.157 |         0.0576111 |     0.0206667 |      0.0153056 |        0.0359722 |
| Execute ML3 RandomForest FutureImprove Ranker FixedQ80   |        212.215 |         212.157 |         0.0578889 |     0.0200278 |      0.0156667 |        0.0356944 |
| Execute ML2 HistGB FutureImprove Ranker FixedQ80         |        212.213 |         212.152 |         0.061     |     0.0221944 |      0.0103889 |        0.0325833 |

## Score Test Full

| Experiment                            |   Buy_Adaptive |   Sell_Adaptive |   Spread_Adaptive |   Buy_Improve |   Sell_Improve |   Spread_Improve |
|:--------------------------------------|---------------:|----------------:|------------------:|--------------:|---------------:|-----------------:|
| ML2 HistGB FutureImprove Ranker       |        213.43  |         213.414 |         0.0155556 |     0.0597407 |      0.037787  |        0.0975278 |
| ML3 RandomForest FutureImprove Ranker |        213.436 |         213.411 |         0.0248333 |     0.0534907 |      0.0347593 |        0.08825   |
| ML1 Ridge FutureImprove Ranker        |        213.448 |         213.411 |         0.0362778 |     0.0417778 |      0.0350278 |        0.0768056 |
| ML4 XGBoost FutureImprove Ranker      |        213.453 |         213.4   |         0.0536296 |     0.0360833 |      0.0233704 |        0.0594537 |
| M9 TrainIC PredictiveUrgency Rescue   |        213.457 |         213.4   |         0.0567593 |     0.0324167 |      0.0239074 |        0.0563241 |
| M10.4 Context-Aware Conflict Fusion   |        213.457 |         213.4   |         0.056787  |     0.0323796 |      0.0239167 |        0.0562963 |
| B Baseline AssetAware SpreadMPQ       |        213.459 |         213.399 |         0.0595833 |     0.0305926 |      0.0229074 |        0.0535    |

## Execute Test Full

| Experiment                                               |   Buy_Adaptive |   Sell_Adaptive |   Spread_Adaptive |   Buy_Improve |   Sell_Improve |   Spread_Improve |
|:---------------------------------------------------------|---------------:|----------------:|------------------:|--------------:|---------------:|-----------------:|
| Execute ML2 HistGB FutureImprove Ranker ProgressQ        |        213.439 |         213.408 |         0.0313056 |     0.0501759 |      0.0316019 |        0.0817778 |
| Execute ML3 RandomForest FutureImprove Ranker ProgressQ  |        213.444 |         213.41  |         0.0341481 |     0.0454815 |      0.0334537 |        0.0789352 |
| Execute ML2 HistGB FutureImprove Ranker RollingQ85       |        213.444 |         213.408 |         0.0354352 |     0.0458426 |      0.0318056 |        0.0776481 |
| Execute ML3 RandomForest FutureImprove Ranker RollingQ85 |        213.445 |         213.407 |         0.0376852 |     0.0448056 |      0.0305926 |        0.0753981 |
| Execute ML2 HistGB FutureImprove Ranker FixedQ80         |        213.447 |         213.406 |         0.0410648 |     0.042     |      0.0300185 |        0.0720185 |
| Execute ML1 Ridge FutureImprove Ranker ProgressQ         |        213.45  |         213.408 |         0.0418426 |     0.0398704 |      0.0313704 |        0.0712407 |
| Execute ML1 Ridge FutureImprove Ranker RollingQ85        |        213.45  |         213.404 |         0.0453056 |     0.039963  |      0.0278148 |        0.0677778 |
| Execute ML3 RandomForest FutureImprove Ranker FixedQ80   |        213.454 |         213.406 |         0.0483056 |     0.0354352 |      0.0293426 |        0.0647778 |
| Execute ML4 XGBoost FutureImprove Ranker ProgressQ       |        213.453 |         213.404 |         0.0495093 |     0.036037  |      0.027537  |        0.0635741 |
| Execute ML1 Ridge FutureImprove Ranker FixedQ80          |        213.453 |         213.402 |         0.0511481 |     0.0366389 |      0.0252963 |        0.0619352 |
| Execute ML4 XGBoost FutureImprove Ranker FixedQ80        |        213.455 |         213.402 |         0.053037  |     0.0341852 |      0.0258611 |        0.0600463 |
| Execute ML4 XGBoost FutureImprove Ranker RollingQ85      |        213.455 |         213.402 |         0.05375   |     0.0340185 |      0.0253148 |        0.0593333 |

## Best Execute Trigger By Model

| Method                                | BestValidationExecuteExperiment                         |   ValidationSpreadImprove |   FullSpreadImprove |
|:--------------------------------------|:--------------------------------------------------------|--------------------------:|--------------------:|
| ML1 Ridge FutureImprove Ranker        | Execute ML1 Ridge FutureImprove Ranker ProgressQ        |                 0.0600556 |           0.0712407 |
| ML2 HistGB FutureImprove Ranker       | Execute ML2 HistGB FutureImprove Ranker ProgressQ       |                 0.0433333 |           0.0817778 |
| ML3 RandomForest FutureImprove Ranker | Execute ML3 RandomForest FutureImprove Ranker ProgressQ |                 0.0418056 |           0.0789352 |
| ML4 XGBoost FutureImprove Ranker      | Execute ML4 XGBoost FutureImprove Ranker ProgressQ      |                 0.0462222 |           0.0635741 |
