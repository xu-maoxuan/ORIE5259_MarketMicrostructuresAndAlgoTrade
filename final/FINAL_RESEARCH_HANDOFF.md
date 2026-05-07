# Final Milestone 研究历程与交接文档

本文档给后续负责 presentation / report 的组员或 agent 使用。目标是把 Milestone 1 之后到 Final Milestone 之间做过的研究、文件结构、结果文件、最终策略逻辑和可汇报结论说清楚。

## 1. 项目任务回顾

项目目标是做 5-level limit order book 上的 smart execution。

固定任务：

- 资产：`AMZN`, `GOOG`, `INTC`, `MSFT`
- 每只股票每分钟必须执行一笔 BUY 和一笔 SELL
- TWAP baseline：每分钟第一个 tick 执行
- Adaptive strategy：可以在这一分钟内根据当前及历史可见信息选择更好的 tick
- BUY 目标：买得更便宜
- SELL 目标：卖得更贵
- Spread 目标：BUY-SELL 执行价差更小

指标方向：

- `Buy_Improve = TWAP buy price - Adaptive buy price`
- `Sell_Improve = Adaptive sell price - TWAP sell price`
- `Spread_Improve = TWAP spread - Adaptive spread`
- 三个 improvement 都是越大越好

注意：Final 里所有真正可执行结果都应该看 `execute` / `causal sequential` 版本，不要把 `score_test argmax` 当成真实执行结果。

## 2. 从 Milestone 1 到 Final 的研究主线

### 2.1 Milestone 1 基础成果

Milestone 1 主要做了多个单因子的快速探索，重点是验证哪些 order book / microstructure 信号能改善每分钟执行时点。

早期重点信号包括：

- Spread / spread compression
- MPQ / microprice queue
- queue pressure
- book slope
- cancel depletion
- event calm
- best-so-far style timing signal

这些信号后来被系统整理到：

- `final/single_factor/`

其中表现相对好的单信号包括：

- `SpreadCompression Dynamic`
- `BookSlope Dynamic`
- `MPQ Fixed / Dynamic`
- `QueuePressure Fixed`

这些信号本身有一定提升，但单独看不够强，特别是不同股票之间表现不均衡。

### 2.2 统一 final 文件结构与上限检验

进入 Final 后，首先做了文件结构整理和统一回测口径：

- `final/single_factor/`：把 Milestone 1 的单信号成果按 idea 分文件夹整理
- `final/upper_line/`：构建 upper line 上限实验
- `final/combined_strategy/`：尝试简单组合方法 A-E

Upper line 的目的：

- 假设我们能预知本分钟未来所有 tick
- BUY 选择本分钟最低 ask
- SELL 选择本分钟最高 bid
- 它不是可交易策略，而是当前数据里的理论天花板
- 后续所有 cumulative 图中都加入 TWAP 和 upper line，方便看策略距离上限还有多远

当时也修过一个可视化问题：INTC / MSFT 的价格量级和 AMZN / GOOG 差很多，所以 cumulative comparison 图不能强行共享 y-axis，否则小价格股票会看不清。

### 2.3 简单组合 A-E 与 B baseline

在 `final/combined_strategy/` 中测试了几类简单组合：

- A：全局 MPQ fixed
- B：asset-aware Spread/MPQ 组合
- C：layered rescue
- D：vote-based fusion
- E：equal-weight z-score fusion

观察结果：

- B 是当时最稳定、最容易解释的组合
- 大致逻辑是 AMZN / GOOG 用 spread 类信号更好，INTC / MSFT 用 MPQ 类信号更好
- 这个阶段说明：股票之间 microstructure 差异很大，asset-aware selection 很重要

相关文件：

- `final/combined_strategy/tables/validation_overall_comparison.csv`
- `final/combined_strategy/data/b_assetaware_spreadmpq_cumulative_vs_upper.csv`

### 2.4 B deeper optimization

之后尝试直接在 B 上优化，包括：

