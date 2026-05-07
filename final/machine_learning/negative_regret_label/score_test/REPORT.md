# Machine Learning Execution Research

## 方法概述

本文件夹按 `ML_PLAN.md` 实现了第一轮 upper-line supervised learning 实验。

- `ML1 Ridge NegativeRegret Ranker`：用 train-only 缩放后的 causal features 预测 negative regret，是可解释的线性 ranker。
- `ML2 HistGB NegativeRegret Ranker`：使用同一套标签和特征，但允许非线性 feature interaction。
- `ML3 RandomForest NegativeRegret Ranker`：使用 Random Forest 作为非线性 bagging tree baseline。
- `ML4 XGBoost NegativeRegret Ranker`：使用 XGBoost 作为 gradient boosting tree model。
- 四个 asset、BUY/SELL 都是单独训练。
- 训练标签只来自 upper-line regret，绝不作为特征进入模型。
- 回测时每分钟选择模型 score 最高的 tick 成交。因此这是 score quality / argmax diagnostic，不是严格 causal execute 策略。

## Headline

Validation 最好方法：`ML1 Ridge NegativeRegret Ranker`，Spread improvement = `0.108861`。
M10.4 validation spread improvement = `0.042667`。

## Validation Overall

| Experiment                             |   Buy_Adaptive |   Sell_Adaptive |   Spread_Adaptive |   Buy_Improve |   Sell_Improve |   Spread_Improve |
|:---------------------------------------|---------------:|----------------:|------------------:|--------------:|---------------:|-----------------:|
| B Baseline AssetAware SpreadMPQ        |        212.217 |         212.163 |        0.0543333  |     0.018     |      0.02125   |        0.03925   |
| M9 TrainIC PredictiveUrgency Rescue    |        212.214 |         212.163 |        0.0506111  |     0.0214167 |      0.0215556 |        0.0429722 |
| M10.4 Context-Aware Conflict Fusion    |        212.214 |         212.163 |        0.0509167  |     0.0210833 |      0.0215833 |        0.0426667 |
| ML1 Ridge NegativeRegret Ranker        |        212.181 |         212.196 |       -0.0152778  |     0.0541667 |      0.0546944 |        0.108861  |
| ML2 HistGB NegativeRegret Ranker       |        212.18  |         212.195 |       -0.0150278  |     0.0558333 |      0.0527778 |        0.108611  |
| ML3 RandomForest NegativeRegret Ranker |        212.18  |         212.188 |       -0.00775    |     0.0549167 |      0.0464167 |        0.101333  |
| ML4 XGBoost NegativeRegret Ranker      |        212.191 |         212.181 |        0.00994444 |     0.0448333 |      0.0388056 |        0.0836389 |

## Full Overall

| Experiment                             |   Buy_Adaptive |   Sell_Adaptive |   Spread_Adaptive |   Buy_Improve |   Sell_Improve |   Spread_Improve |
|:---------------------------------------|---------------:|----------------:|------------------:|--------------:|---------------:|-----------------:|
| B Baseline AssetAware SpreadMPQ        |        213.459 |         213.399 |        0.0595833  |     0.0305926 |      0.0229074 |        0.0535    |
| M9 TrainIC PredictiveUrgency Rescue    |        213.457 |         213.4   |        0.0567593  |     0.0324167 |      0.0239074 |        0.0563241 |
| M10.4 Context-Aware Conflict Fusion    |        213.457 |         213.4   |        0.056787   |     0.0323796 |      0.0239167 |        0.0562963 |
| ML1 Ridge NegativeRegret Ranker        |        213.41  |         213.444 |       -0.0332407  |     0.0792037 |      0.0671204 |        0.146324  |
| ML2 HistGB NegativeRegret Ranker       |        213.406 |         213.445 |       -0.0383148  |     0.0832778 |      0.0681204 |        0.151398  |
| ML3 RandomForest NegativeRegret Ranker |        213.407 |         213.441 |       -0.0338796  |     0.0824167 |      0.0645463 |        0.146963  |
| ML4 XGBoost NegativeRegret Ranker      |        213.424 |         213.426 |       -0.00177778 |     0.0650278 |      0.0498333 |        0.114861  |

## Validation Per-Asset Spread Improvement

