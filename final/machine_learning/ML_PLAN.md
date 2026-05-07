# Machine Learning Execution Plan

## 1. 研究目标

用 upper-line 的结果作为监督信号，训练一个 tick-level 的执行打分模型。

这里的目标不是普通的价格预测，而是回答一个更贴近执行任务的问题：

> 在每一分钟内部，哪个 tick 最像一个好的成交点？

对每个 ticker、每个交易方向分别看：

- BUY：希望选择 `AskPrice_1` 相对更低的 tick。
- SELL：希望选择 `BidPrice_1` 相对更高的 tick。

最终评估仍然必须遵守当前项目的 execution framework：

- 每分钟必须做一笔 BUY 和一笔 SELL；
- TWAP baseline = 每分钟第一个 tick 成交；
- adaptive execution = 每分钟内模型分数最高的 tick 成交；
- 结果需要和 TWAP、B、M9、M10.4、upper line 对比。

## 2. 对原始想法的关键修正

这个 ML 任务更适合定义成 grouped ranking / scoring 问题，而不是普通 tick classification。

原因：

- 每一分钟是一个独立决策组。
- 策略每分钟必须且只需要选一个 tick。
- tick-level 分类准确率不是目标，真正目标是选出 top score tick 之后的执行效果。

所以模型应该对每个 tick 学一个 score，然后在验证和回测时按分钟选择：

```text
chosen tick in minute m = argmax(score_t), t in minute m
```

## 3. Train / Validation 切分

沿用之前 final 实验的时序切分方式：

- train：前 2/3 的 minutes；
- validation：后 1/3 的 minutes。

切分必须按 minute 做，不能随机按 tick 做。

原因：

- 随机 tick split 会把相邻 tick 的局部市场状态泄漏到 train 和 validation 两边。
- 这是一个时序 execution 任务，validation 应该模拟未来没见过的 minutes。

四个 ticker 各自独立切分。

## 4. Per-Asset / Per-Side 建模

模型分别训练：

- AMZN BUY
- AMZN SELL
- GOOG BUY
- GOOG SELL
- INTC BUY
- INTC SELL
- MSFT BUY
- MSFT SELL

原因：

- 四只股票的价格水平、spread、流动性、事件活跃度差异很大。
- BUY 和 SELL 的执行目标方向相反。
- 一个共享模型可能掩盖 asset-specific 的规律，也不利于解释。

## 5. 监督标签设计

### 5.1 Upper-Line Best Tick

对每一分钟：

- BUY upper line 使用该分钟内最低的 `AskPrice_1`。
- SELL upper line 使用该分钟内最高的 `BidPrice_1`。

这个 upper-line 信息只能用于训练标签和验证 benchmark，不能作为特征输入模型。

### 5.2 推荐主标签：Negative Regret

第一版建议使用连续标签，而不是只把唯一 best tick 标成正样本。

BUY：

```text
buy_regret_t = AskPrice_1_t - min(AskPrice_1 within the minute)
buy_label_t = - normalized_buy_regret_t
```

SELL：

```text
sell_regret_t = max(BidPrice_1 within the minute) - BidPrice_1_t
sell_label_t = - normalized_sell_regret_t
```

label 越高，表示该 tick 越接近 upper-line 的最优成交点。

推荐归一化方式：

```text
normalized_regret = regret / asset_train_median_spread
```

备选方式：

```text
normalized_regret = regret / max(current_spread, small_eps)
```

第一种方式更稳定，也更容易做跨时间比较。第二种方式更局部，但在 spread 很小的时候可能比较 noisy。

（这两种label设计方式都可以试试，只要注意好label的分布是比较正态或者说钟形的）

<!-- ### 5.3 备选标签：Near-Upper Binary（暂时不尝试）

作为后续实验，可以把问题改成二分类：

```text
positive = regret <= tolerance
negative = otherwise
```

可选 tolerance：

- 只把 exact best tick 作为正样本；
- 离最优点不超过一个最小价格跳动；
- 离最优点不超过 train median spread 的某个小比例。

这个方式更像分类任务，但可能有严重类别不平衡。因此不建议作为第一版，除非 continuous label 效果不好。 -->