- spread idea 下不同 spread-related 因子的选择
- MPQ idea 下不同 queue / microprice 因子的选择
- ensemble 因子
- 不同阈值和触发方式

相关文件：

- `final/b_deeper_optimization/`

这个阶段有一定提升，但提升有限。主要收获是：

- 只围绕单个 idea 调参容易过拟合
- 更需要从“交易时点决策”本身出发做信号融合

### 2.5 Deep fusion research: M1-M9

随后进入 `final/deep_fusion_research/`，尝试更系统的融合方法。

代表方法：

- `M1 Broad Rank Fusion Q75`
- `M2 TrainSelected PerSide`
- `M3 Primary + Late Secondary`
- `M4 BAnchor Small MPQSoftQ90`
- `M5 BAnchor Small MPQSoft + WDI Rescue`
- `M6 RobustLarge Spread + Small MPQWDI`
- `M7 ConfirmedSpread Deadline + Small MPQWDI`
- `M8 LargeAnchor Small WeightedVote`
- `M9 TrainIC PredictiveUrgency Rescue`

重要结论：

- 简单把多个信号平均，不一定有效
- 不同信号需要先去量纲
- 不同资产、BUY/SELL 方向上的有效信号不同
- M9 开始尝试用 train-only IC 选择对未来 adverse move 更有预测力的因子，逻辑更接近“urgency”

相关文件：

- `final/deep_fusion_research/REPORT.md`
- `final/deep_fusion_research/tables/validation_overall_comparison.csv`
- `final/deep_fusion_research/data/validation_m9_trainic_predictiveurgency_rescue_cumulative_vs_upper.csv`

### 2.6 M9 improvement: M10 系列

在 `final/m9_improvement/` 中，围绕 M9 继续做更深的特征融合。

核心思想是把手工因子分成两大类：

1. Urgency：预测未来价格变化 / adverse movement 的信号
2. Opportunity：刻画当前交易成本或当前执行机会的信号

后来进一步加入 context 特征：

- minute progress / time pressure
- urgency factor agreement
- within-minute adverse trend
- liquidity thinness
- event activity

代表方法：

- `M10 Opportunity + Urgency Rescue`
- `M10.1 Urgency + Opportunity Boost`
- `M10.2 ConflictAware OpportunityUrgency`
- `M10.3 Opportunity-Assisted Urgency Threshold`
- `M10.4 Context-Aware Conflict Fusion`
- `M10.5 Context-Assisted Urgency Threshold`
- `M11 Regime Opportunity + Urgency Rescue`

这个分支最重要的结果：

- `M10.4 Context-Aware Conflict Fusion` 是手工因子路线里最好的信号之一
- Validation Spread Improve 大约 `0.043694`
- Full Spread Improve 大约 `0.056917`

相关文件：

- `final/m9_improvement/REPORT.md`
- `final/m9_improvement/tables/validation_overall_comparison.csv`
- `final/m9_improvement/data/validation_m10.4_context_aware_conflict_fusion_cumulative_vs_upper.csv`
- `final/m9_improvement/data/full_m10.4_context_aware_conflict_fusion_cumulative_vs_upper.csv`

## 3. Machine Learning 分支

ML 分支是 Final 后半段最重要的突破。

相关总目录：

- `final/machine_learning/`

### 3.1 第一版：negative-regret label

第一版 ML 直接用 upper line 监督。

思想：

- 对每个 tick，看它是否接近本分钟未来最优执行点
- BUY 的 upper-line 点接近本分钟最低 ask
- SELL 的 upper-line 点接近本分钟最高 bid
- 训练模型给 tick 打分

问题：

- score-test 中每分钟会看完整分钟所有 tick，然后选最高 score tick，这本身是 oracle-style 诊断，不是可交易策略
- 这个 score-test 表现极强，但转成 sequential execution 后下降很多

结果：

- Score-test validation Spread Improve 最高约 `0.108861`
- Execute-test validation Spread Improve 最高约 `0.037194`

解释：