| Asset   |   B Baseline AssetAware SpreadMPQ |   M10.4 Context-Aware Conflict Fusion |   M9 TrainIC PredictiveUrgency Rescue |   ML1 Ridge NegativeRegret Ranker |   ML2 HistGB NegativeRegret Ranker |   ML3 RandomForest NegativeRegret Ranker |   ML4 XGBoost NegativeRegret Ranker |
|:--------|----------------------------------:|--------------------------------------:|--------------------------------------:|----------------------------------:|-----------------------------------:|-----------------------------------------:|------------------------------------:|
| AMZN    |                        0.0491111  |                            0.0523333  |                            0.052      |                         0.132222  |                         0.131778   |                               0.123444   |                           0.0751111 |
| GOOG    |                        0.0978889  |                            0.102889   |                            0.104556   |                         0.275778  |                         0.281889   |                               0.266111   |                           0.236556  |
| INTC    |                        0.00577778 |                            0.00822222 |                            0.00822222 |                         0.0115556 |                         0.0115556  |                               0.008      |                           0.0102222 |
| MSFT    |                        0.00422222 |                            0.00722222 |                            0.00711111 |                         0.0158889 |                         0.00922222 |                               0.00777778 |                           0.0126667 |

## Upper-Line Capture Ratio

| Scope      | Method                                 | Asset   |   AdaptiveSpreadCumImprove |   UpperSpreadCumImprove |   UpperCaptureRatio |
|:-----------|:---------------------------------------|:--------|---------------------------:|------------------------:|--------------------:|
| Validation | ML1 Ridge NegativeRegret Ranker        | ALL     |                      39.19 |                   48.74 |            0.804062 |
| Validation | ML2 HistGB NegativeRegret Ranker       | ALL     |                      39.1  |                   48.74 |            0.802216 |
| Validation | ML3 RandomForest NegativeRegret Ranker | ALL     |                      36.48 |                   48.74 |            0.748461 |
| Validation | ML4 XGBoost NegativeRegret Ranker      | ALL     |                      30.11 |                   48.74 |            0.617768 |

## Score Diagnostics

