# M10.4 + Method2 ML Fusion

## Goal

Check whether Method 2 ML scores add information beyond the handcrafted M10.4 signal. All scores are normalized by train-only empirical percentiles before equal-weight fusion.

## Normalization

- M10.4 score and each ML score are mapped to 0-1 using only that asset/side's train distribution.
- Fusion score = `0.5 * M10.4_percentile + 0.5 * ML_percentile`.
- Execution uses the same causal trigger families as Method 2: FixedQ80, ProgressQ, RollingQ85.

## Headline

Best validation fusion/standalone result: `Fusion M10.4 + ML1 Ridge FutureImprove Ranker RollingQ85` with spread improvement `0.052306`.

## Validation Execute Results

| Experiment                                                      |   Buy_Adaptive |   Sell_Adaptive |   Spread_Adaptive |   Buy_Improve |   Sell_Improve |   Spread_Improve |
|:----------------------------------------------------------------|---------------:|----------------:|------------------:|--------------:|---------------:|-----------------:|
| Fusion M10.4 + ML1 Ridge FutureImprove Ranker RollingQ85        |        212.207 |         212.166 |         0.0412778 |     0.0284444 |      0.0238611 |        0.0523056 |
| Fusion M10.4 + ML1 Ridge FutureImprove Ranker ProgressQ         |        212.208 |         212.166 |         0.0419444 |     0.0270556 |      0.0245833 |        0.0516389 |
| Fusion M10.4 + ML4 XGBoost FutureImprove Ranker ProgressQ       |        212.211 |         212.167 |         0.0439444 |     0.0241111 |      0.0255278 |        0.0496389 |
| Fusion M10.4 + ML1 Ridge FutureImprove Ranker FixedQ80          |        212.21  |         212.164 |         0.0459722 |     0.0251944 |      0.0224167 |        0.0476111 |
| Fusion M10.4 + ML2 HistGB FutureImprove Ranker ProgressQ        |        212.211 |         212.164 |         0.0465278 |     0.0248333 |      0.0222222 |        0.0470556 |
| Fusion M10.4 + ML4 XGBoost FutureImprove Ranker FixedQ80        |        212.212 |         212.165 |         0.0478889 |     0.0229444 |      0.02275   |        0.0456944 |
| Fusion M10.4 + ML3 RandomForest FutureImprove Ranker ProgressQ  |        212.213 |         212.164 |         0.0483611 |     0.0225278 |      0.0226944 |        0.0452222 |
| Fusion M10.4 + ML3 RandomForest FutureImprove Ranker FixedQ80   |        212.213 |         212.163 |         0.0490278 |     0.0228056 |      0.02175   |        0.0445556 |
| Fusion M10.4 + ML2 HistGB FutureImprove Ranker RollingQ85       |        212.212 |         212.162 |         0.0499444 |     0.0233889 |      0.02025   |        0.0436389 |
| Fusion M10.4 + ML4 XGBoost FutureImprove Ranker RollingQ85      |        212.214 |         212.163 |         0.0500278 |     0.0218333 |      0.0217222 |        0.0435556 |
| Fusion M10.4 + ML3 RandomForest FutureImprove Ranker RollingQ85 |        212.213 |         212.163 |         0.0503889 |     0.0221389 |      0.0210556 |        0.0431944 |
| Fusion M10.4 + ML2 HistGB FutureImprove Ranker FixedQ80         |        212.212 |         212.161 |         0.0507222 |     0.0234444 |      0.0194167 |        0.0428611 |
| M10.4 Percentile ProgressQ                                      |        212.216 |         212.162 |         0.0540556 |     0.0189722 |      0.0205556 |        0.0395278 |
| M10.4 Percentile RollingQ85                                     |        212.217 |         212.158 |         0.0586667 |     0.0183889 |      0.0165278 |        0.0349167 |
| M10.4 Percentile FixedQ80                                       |        212.22  |         212.158 |         0.0616389 |     0.0155278 |      0.0164167 |        0.0319444 |

## Full Execute Results