- negative-regret label 学到的 score 很会在“事后排序”里挑好 tick
- 但它和真实 stopping problem 不完全匹配
- 因此这个分支保留为诊断，而不是最终策略

相关文件：

- `final/machine_learning/negative_regret_label/score_test/`
- `final/machine_learning/negative_regret_label/execute_test/`

### 3.2 修复未来函数：MinuteProgress

研究中发现 `MinuteProgress` 曾有未来信息泄漏。

旧问题：

- 用当前 tick 在本分钟所有 tick 中的位置 / 本分钟总 tick 数
- 但实际交易时不知道这一分钟最终会有多少 tick

修复后：

- 改为真实时间进度
- `MinuteProgress = (Time_dt - MinuteStart) / 60`
- 每个 tick 只需要当前时间即可知道

修复位置：

- `final/common/final_utils.py`

### 3.3 Method 2：FutureImprove label

这是最终最重要的改进。

文件夹：

- `final/machine_learning/future_improvement_label/`

核心变化是 label 设计。

BUY label：

```text
(remaining median ask from current tick - current AskPrice_1) / train median spread
```

SELL label：

```text
(current BidPrice_1 - remaining median bid from current tick) / train median spread
```

直觉：

- BUY：如果当前 ask 比本分钟后面典型 ask 更低，就应该现在买
- SELL：如果当前 bid 比本分钟后面典型 bid 更高，就应该现在卖
- 这个 label 不再直接追逐 upper-line 极值，而是学习“现在成交是否比继续等待更好”
- 因此它更贴近真实 sequential execution 的 stopping problem

模型：

- 四只股票分别训练
- BUY / SELL 分开训练
- 共测试四个模型：
  - `ML1 Ridge FutureImprove Ranker`
  - `ML2 HistGB FutureImprove Ranker`
  - `ML3 RandomForest FutureImprove Ranker`
  - `ML4 XGBoost FutureImprove Ranker`

触发方法测试了三种：

- `FixedQ80`
- `ProgressQ`
- `RollingQ85`

最终最佳 validation 策略：

- `Execute ML1 Ridge FutureImprove Ranker ProgressQ`

ProgressQ 触发规则：

- Early: `MinuteProgress < 0.34`，使用 train score q90
- Middle: `0.34 <= MinuteProgress < 0.67`，使用 train score q80
- Late: `MinuteProgress >= 0.67`，使用 train score q65
- 如果本分钟都没有触发，就 fallback 到最后一个 tick

### 3.4 最终 ML 信号表现

最终推荐策略：

- `Execute ML1 Ridge FutureImprove Ranker ProgressQ`

整理后的最终信号包：

- `final/machine_learning/final_signal/`

总体表现：

| Split | Buy Improve | Sell Improve | Spread Improve |
|---|---:|---:|---:|
| Train | 0.042750 | 0.034083 | 0.076833 |
| Validation | 0.034111 | 0.025944 | 0.060056 |
| Full | 0.039870 | 0.031370 | 0.071241 |

Validation per-asset:

| Asset | Buy Improve | Sell Improve | Spread Improve |
|---|---:|---:|---:|
| AMZN | 0.035889 | 0.028000 | 0.063889 |
| GOOG | 0.091667 | 0.068333 | 0.160000 |
| INTC | 0.004778 | 0.004000 | 0.008778 |
| MSFT | 0.004111 | 0.003444 | 0.007556 |

解释：

- AMZN / GOOG 的绝对价格和波动更大，因此 improvement 数值也更大
- INTC / MSFT 数值小是合理的，不代表策略无效
- 四只股票 validation spread improvement 都是正的
- Validation 相比 train 有下降，但没有崩掉，说明不是纯粹 train overfit

### 3.5 ML 与 M10.4 融合

之后测试了 ML score 和手工 M10.4 score 的相关性与融合。

文件夹：

- `final/machine_learning/ml_m104_fusion/`

做法：

- M10.4 score 和 ML score 都用 train-only empirical percentile 映射到 0-1
- 然后做简单等权融合：

```text
Fusion score = 0.5 * M10.4 percentile + 0.5 * ML percentile
```