| Split      | Method                                 | Asset   | Side   |   ScoreMean |   ScoreStd |   ScoreMin |   ScoreQ25 |   ScoreMedian |   ScoreQ75 |    ScoreMax |   ScoreSpearmanToLabel |   ScoreSpearmanToMinuteProgress |
|:-----------|:---------------------------------------|:--------|:-------|------------:|-----------:|-----------:|-----------:|--------------:|-----------:|------------:|-----------------------:|--------------------------------:|
| Validation | ML1 Ridge NegativeRegret Ranker        | AMZN    | BUY    |   -0.799766 |   0.383827 |   -2.90765 |  -0.986663 |     -0.723518 |  -0.548408 |  0.00995786 |              0.679751  |                     0.0952562   |
| Validation | ML1 Ridge NegativeRegret Ranker        | AMZN    | SELL   |   -0.786142 |   0.419958 |   -2.7634  |  -1.05811  |     -0.724575 |  -0.482295 |  0.469701   |              0.692632  |                     0.126981    |
| Validation | ML1 Ridge NegativeRegret Ranker        | GOOG    | BUY    |   -0.617549 |   0.382565 |   -2.30334 |  -0.818232 |     -0.559496 |  -0.356948 |  0.305098   |              0.715551  |                     0.169961    |
| Validation | ML1 Ridge NegativeRegret Ranker        | GOOG    | SELL   |   -0.49135  |   0.306334 |   -2.04781 |  -0.657461 |     -0.422033 |  -0.2785   |  0.227952   |              0.653938  |                    -0.0329763   |
| Validation | ML1 Ridge NegativeRegret Ranker        | INTC    | BUY    |   -0.792659 |   0.668844 |   -4.22971 |  -1.13988  |     -0.68449  |  -0.299547 |  0.634106   |              0.643112  |                     2.30761e-05 |
| Validation | ML1 Ridge NegativeRegret Ranker        | INTC    | SELL   |   -0.907526 |   0.64277  |   -3.54045 |  -1.25112  |     -0.796367 |  -0.441769 |  0.620635   |              0.721622  |                    -0.025968    |
| Validation | ML1 Ridge NegativeRegret Ranker        | MSFT    | BUY    |   -1.22433  |   0.831213 |   -5.00104 |  -1.68314  |     -1.074    |  -0.600915 |  0.444763   |              0.687961  |                     0.104539    |
| Validation | ML1 Ridge NegativeRegret Ranker        | MSFT    | SELL   |   -1.05824  |   0.699005 |   -3.58378 |  -1.44926  |     -0.937821 |  -0.522268 |  0.609308   |              0.666632  |                     0.0139931   |
| Validation | ML2 HistGB NegativeRegret Ranker       | AMZN    | BUY    |   -0.80565  |   0.461292 |   -3.3794  |  -0.964761 |     -0.711513 |  -0.505315 | -0.04297    |              0.660841  |                     0.13824     |
| Validation | ML2 HistGB NegativeRegret Ranker       | AMZN    | SELL   |   -0.808954 |   0.401889 |   -3.102   |  -1.02673  |     -0.745114 |  -0.523801 |  0.0328991  |              0.628903  |                     0.0865723   |
| Validation | ML2 HistGB NegativeRegret Ranker       | GOOG    | BUY    |   -0.654321 |   0.390308 |   -2.33177 |  -0.85922  |     -0.582637 |  -0.378389 |  0.074565   |              0.712219  |                     0.208692    |
| Validation | ML2 HistGB NegativeRegret Ranker       | GOOG    | SELL   |   -0.503848 |   0.30814  |   -2.13726 |  -0.638304 |     -0.430866 |  -0.29574  |  0.00967433 |              0.641925  |                    -4.22541e-06 |
| Validation | ML2 HistGB NegativeRegret Ranker       | INTC    | BUY    |   -1.57049  |   0.656783 |   -5.27896 |  -1.94122  |     -1.47974  |  -1.08127  | -0.355086   |              0.533339  |                     0.297024    |
| Validation | ML2 HistGB NegativeRegret Ranker       | INTC    | SELL   |   -1.04473  |   0.602177 |   -4.02602 |  -1.161    |     -0.975243 |  -0.586687 | -0.123436   |              0.714162  |                     0.0149716   |
| Validation | ML2 HistGB NegativeRegret Ranker       | MSFT    | BUY    |   -2.16665  |   0.967985 |   -6.4106  |  -2.63446  |     -2.05922  |  -1.4997   | -0.0495667  |              0.27296   |                     0.474102    |
| Validation | ML2 HistGB NegativeRegret Ranker       | MSFT    | SELL   |   -1.045    |   0.686575 |   -3.96634 |  -1.29119  |     -1.01819  |  -0.493576 |  0.094255   |              0.636268  |                     0.00212651  |
| Validation | ML3 RandomForest NegativeRegret Ranker | AMZN    | BUY    |   -0.803659 |   0.472728 |   -3.43306 |  -0.949314 |     -0.683074 |  -0.506469 | -0.130402   |              0.680585  |                     0.150246    |
| Validation | ML3 RandomForest NegativeRegret Ranker | AMZN    | SELL   |   -0.8037   |   0.388277 |   -3.06076 |  -0.981011 |     -0.709218 |  -0.564064 | -0.23186    |              0.666936  |                     0.0595795   |
| Validation | ML3 RandomForest NegativeRegret Ranker | GOOG    | BUY    |   -0.664414 |   0.400073 |   -2.65723 |  -0.876999 |     -0.585648 |  -0.380023 | -0.0163417  |              0.703367  |                     0.175651    |
| Validation | ML3 RandomForest NegativeRegret Ranker | GOOG    | SELL   |   -0.513793 |   0.310954 |   -2.18141 |  -0.66112  |     -0.424464 |  -0.323333 | -0.0347419  |              0.649072  |                    -0.0400502   |
| Validation | ML3 RandomForest NegativeRegret Ranker | INTC    | BUY    |   -1.46688  |   0.553709 |   -5       |  -1.69793  |     -1.38535  |  -1.0766   | -0.276969   |              0.405703  |                     0.376958    |
| Validation | ML3 RandomForest NegativeRegret Ranker | INTC    | SELL   |   -1.22327  |   0.560204 |   -4       |  -1.25124  |     -1.01926  |  -0.905595 | -0.197141   |              0.540788  |                     0.0113593   |
| Validation | ML3 RandomForest NegativeRegret Ranker | MSFT    | BUY    |   -2.35909  |   1.44174  |   -7.53732 |  -3.19184  |     -2.01274  |  -1.15519  | -0.0339324  |              0.0175411 |                     0.414379    |
| Validation | ML3 RandomForest NegativeRegret Ranker | MSFT    | SELL   |   -1.06428  |   0.691893 |   -4.00059 |  -1.38153  |     -1.02794  |  -0.494472 | -0.0853256  |              0.593968  |                    -0.0409034   |
| Validation | ML4 XGBoost NegativeRegret Ranker      | AMZN    | BUY    |   -0.837379 |   0.438797 |   -1.96758 |  -1.08347  |     -0.716386 |  -0.498792 | -0.0669614  |              0.662822  |                     0.167403    |
| Validation | ML4 XGBoost NegativeRegret Ranker      | AMZN    | SELL   |   -0.837869 |   0.460695 |   -2.01105 |  -1.07888  |     -0.68293  |  -0.503122 | -0.109664   |              0.663659  |                     0.0880241   |
| Validation | ML4 XGBoost NegativeRegret Ranker      | GOOG    | BUY    |   -0.670991 |   0.399645 |   -1.84452 |  -1.04045  |     -0.573179 |  -0.36433  |  0.067383   |              0.694412  |                     0.137809    |
| Validation | ML4 XGBoost NegativeRegret Ranker      | GOOG    | SELL   |   -0.537529 |   0.369245 |   -1.71577 |  -0.65822  |     -0.406283 |  -0.271996 | -0.00243743 |              0.645196  |                    -0.000492954 |
| Validation | ML4 XGBoost NegativeRegret Ranker      | INTC    | BUY    |   -1.1357   |   0.583244 |   -2.69779 |  -1.57853  |     -1.07875  |  -0.626126 | -0.0535132  |              0.621701  |                    -0.0121558   |
| Validation | ML4 XGBoost NegativeRegret Ranker      | INTC    | SELL   |   -1.22123  |   0.720474 |   -3.10562 |  -1.87471  |     -0.99945  |  -0.623853 |  0.0265489  |              0.701348  |                    -0.000722052 |
| Validation | ML4 XGBoost NegativeRegret Ranker      | MSFT    | BUY    |   -1.49045  |   0.585688 |   -3.12623 |  -2.01664  |     -1.4704   |  -1.03147  | -0.100205   |              0.623599  |                     0.15354     |
| Validation | ML4 XGBoost NegativeRegret Ranker      | MSFT    | SELL   |   -1.43348  |   0.766828 |   -3.33279 |  -2.08169  |     -1.21978  |  -0.814138 |  0.0806034  |              0.643135  |                    -0.0494437   |