| Experiment                                                      |   Buy_Adaptive |   Sell_Adaptive |   Spread_Adaptive |   Buy_Improve |   Sell_Improve |   Spread_Improve |
|:----------------------------------------------------------------|---------------:|----------------:|------------------:|--------------:|---------------:|-----------------:|
| Fusion M10.4 + ML2 HistGB FutureImprove Ranker ProgressQ        |        213.447 |         213.407 |         0.0395093 |     0.0427407 |      0.0308333 |        0.0735741 |
| Fusion M10.4 + ML3 RandomForest FutureImprove Ranker ProgressQ  |        213.448 |         213.407 |         0.0415278 |     0.0410648 |      0.0304907 |        0.0715556 |
| Fusion M10.4 + ML2 HistGB FutureImprove Ranker RollingQ85       |        213.449 |         213.406 |         0.0433056 |     0.0405833 |      0.0291944 |        0.0697778 |
| Fusion M10.4 + ML2 HistGB FutureImprove Ranker FixedQ80         |        213.451 |         213.406 |         0.0454074 |     0.0383889 |      0.029287  |        0.0676759 |
| Fusion M10.4 + ML3 RandomForest FutureImprove Ranker RollingQ85 |        213.451 |         213.405 |         0.0464167 |     0.0382222 |      0.0284444 |        0.0666667 |
| Fusion M10.4 + ML3 RandomForest FutureImprove Ranker FixedQ80   |        213.454 |         213.406 |         0.0482685 |     0.0352963 |      0.0295185 |        0.0648148 |
| Fusion M10.4 + ML1 Ridge FutureImprove Ranker ProgressQ         |        213.452 |         213.402 |         0.0506667 |     0.0372037 |      0.025213  |        0.0624167 |
| Fusion M10.4 + ML1 Ridge FutureImprove Ranker RollingQ85        |        213.453 |         213.401 |         0.0518241 |     0.0366667 |      0.0245926 |        0.0612593 |
| Fusion M10.4 + ML4 XGBoost FutureImprove Ranker ProgressQ       |        213.455 |         213.402 |         0.0533981 |     0.0343241 |      0.0253611 |        0.0596852 |
| Fusion M10.4 + ML4 XGBoost FutureImprove Ranker FixedQ80        |        213.458 |         213.403 |         0.0552593 |     0.0312778 |      0.0265463 |        0.0578241 |
| Fusion M10.4 + ML1 Ridge FutureImprove Ranker FixedQ80          |        213.456 |         213.4   |         0.0556204 |     0.0337407 |      0.0237222 |        0.057463  |
| Fusion M10.4 + ML4 XGBoost FutureImprove Ranker RollingQ85      |        213.459 |         213.402 |         0.0566852 |     0.0305    |      0.0258981 |        0.0563981 |
| M10.4 Percentile ProgressQ                                      |        213.469 |         213.394 |         0.0750556 |     0.0203333 |      0.0176944 |        0.0380278 |
| M10.4 Percentile RollingQ85                                     |        213.472 |         213.394 |         0.0778796 |     0.0174722 |      0.0177315 |        0.0352037 |
| M10.4 Percentile FixedQ80                                       |        213.472 |         213.391 |         0.0813426 |     0.017213  |      0.0145278 |        0.0317407 |

## Best Trigger By Family

| Family                                               | BestValidationExperiment                                       |   ValidationSpreadImprove |   FullSpreadImprove |
|:-----------------------------------------------------|:---------------------------------------------------------------|--------------------------:|--------------------:|
| M10.4 Percentile                                     | M10.4 Percentile ProgressQ                                     |                 0.0395278 |           0.0380278 |
| Fusion M10.4 + ML1 Ridge FutureImprove Ranker        | Fusion M10.4 + ML1 Ridge FutureImprove Ranker RollingQ85       |                 0.0523056 |           0.0612593 |
| Fusion M10.4 + ML2 HistGB FutureImprove Ranker       | Fusion M10.4 + ML2 HistGB FutureImprove Ranker ProgressQ       |                 0.0470556 |           0.0735741 |
| Fusion M10.4 + ML3 RandomForest FutureImprove Ranker | Fusion M10.4 + ML3 RandomForest FutureImprove Ranker ProgressQ |                 0.0452222 |           0.0715556 |
| Fusion M10.4 + ML4 XGBoost FutureImprove Ranker      | Fusion M10.4 + ML4 XGBoost FutureImprove Ranker ProgressQ      |                 0.0496389 |           0.0596852 |

## M10.4 vs ML Correlation Summary

| Method                                |   MeanPctSpearman |   MedianPctSpearman |   MeanRawSpearman |
|:--------------------------------------|------------------:|--------------------:|------------------:|
| ML4 XGBoost FutureImprove Ranker      |          0.646949 |            0.692156 |          0.646947 |
| ML1 Ridge FutureImprove Ranker        |          0.635557 |            0.65211  |          0.635556 |
| ML2 HistGB FutureImprove Ranker       |          0.472271 |            0.498963 |          0.472271 |
| ML3 RandomForest FutureImprove Ranker |          0.420195 |            0.43756  |          0.420194 |

## Reference Results