结果：

- 最好融合 validation：
  - `Fusion M10.4 + ML1 Ridge FutureImprove Ranker RollingQ85`
  - Spread Improve: `0.052306`
- 它超过了 standalone M10.4
- 但没有超过最好的 ML-only Method 2 final signal

结论：

- M10.4 对 ML 有补充信息
- 但简单 0.5/0.5 平均会稀释 ML1 ProgressQ 最强 stopping signal
- 最终汇报中可以把融合当作 robustness / complementary signal analysis，而不是主策略

## 4. Final 文件结构说明

### 4.1 `final/single_factor/`

保存 Milestone 1 单信号整理结果。

子文件夹：

- `spread_compression/`
- `mpq/`
- `queue_pressure/`
- `book_slope/`
- `cancel_depletion/`
- `event_calm/`
- `best_so_far/`

每个子文件夹一般包含：

- `REPORT.md`
- `tables/`
- `figures/`
- `data/`

用途：

- 作为早期信号 baseline
- slides 里可以用来展示从单因子到最终 ML 的研究演化

### 4.2 `final/upper_line/`

保存理论上限实验。

用途：

- 图中作为 green upper line
- 说明当前数据里如果能预知未来，本分钟最优执行能达到什么水平
- 不是可交易策略

### 4.3 `final/combined_strategy/`

保存简单组合 A-E。

用途：

- 说明早期尝试了 equal weight / voting / layered rescue / asset-aware 等组合
- B baseline 是这个阶段比较有代表性的结果

### 4.4 `final/deep_fusion_research/`

保存 M1-M9 深度融合研究。

用途：

- 说明我们从简单组合转向更系统的信号融合
- M9 是进入 train-IC / urgency 逻辑的重要节点

### 4.5 `final/m9_improvement/`

保存 M10 系列和 context-aware 手工因子路线。

最重要文件：

- `REPORT.md`
- `tables/validation_overall_comparison.csv`
- `tables/full_overall_comparison.csv`
- `data/validation_m10.4_context_aware_conflict_fusion_cumulative_vs_upper.csv`
- `figures/validation_method_comparison.png`

用途：

- M10.4 是最终 ML 前最好的手工路线
- report/slides 可以把它作为 strong handcrafted benchmark

### 4.6 `final/machine_learning/negative_regret_label/`

保存第一版 ML upper-line label。

用途：

- 展示研究中发现的问题：score-test 很强，但 execute-test 不强
- 说明为什么需要重新设计 label
- 不建议作为最终主结果

### 4.7 `final/machine_learning/future_improvement_label/`

保存 Method 2 完整实验。

用途：

- 最终 ML 主线的完整研究目录
- 包含 4 个模型、3 个触发方式、score-test、execute-test、feature diagnostics、label diagnostics

关键文件：

- `REPORT.md`
- `tables/method2_execute_validation_overall.csv`
- `tables/method2_execute_full_overall.csv`
- `tables/method2_best_execute_trigger_by_model.csv`
- `tables/method2_label_distribution.csv`
- `tables/method2_score_diagnostics.csv`
- `figures/execute_validation_execute_ml1_ridge_futureimprove_ranker_progressq_cumulative_vs_upper.png`
- `figures/execute_full_execute_ml1_ridge_futureimprove_ranker_progressq_cumulative_vs_upper.png`

### 4.8 `final/machine_learning/final_signal/`

这是最终展示最应该优先使用的目录。

它已经把最终策略单独整理出来。

关键文件：

- `REPORT.md`
- `tables/final_signal_overall_metrics.csv`
- `tables/final_signal_per_asset_metrics.csv`
- `tables/final_signal_trigger_fallback.csv`
- `tables/final_signal_progressq_thresholds.csv`
- `tables/final_signal_ml1_score_diagnostics.csv`
- `tables/final_signal_ml1_feature_importance.csv`
- `figures/final_signal_validation_cumulative_vs_upper.png`
- `figures/final_signal_full_cumulative_vs_upper.png`
- `figures/final_signal_per_asset_improvement.png`
- `figures/final_signal_trigger_rates.png`
- `figures/final_signal_score_label_spearman.png`
- `figures/comparison_selected_signals_validation.png`
- `figures/comparison_selected_signals_full.png`