## 6. 特征设计

禁止未来函数：所有特征必须在当前 tick 时刻 causal 可得。

允许使用的特征来源：

- 之前已有的六个 idea group；
- final 阶段已有强信号，例如 B、M9、M10.4 的组成部分；
- 预测未来 adverse movement 的 urgency 类特征；
- 描述当前执行成本的 opportunity 类特征；
- 描述市场状态的 context 类特征，例如 activity、trend risk、liquidity thinness、minute progress；
- 从 5-level order book 推导出的基础 microstructure features。

不能使用：

- 该分钟未来的 best ask / best bid；
- 该分钟未来的 last ask / last bid；
- upper-line 选中的 tick；
- 任何用未来 tick 算出来的特征。

## 7. 初始特征组（根据文档第6点的规划，可以尽可能多的去挖掘特征，不局限这里说到的）

### 7.1 Price And Book State

- `Spread`
- relative spread
- `MidPrice` 短期变化
- 每一档 bid / ask depth
- 5 档总 bid / ask depth
- depth imbalance
- weighted depth imbalance
- book slope imbalance
- microprice edge

### 7.2 Order Flow / Event State

- new limit order pressure
- cancel / delete pressure
- visible / hidden execution pressure
- passive flow pressure
- event calm score
- short-window event activity

### 7.3 Opportunity Features

这类特征刻画“当前 tick 的执行成本是否好”。

BUY：

- current ask 相对本分钟 so-far best ask 的位置；
- current ask 相对 rolling ask minimum 的位置；
- spread compression。

SELL：

- current bid 相对本分钟 so-far best bid 的位置；
- current bid 相对 rolling bid maximum 的位置；
- spread compression。

### 7.4 Urgency Features

这类特征刻画“如果现在不交易，未来是否可能变差”。

沿用之前基于 train IC 选出的 predictive factors，例如：

- microprice edge；
- queue pressure；
- book slope imbalance；
- OBI；
- weighted depth imbalance；
- cancel depletion pressure；
- new order replenishment pressure；
- execution pressure；
- passive flow pressure；
- event calm score；
- quote age ticks。

### 7.5 Context Features

这类特征帮助模型判断不同信号在当前市场状态下是否可靠。

- minute progress；
- factor agreement；
- trend risk；
- liquidity thinness；
- activity score。

这些 context 特征需要用 train-only statistics 做归一化。

## 8. 特征工程要求

对每个特征都要做：

- 显式处理 NaN 和 inf；
- 使用 train quantiles 对极端值 winsorize；
- 使用 train-only median / IQR 或 mean / std 做归一化；
- 对 validation 使用同一套在 train 上 fit 出来的变换；
- 保存 feature distribution summary。

推荐变换：

```text
x_clipped = clip(x, train_q01, train_q99)
x_scaled = (x_clipped - train_median) / train_iqr
```

原因：

- 四只股票价格水平差异很大；
- 一些 order-flow 因子是 heavy-tailed 的；
- 做线性模型或多特征融合前，必须保证数值尺度合理。

## 9. Sample Weighting

建议使用 per-minute balanced sample weight。

如果 minute `m` 有 `n_m` 个 ticks：

```text
sample_weight_t = 1 / n_m
```

原因：

- 否则 tick 很多的高活跃分钟会主导训练；
- execution objective 中每分钟只贡献一笔交易，所以每一分钟的重要性应该接近。

## 10. 模型候选

### ML1：Regularized Linear Ranking Score

模型：

- Ridge regression。

训练目标：

- negative normalized regret。

为什么先做这个：

- 可解释性强；
- 小数据下比较稳定；
- 方便检查 coefficient；
- 相对不容易过拟合。

### ML2：Nonlinear Tree Model

模型：

- 使用 Random Forest 和 Xgboost。

训练目标：

- negative normalized regret。

为什么需要这个：

- 可以捕捉非线性交互，例如：
  - 越接近分钟后段，urgency 可能越重要；
  - spread compression 强的时候，opportunity 可能更可靠；
  - liquidity context 会改变信号可信度。

<!-- ### ML3：Near-Upper Classifier（不做）

模型：

