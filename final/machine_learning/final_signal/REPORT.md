# Final Signal Package

## 最终信号

- Signal: `Execute ML1 Ridge FutureImprove Ranker ProgressQ`
- Folder source: `final/machine_learning/future_improvement_label/`
- Label idea: current-vs-wait value。BUY 学习当前 ask 是否优于本分钟后续 median ask；SELL 学习当前 bid 是否优于本分钟后续 median bid。
- Model: per-asset/per-side Ridge regression ranker。
- Trigger: `ProgressQ`，每个 tick 如果 score 超过该分钟进度分段对应的 train threshold 就立即成交，否则继续等待；本分钟都不触发则 fallback 到最后一个 tick。

## ProgressQ 触发规则

- Early: `MinuteProgress < 0.34`，使用 train score q90。
- Middle: `0.34 <= MinuteProgress < 0.67`，使用 train score q80。
- Late: `MinuteProgress >= 0.67`，使用 train score q65。
- `MinuteProgress` 已修复为真实分钟内时间进度，不再使用本分钟最终 tick 总数。

## 总体表现

| Split | Buy Improve | Sell Improve | Spread Improve | N Trades |
|---|---:|---:|---:|---:|
| Train | 0.042750 | 0.034083 | 0.076833 | 720 |
| Validation | 0.034111 | 0.025944 | 0.060056 | 360 |
| Full | 0.039870 | 0.031370 | 0.071241 | 1080 |

## Validation per-asset 表现

| Asset   |   Buy_ImproveMean |   Sell_ImproveMean |   Spread_ImproveMean |   Buy_TriggerRate |   Sell_TriggerRate |
|:--------|------------------:|-------------------:|---------------------:|------------------:|-------------------:|
| AMZN    |        0.0358889  |         0.028      |           0.0638889  |          0.955556 |           0.955556 |
| GOOG    |        0.0916667  |         0.0683333  |           0.16       |          0.922222 |           0.966667 |
| INTC    |        0.00477778 |         0.004      |           0.00877778 |          0.888889 |           0.833333 |
| MSFT    |        0.00411111 |         0.00344444 |           0.00755556 |          0.933333 |           0.988889 |

## 关键输出

- `tables/final_signal_overall_metrics.csv`: train / validation / full 总体指标。
- `tables/final_signal_per_asset_metrics.csv`: 每只股票的 buy / sell / spread improvement。
- `tables/final_signal_trigger_fallback.csv`: 触发率和 fallback 检查。
- `tables/final_signal_progressq_thresholds.csv`: 最终 ProgressQ 阈值。
- `tables/final_signal_ml1_score_diagnostics.csv`: score-label Spearman 等诊断。
- `tables/final_signal_ml1_feature_importance.csv`: Ridge 系数和重要特征。
- `data/final_signal_*_exec.csv`: 每个资产、方向的实际成交明细。
- `data/final_signal_*_cumulative_vs_upper.csv`: 累积曲线数据。
- `figures/final_signal_validation_cumulative_vs_upper.png`: validation 累积曲线。
- `figures/final_signal_full_cumulative_vs_upper.png`: full sample 累积曲线。
- `figures/final_signal_per_asset_improvement.png`: per-asset improvement。
- `figures/final_signal_trigger_rates.png`: trigger/fallback 检查图。
- `figures/final_signal_score_label_spearman.png`: ML score 与 label 的预测性诊断。
- `figures/final_signal_*_compact_dashboard.png`: exec framework compact dashboard。
- `figures/final_signal_*_framework_cumulative_by_asset.png`: exec framework cumulative-by-asset 图。
- `figures/framework_diagnostics/final_signal_*_*_framework_diagnostics.png`: 每个 split / asset 的执行价格、分布、累计和 spread 诊断图。
- `figures/signal_time_distribution/final_signal_*_*_*_signal_time_distribution.png`: 最终 ML score 的价格+信号时序和分布图。
- `figures/price_trigger_fallback/final_signal_*_*_price_trigger_fallback.png`: 股票价格时间序列，并标明 signal trigger 与 fallback 执行点。

## 可信性说明

- 这里的 execute result 是 causal sequential execution：每个 tick 只看当前 score 和 train/历史阈值。
- `score_test` 中的 argmax 只作为模型打分能力诊断，不作为最终可交易表现。
- 当前 validation 是现有样本后 1/3 分钟切分，不等同于课程最后可能提供的 external out-of-sample。