建议后续 report / slides 主要围绕这个文件夹展开。

### 4.9 `final/machine_learning/ml_m104_fusion/`

保存 M10.4 与 ML 相关性、融合实验。

关键文件：

- `REPORT.md`
- `tables/m104_ml_score_correlation.csv`
- `figures/m104_ml_correlation_matrix_pct_spearman.png`
- `figures/validation_fusion_method_comparison.png`
- `figures/validation_fusion_m10.4_plus_ml1_ridge_futureimprove_ranker_rollingq85_cumulative_vs_upper.png`

用途：

- 作为“尝试结合手工因子与 ML”的分析
- 可用于 robustness / future work

### 4.10 `final/machine_learning/summary_plots/`

保存多个代表信号的叠加对比图。

关键文件：

- `selected_signals_validation_cumulative_comparison.png`
- `selected_signals_full_cumulative_comparison.png`

用途：

- slides 里展示“最终 ML 信号相比 M10.4、M9、单信号更强”

## 5. 表现文件怎么读

### 5.1 最推荐看的结果文件

第一优先：

- `final/machine_learning/final_signal/REPORT.md`
- `final/machine_learning/final_signal/tables/final_signal_overall_metrics.csv`
- `final/machine_learning/final_signal/tables/final_signal_per_asset_metrics.csv`
- `final/machine_learning/final_signal/figures/final_signal_validation_cumulative_vs_upper.png`
- `final/machine_learning/final_signal/figures/final_signal_full_cumulative_vs_upper.png`

第二优先：

- `final/machine_learning/future_improvement_label/REPORT.md`
- `final/machine_learning/future_improvement_label/tables/method2_execute_validation_overall.csv`
- `final/machine_learning/future_improvement_label/tables/method2_execute_full_overall.csv`

第三优先：

- `final/m9_improvement/REPORT.md`
- `final/machine_learning/ml_m104_fusion/REPORT.md`
- `final/machine_learning/summary_plots/selected_signals_validation_cumulative_comparison.png`

### 5.2 图表说明

`*_cumulative_vs_upper.png`：

- 3 行：BUY / SELL / SPREAD cumulative improvement
- 4 列：AMZN / GOOG / INTC / MSFT
- 黑线：TWAP baseline，通常是 0
- 蓝线：adaptive strategy
- 绿线：upper line

`final_signal_per_asset_improvement.png`：

- 展示 train / validation / full 下四只股票的平均 improvement
- 适合 report 里的 performance table companion chart

`final_signal_trigger_rates.png`：

- 检查每只股票 BUY / SELL 触发率
- 说明策略不是完全 fallback，也不是每个 tick 都过早触发

`final_signal_score_label_spearman.png`：

- 检查 ML1 score 对 FutureImprove label 的相关性
- 用于说明模型确实学到了 label 中的结构

`comparison_selected_signals_validation.png`：

- 把最终 ML、M10.4、M9、单信号等叠加在一起
- 适合 slides 中展示最终策略相对前面尝试的提升

### 5.3 表格说明

`final_signal_overall_metrics.csv`：

- train / validation / full 的总体 Buy/Sell/Spread improvement
- 最适合写进 final report 的主表

`final_signal_per_asset_metrics.csv`：

- 每只股票单独表现
- 可用于说明 GOOG / AMZN 贡献较大，INTC / MSFT 数值较小但仍为正

`final_signal_trigger_fallback.csv`：

- 每只股票、每个方向的触发率和 fallback 率
- 可用于证明 execution logic 是稳定运行的

`final_signal_progressq_thresholds.csv`：

- 最终策略用到的 q90 / q80 / q65 阈值
- 如果 presentation 需要解释“模型 score 如何变成交易动作”，这个表很有用