- logistic regression 或 tree classifier。

训练目标：

- 该 tick 是否接近 upper-line best tick。

这个放在 ML1 / ML2 之后，因为二分类标签可能会有严重类别不平衡。 -->

## 11. Validation And Backtest

对每个 ticker 和 side：

1. 在 validation 上为每个 tick 计算模型 score。
2. 每一分钟内部选择 score 最高的 tick。
3. 执行价格：
   - BUY 使用所选 tick 的 `AskPrice_1`；
   - SELL 使用所选 tick 的 `BidPrice_1`。
4. 和以下结果对比：
   - TWAP；
   - B；
   - M9；
   - M10.4；
   - upper line。

必须输出的指标：

- BUY improvement；
- SELL improvement；
- BUY-SELL spread improvement；
- per-asset improvement；
- selected tick progress distribution；
- score distribution；
- fallback / degenerate selection checks。

必须输出的图：

- compact dashboard；
- cumulative improvement vs TWAP and upper line；
- per-asset cumulative curves；
- score distribution by ticker / side；
- chosen tick position within minute；
- feature importance 或 coefficient table。

## 12. Sanity Checks

在相信任何结果之前，必须检查：

- 没有任何特征使用未来数据；
- train 和 validation minutes 没有重叠；
- labels 只作为训练目标，不进入 feature matrix；
- 每个 minute 正好选出一个 BUY tick 和一个 SELL tick；
- 模型不是永远选最后一个 tick；
- 模型不是只学到了 minute progress；
- score distribution 没有退化成常数；
- 结果不是只由某一只股票贡献；
- full sample 和 validation plots 都有生成，并且文件名和图标题明确标注 scope。

## 13. 预期实现结构

文件夹：

```text
final/machine_learning/
```

建议文件：

```text
ML_PLAN.md
run_ml_execution.py
REPORT.md
tables/
figures/
data/
```

建议脚本输出：

```text
tables/ml_label_distribution.csv
tables/ml_feature_distribution.csv
tables/ml_validation_overall_comparison.csv
tables/ml_validation_per_asset_comparison.csv
tables/ml_full_overall_comparison.csv
tables/ml_feature_importance.csv
figures/ml_validation_cumulative_vs_upper.png
figures/ml_full_cumulative_vs_upper.png
figures/ml_score_distribution.png
figures/ml_chosen_tick_progress.png
```

## 14. 第一轮研究顺序

### Step 0: 做好数据处理、样本处理、特征计算和检验。（完成这个之后，确认无误了，再开始模型部分）

### Step 1：ML1 Ridge Negative-Regret Ranker

使用 causal features，按 asset 和 side 单独训练，预测 negative regret，然后每分钟选择最高分 tick。

目的：

- 建立一个稳定的 supervised-learning baseline；
- 检查 coefficient；
- 验证 upper-line supervision 是否存在可学习结构。

### Step 2：ML2 Nonlinear Ranker

使用同一套特征和标签，但允许特征之间有非线性交互。

目的：

- 检查 urgency、opportunity、context、time 之间的交互能否提升执行效果。

### Step 3：Diagnostics

如果 ML 没有提升，需要检查：

- label 是否太 noisy；
- 模型是否只学到了 minute progress；
- per-asset feature importance 是否合理；
- 模型所选 tick 的 minute progress 是否接近 upper-line 所选 tick；
- 模型具体在哪些 ticker / side 上输给 M10.4。

<!-- ### Step 4：Refine Label Or Feature Set

可能的改进方向：

- near-upper binary label；
- pairwise ranking within each minute；
- two-stage model：
  - 先识别好的 opportunity window；
  - 再用 urgency 判断是否应该现在成交。 -->

## 15. 核心假设

监督学习模型可能优于手工融合的关键在于，它可以学习不同信号族在不同市场状态下的可信度：

- opportunity features 告诉模型当前执行成本是否便宜；
- urgency features 告诉模型继续等待是否危险；
- context features 告诉模型当前更应该相信哪一类信号。

核心检验标准是：

> 这个 learned score 是否能在 validation 上超过 M10.4，同时 per-asset、per-side 的结果仍然合理。
