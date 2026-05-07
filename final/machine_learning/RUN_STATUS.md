# Machine Learning 当前状态

更新时间：2026-05-07

## 文件结构

- `negative_regret_label/`
  - 保存最早的 upper-line supervised label 思路。
  - `score_test/` 是分钟内 argmax 版本，用来检查模型 score 是否能识别好 tick；这个测试会看完整分钟，不是可交易执行。
  - `execute_test/` 是同一批 score 的 causal sequential execution 版本，每个 tick 只按当前 score 和历史阈值决定是否成交。
- `future_improvement_label/`
  - 保存 Method 2。
  - label 改成 now-vs-wait value：当前成交价相对本分钟后续 median price 的优势。
  - 四个模型都已跑：ML1 Ridge、ML2 HistGB、ML3 RandomForest、ML4 XGBoost。
  - 同时保存 score-test、execute-test、score 分布、label 分布、feature importance、cumulative-vs-upper 图。
- `ml_m104_fusion/`
  - 保存 M10.4 与 Method 2 ML score 的相关性和等权融合实验。
  - M10.4 和 ML score 都用 train-only empirical percentile 归一化到 0-1，再做 0.5/0.5 等权融合。
  - 使用和 Method 2 相同的 causal trigger：FixedQ80、ProgressQ、RollingQ85。

## 已修复的问题

- `final/common/final_utils.py` 里的 `MinuteProgress` 已修复。
- 旧实现用“当前 tick 在本分钟所有 tick 中的位置 / 本分钟总 tick 数”，会提前知道这一分钟最终有多少 tick。
- 新实现改成真实时间进度：`(Time_dt - MinuteStart) / 60`，只依赖当前 tick 时间。
- 没有 `Time_dt` 时才退化成 causal tick count，但不再用未知的分钟总 tick 数归一化。

## 关键结果

### 1. 旧 negative-regret label

- Score-test validation 最好：
  - `ML1 Ridge NegativeRegret Ranker`
  - Spread Improve: `0.108861`
- Execute-test validation 最好：
  - `Execute ML1 Ridge NegativeRegret Ranker RollingQ85`
  - Spread Improve: `0.037194`
- 解读：
  - 这个 label 的 score 在“看完整分钟后选最高分 tick”时很强。
  - 但转成真实 sequential execution 后下降明显，说明 label/score 排序和 stopping trigger 之间并不完全匹配。

### 2. Method 2: future-improvement label

- Score-test validation 最好：
  - `ML1 Ridge FutureImprove Ranker`
  - Spread Improve: `0.049028`
- Execute-test validation 最好：
  - `Execute ML1 Ridge FutureImprove Ranker ProgressQ`
  - Spread Improve: `0.060056`
- Full execute 最好：
  - `Execute ML2 HistGB FutureImprove Ranker ProgressQ`
  - Spread Improve: `0.081778`
- 解读：
  - Method 2 的 score-test 不如旧 negative-regret label 惊艳。
  - 但它和真实执行任务更贴合，所以 execute-test validation 明显更好。
  - 当前 validation 最稳的是 ML1 + ProgressQ；full sample 上 ML2/ML3 tree 模型更强。

### 3. M10.4 + Method 2 ML 等权融合

- M10.4 percentile standalone validation 最好：
  - `M10.4 Percentile ProgressQ`
  - Spread Improve: `0.039528`
- 融合 validation 最好：
  - `Fusion M10.4 + ML1 Ridge FutureImprove Ranker RollingQ85`
  - Spread Improve: `0.052306`
- 融合 full sample 最好：
  - `Fusion M10.4 + ML2 HistGB FutureImprove Ranker ProgressQ`
  - Spread Improve: `0.073574`
- M10.4 与 ML score 的 validation 平均 Spearman：
  - ML4: `0.646949`
  - ML1: `0.635557`
  - ML2: `0.472271`
  - ML3: `0.420195`
- 解读：
  - ML2/ML3 和 M10.4 的相关性更低，信息更互补，但 validation 上不如 ML1 融合稳定。
  - 简单等权融合能超过 standalone M10.4，但没有超过 Method 2 最好的 ML-only execute result。
  - 这说明 M10.4 有补充信息，但简单平均会稀释 ML1 的最强 stopping signal。

## 当前推荐阅读顺序

1. `future_improvement_label/REPORT.md`
2. `future_improvement_label/tables/method2_execute_validation_overall.csv`
3. `future_improvement_label/tables/method2_execute_full_overall.csv`
4. `ml_m104_fusion/REPORT.md`
5. `ml_m104_fusion/tables/m104_ml_score_correlation.csv`
6. `negative_regret_label/score_test/REPORT.md`
7. `negative_regret_label/execute_test/REPORT.md`

## 下一步建议

- 继续沿 Method 2，而不是旧 negative-regret label。
- 优先研究如何把 ML score 转成更好的 stopping rule，而不是继续堆模型复杂度。
- 融合方向不要停在固定 0.5/0.5，可以尝试基于 context、minute progress、score gap、模型置信度动态分配 M10.4 与 ML score 权重。