`final_signal_ml1_feature_importance.csv`：

- Ridge 模型系数
- 可用于解释模型主要依赖哪些特征

## 6. Final report / slides 建议叙事

推荐叙事结构：

1. Problem setup
   - 每分钟必须交易
   - TWAP baseline
   - 目标是用 LOB 信号改善执行时点

2. Milestone 1 recap
   - 做了 spread, MPQ, queue pressure, book slope 等单信号
   - 单信号有效但不够稳定

3. Strong handcrafted development
   - B asset-aware combination
   - M9 train-IC urgency
   - M10.4 context-aware conflict fusion
   - 说明手工特征工程逐渐从简单因子走向 urgency / opportunity / context

4. Why ML
   - upper-line label 让我们看到“好 tick”可被学习
   - 但 negative-regret score-test 强、execute-test 弱
   - 说明 label 与真实 stopping problem 不匹配

5. Final ML label
   - FutureImprove label: current-vs-wait value
   - 更贴近真实执行：现在成交是否比继续等更好

6. Final strategy
   - ML1 Ridge per asset / side
   - ProgressQ trigger
   - fallback to last tick
   - no future leakage

7. Performance
   - 主表：train / validation / full
   - per-stock table
   - cumulative plots vs TWAP and upper line
   - comparison plot vs M10.4 / single factors

8. Reflection
   - ML label design 比单纯复杂模型更关键
   - stopping rule 很重要
   - 未来可继续做 dynamic fusion / calibration / external out-of-sample test

## 7. 推荐放入 slides 的图

建议挑 4-6 张图，不要放太多。

最核心：

1. `final/machine_learning/final_signal/figures/final_signal_validation_cumulative_vs_upper.png`
2. `final/machine_learning/final_signal/figures/final_signal_per_asset_improvement.png`
3. `final/machine_learning/final_signal/figures/comparison_selected_signals_validation.png`
4. `final/machine_learning/final_signal/figures/final_signal_trigger_rates.png`

可选：

5. `final/machine_learning/final_signal/figures/final_signal_score_label_spearman.png`
6. `final/machine_learning/ml_m104_fusion/figures/m104_ml_correlation_matrix_pct_spearman.png`

## 8. 推荐放入 report 的表

最核心：

1. `final/machine_learning/final_signal/tables/final_signal_overall_metrics.csv`
2. `final/machine_learning/final_signal/tables/final_signal_per_asset_metrics.csv`

可选：

3. `final/machine_learning/future_improvement_label/tables/method2_best_execute_trigger_by_model.csv`
4. `final/machine_learning/final_signal/tables/final_signal_trigger_fallback.csv`
5. `final/machine_learning/final_signal/tables/final_signal_progressq_thresholds.csv`

## 9. 需要避免的误解

不要把 score-test 当最终可交易结果。

- score-test 是每分钟事后选最高 score tick
- 它能说明模型 score 有排序能力
- 但真实交易不能这样做
- 最终结果必须看 execute-test

不要说 validation 是真正 external out-of-sample。

- 当前 validation 是现有数据后 1/3 分钟
- 如果课程最后给新数据，还需要在新数据上复跑最终策略

不要把 INTC / MSFT 的小 improvement 解释成策略失败。

- 它们价格水平和 tick movement 本来就小
- 应该结合 upper line 和 per-asset scale 看

不要说融合 M10.4 + ML 是最终最优。

- 它超过 standalone M10.4
- 但没有超过 ML1 FutureImprove ProgressQ
- 因此最终主策略还是 ML-only Method 2

## 10. 最终结论一句话

从 Milestone 1 的 spread / MPQ / queue pressure 单信号出发，我们逐步尝试了 asset-aware selection、手工 urgency/opportunity/context 融合、upper-line supervised learning，最终发现最关键的提升来自重新设计更贴近真实执行任务的 FutureImprove label；最终策略 `Execute ML1 Ridge FutureImprove Ranker ProgressQ` 在 validation 上实现了稳定正 improvement，并明显超过前期手工信号和简单融合方法。