## 当前解读

- 本实验用于检验模型 score 能否在一分钟内部区分好 tick 和差 tick。它允许事后选该分钟最高 score，所以不代表真实可交易回测。
- 这轮结果说明 upper-line supervision 确实有很强的可学习结构。各 ML ranker 都需要和 M10.4 以及 upper-line capture ratio 一起看。
- Ridge coefficients 和 tree feature importance 可一起用于判断模型主要依赖 opportunity、urgency、context 还是 minute progress。
- Score-to-label Spearman 与 score-to-minute-progress 需要同时检查，避免模型只是学到了分钟内时间位置。
- 这不是一个纯 urgency/future-return 模型，而是更直接地学习“当前 tick 是否接近本分钟未来最优执行点”。因此它和 M9/M10.4 的机制不同，提升主要来自对 execution opportunity 的监督学习。

## 主要输出

- `tables/validation_overall_comparison.csv` 和 `tables/full_overall_comparison.csv`：ML 与 B/M9/M10.4 的主对比。
- `tables/ml_label_distribution.csv`：upper-line negative-regret 标签分布。
- `tables/ml_feature_distribution.csv`：原始特征分布检查。
- `tables/ml_feature_transform_stats.csv`：train-only winsorize / scaling 参数。
- `tables/ml_feature_importance.csv`：Ridge coefficient、tree feature importance 和 feature-label IC。
- `tables/ml_score_diagnostics.csv`：score 分布、score-label IC、score-progress IC。
- `figures/`：compact dashboard、cumulative-vs-upper、score distribution、chosen tick progress 等图。