| Source                   | Scope      | Experiment                                               |   Buy_Improve |   Sell_Improve |   Spread_Improve |
|:-------------------------|:-----------|:---------------------------------------------------------|--------------:|---------------:|-----------------:|
| Method2 ML execute       | Full       | Execute ML2 HistGB FutureImprove Ranker ProgressQ        |     0.0501759 |      0.0316019 |        0.0817778 |
| Method2 ML execute       | Full       | Execute ML3 RandomForest FutureImprove Ranker ProgressQ  |     0.0454815 |      0.0334537 |        0.0789352 |
| Method2 ML execute       | Full       | Execute ML2 HistGB FutureImprove Ranker RollingQ85       |     0.0458426 |      0.0318056 |        0.0776481 |
| Method2 ML execute       | Full       | Execute ML3 RandomForest FutureImprove Ranker RollingQ85 |     0.0448056 |      0.0305926 |        0.0753981 |
| Method2 ML execute       | Full       | Execute ML2 HistGB FutureImprove Ranker FixedQ80         |     0.042     |      0.0300185 |        0.0720185 |
| Method2 ML execute       | Full       | Execute ML1 Ridge FutureImprove Ranker ProgressQ         |     0.0398704 |      0.0313704 |        0.0712407 |
| Method2 ML execute       | Full       | Execute ML1 Ridge FutureImprove Ranker RollingQ85        |     0.039963  |      0.0278148 |        0.0677778 |
| Method2 ML execute       | Full       | Execute ML3 RandomForest FutureImprove Ranker FixedQ80   |     0.0354352 |      0.0293426 |        0.0647778 |
| Method2 ML execute       | Full       | Execute ML4 XGBoost FutureImprove Ranker ProgressQ       |     0.036037  |      0.027537  |        0.0635741 |
| Method2 ML execute       | Full       | Execute ML1 Ridge FutureImprove Ranker FixedQ80          |     0.0366389 |      0.0252963 |        0.0619352 |
| Method2 ML execute       | Full       | Execute ML4 XGBoost FutureImprove Ranker FixedQ80        |     0.0341852 |      0.0258611 |        0.0600463 |
| Method2 ML execute       | Full       | Execute ML4 XGBoost FutureImprove Ranker RollingQ85      |     0.0340185 |      0.0253148 |        0.0593333 |
| Handcrafted final branch | Full       | M10.4 Context-Aware Conflict Fusion                      |     0.0325    |      0.0244167 |        0.0569167 |
| Handcrafted final branch | Full       | M9 TrainIC PredictiveUrgency Rescue                      |     0.0322778 |      0.0243148 |        0.0565926 |
| Method2 ML execute       | Validation | Execute ML1 Ridge FutureImprove Ranker ProgressQ         |     0.0341111 |      0.0259444 |        0.0600556 |
| Method2 ML execute       | Validation | Execute ML1 Ridge FutureImprove Ranker RollingQ85        |     0.029     |      0.025     |        0.054     |
| Method2 ML execute       | Validation | Execute ML1 Ridge FutureImprove Ranker FixedQ80          |     0.0313333 |      0.0213611 |        0.0526944 |
| Method2 ML execute       | Validation | Execute ML4 XGBoost FutureImprove Ranker ProgressQ       |     0.0248611 |      0.0213611 |        0.0462222 |
| Method2 ML execute       | Validation | Execute ML4 XGBoost FutureImprove Ranker FixedQ80        |     0.0218333 |      0.0230278 |        0.0448611 |
| Method2 ML execute       | Validation | Execute ML4 XGBoost FutureImprove Ranker RollingQ85      |     0.0228333 |      0.0213056 |        0.0441389 |
| Handcrafted final branch | Validation | M10.4 Context-Aware Conflict Fusion                      |     0.02075   |      0.0229444 |        0.0436944 |
| Method2 ML execute       | Validation | Execute ML2 HistGB FutureImprove Ranker ProgressQ        |     0.0273333 |      0.016     |        0.0433333 |
| Handcrafted final branch | Validation | M9 TrainIC PredictiveUrgency Rescue                      |     0.02075   |      0.0224722 |        0.0432222 |
| Method2 ML execute       | Validation | Execute ML3 RandomForest FutureImprove Ranker ProgressQ  |     0.0251111 |      0.0166944 |        0.0418056 |
| Method2 ML execute       | Validation | Execute ML2 HistGB FutureImprove Ranker RollingQ85       |     0.0232778 |      0.0135    |        0.0367778 |
| Method2 ML execute       | Validation | Execute ML3 RandomForest FutureImprove Ranker RollingQ85 |     0.0206667 |      0.0153056 |        0.0359722 |
| Method2 ML execute       | Validation | Execute ML3 RandomForest FutureImprove Ranker FixedQ80   |     0.0200278 |      0.0156667 |        0.0356944 |
| Method2 ML execute       | Validation | Execute ML2 HistGB FutureImprove Ranker FixedQ80         |     0.0221944 |      0.0103889 |        0.0325833 |

## Interpretation

- Low or moderate correlation means the equal-weight fusion may add complementary timing information.
- If fusion underperforms the best ML-only execute result, the ML score is already carrying the useful M10.4-like structure or the average dilutes sharp stopping signals.
- If M10.4 percentile alone is competitive, then the train-only percentile trigger is a useful fair comparison to the old handcrafted threshold.
