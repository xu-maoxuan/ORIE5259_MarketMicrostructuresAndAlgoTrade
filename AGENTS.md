# AGENTS.md

本文档是给参与本项目的 coding/research agent 的工作说明。核心目标是规定：当用户给出一个新的 execution signal / factor idea 时，应如何在当前 repo 中稳定、可复现地完成因子计算、检验和回测。

## 1. 项目定位

本项目的任务和主题：
算法交易研究，每一分钟得必须交易一单（Buy/Sell）；Baseline为TWAP，均匀的每分钟的第一个tick下单；我们希望在找到信号，让每一钟的交易执行，买的更便宜，卖的更贵。

本项目研究 5-level limit order book 数据上的执行信号。标准任务通常是：

1. 从一个因子想法出发，定义一个或多个可计算的 factor columns。
2. 在四个固定 ticker 上计算因子并做可视化。
3. 检验因子值和分钟内 best bid / ask price movement 的关系。
4. 用 `exec_framework` 做 TWAP baseline vs adaptive execution 回测。
5. 给出 overall、per-asset、trigger/fallback 和详细图表结果。

标准 pipeline 以 [`signal_test_frame.md`](signal_test_frame.md) 为准；`exec_framework` 的输入/输出口径以 [`exec_framework/README.md`](exec_framework/README.md) 和 [`exec_framework/FRAMEWORK_DETAIL.md`](exec_framework/FRAMEWORK_DETAIL.md) 为准。

## 2. 固定数据与资产

固定使用 repo 根目录下四个 CSV：

- `AMZN_5levels_train.csv`
- `GOOG_5levels_train.csv`
- `INTC_5levels_train.csv`
- `MSFT_5levels_train.csv`

每个文件包含：

- 时间列：`Time`
- best bid/ask：`BidPrice_1`, `AskPrice_1`
- 5-level bid/ask price：`BidPrice_1` ... `BidPrice_5`, `AskPrice_1` ... `AskPrice_5`
- 5-level bid/ask size：`BidSize_1` ... `BidSize_5`, `AskSize_1` ... `AskSize_5`
- order metadata：`OrderID`, `Size`, `Price`, `Direction_1=Buy_-1=Sell`
- order book event flags：
  - `NewLimitOrder_1=Yes_0=No`
  - `PartialCancel_1=Yes_0=No`
  - `FullDelete_1=Yes_0=No`
  - `VisibleExecution_1=Yes_0=No`
  - `HiddenExecution_1=Yes_0=No`
  - `TradingHalt_1=Yes_0=No`
- derived columns：`Spread`, `MidPrice`

不要修改原始 CSV。所有清洗、排序、因子计算都在 notebook 或 copy 出来的 DataFrame 中完成。

推荐数据加载方式：

```python
from exec_framework import load_lob_data, add_minute_bucket

TICKERS = ["AMZN", "GOOG", "INTC", "MSFT"]

asset_frames = {}
for ticker in TICKERS:
    df = load_lob_data(f"{ticker}_5levels_train.csv")
    df = add_minute_bucket(df, minute_col="Minute")
    asset_frames[ticker] = df
```

如果不用 helper，也必须保证：

- `Time` 被正确解析成时间索引或 `Time_dt`
- tick 按时间稳定排序
- 有 `Minute` 分桶列
- 每个 ticker 的处理逻辑一致

## 3. 新因子 notebook 的交付格式

当用户给出新因子方向时，所有新建或继续维护的因子 notebook 都必须统一放入 `Signals/` 文件夹。若该文件夹不存在，先创建它；不要把新的因子实验 notebook 散放在 repo 根目录。

推荐命名：

- `Signals/obi_execution.ipynb`
- `Signals/spread_execution.ipynb`
- `Signals/nofp_execution.ipynb`
- `Signals/<factor_name>_execution.ipynb`

notebook 开头必须写清楚：

- 本次研究的 factor 名称
- 每个 factor 的数学表达式或计算步骤
- 直觉解释
- BUY/SELL 方向：例如 BUY 触发用 `<=` 还是 `>=`，SELL 触发用 `<=` 还是 `>=`
- 使用的 fixed threshold 和 dynamic threshold 设计
- 是否使用 rolling window；window 是 tick 数还是时间窗口

notebook 应按以下章节组织：

1. Factor idea and definitions
2. Data loading and sanity checks
3. Factor computation
4. Factor time series and distribution plots
5. Quantile validation vs within-minute price move
6. Backtest: fixed threshold
7. Backtest: dynamic threshold
8. Experiment comparison
9. Per-asset detailed plots
10. Short conclusion

图表标题、坐标轴、legend 使用英文；不要在图中使用中文文字。quantile 检验中的柱状图颜色保持浅色、易读。

## 4. 因子计算规则

因子必须严格按定义实现。多个 ticker、多个 factor 时，所有组合都要计算。

注意事项：

- rolling window 要明确是 tick-based 还是 time-based。
- 不要引入未来数据。rolling/expanding 阈值若代表当前 tick 之前已知的信息，应使用历史值，例如 rolling 后再 `shift(1)`，或在 notebook 中明确说明为什么当前值可参与阈值。
- `add_rolling_quantile_threshold` 默认的 `fillna_method="global_quantile"` 会用到全样本分布；如果做严格 causal backtest，应改用 `fillna_method="none"`、past-only warmup，或明确说明该填补只用于研究展示。
- 缺失值处理要可解释：不要无说明地把关键 signal NaN 填成 0。
- 因子列、阈值列和价格列必须在同一行时间语义下对齐。
- 对同一因子在四个 ticker 上使用同一套公式，除非用户明确要求 per-asset special handling。

建议命名：

```text
<FactorName>                         # raw factor
<FactorName>_Smooth_<Window>          # smoothed factor
<FactorName>_BuyFixedThreshold
<FactorName>_SellFixedThreshold
<FactorName>_BuyDynThreshold
<FactorName>_SellDynThreshold
```

## 5. 因子可视化

每个 factor 至少画：

- time series plot：因子随时间变化
- histogram/distribution plot：因子分布

多 ticker 时，优先做并排 subplot，便于比较 AMZN/GOOG/INTC/MSFT。

可以复用：

```python
from exec_framework import plot_factor_price_panel, plot_factor_distribution
```

必要时也可以参考 `obi_execution.ipynb`、`spread_execution.ipynb`、`nofp_execution.ipynb` 中已有画法。

## 6. Quantile validation 标准

该步骤必须对每个 ticker、每个 factor 都做。

目标：检验每个 tick 的 factor value 与该 tick 所在分钟内 best bid / ask 相对该分钟第一笔 best bid / ask 的变化之间的关系。

标准差值：

```python
out = df.copy().sort_values(["Minute", "Time_dt"], kind="stable").reset_index(drop=True)

out["MinuteFirstBidPrice_1"] = out.groupby("Minute")["BidPrice_1"].transform("first")
out["MinuteFirstAskPrice_1"] = out.groupby("Minute")["AskPrice_1"].transform("first")

out["BidPrice_1_DiffFromMinuteFirst"] = out["BidPrice_1"] - out["MinuteFirstBidPrice_1"]
out["AskPrice_1_DiffFromMinuteFirst"] = out["AskPrice_1"] - out["MinuteFirstAskPrice_1"]
```

标准分组：

- 按 factor value 从小到大分成 20 个 quantile groups。
- 每组统计：
  - factor mean
  - diff mean
  - positive ratio
  - negative ratio
  - zero ratio 或 count，如有需要
  - sample count

标准图：

- x-axis：quantile group from low to high factor
- y-axis：对应统计值，例如 mean price move 或 positive/negative ratio
- 每个 ticker 并排画
- 图中文字使用英文

如果某个 factor 的有效唯一值太少，`pd.qcut` 可能失败；应降级为较少分组，并在 notebook 中说明。

## 7. Backtest 标准

优先使用 `exec_framework`，不要在 notebook 中重复手写完整回测框架，除非用户明确要求。

核心入口：

```python
from exec_framework import (
    run_factor_experiment,
    compare_experiments_overall,
    compare_experiments_per_asset,
    trigger_rate_table,
    plot_compact_dashboard,
)

res = run_factor_experiment(
    asset_frames=asset_frames,
    factor_name="MyFactor Dynamic",
    buy_signal_col="MyFactor",
    buy_threshold_col="MyFactor_BuyDynThreshold",
    buy_op="<=",
    sell_signal_col="MyFactor",
    sell_threshold_col="MyFactor_SellDynThreshold",
    sell_op=">=",
    fallback="last",
    minute_col="Minute",
)

display(res.overall_table)
display(res.per_asset_table)
display(res.overall_trigger_table)
plot_compact_dashboard(res)
```

框架假设：

- BUY 执行价使用 `AskPrice_1`
- SELL 执行价使用 `BidPrice_1`
- TWAP baseline 是每分钟第一笔执行
- adaptive strategy 是每分钟第一个满足 `signal op threshold` 的 tick 执行
- 未触发时按 `fallback="last"` 或 `fallback="first"` 回退

必须同时跑：

- fixed threshold experiment
- dynamic threshold experiment

多实验比较：

```python
results = {
    "MyFactor Fixed": fixed_res,
    "MyFactor Dynamic": dynamic_res,
}

overall_cmp = compare_experiments_overall(results)
per_asset_cmp = compare_experiments_per_asset(results)
display(overall_cmp)
display(per_asset_cmp)
```

## 8. Improvement 方向口径

所有 improvement 都已经统一成 higher is better：

- BUY improvement = `TWAP - Adaptive`
- SELL improvement = `Adaptive - TWAP`
- SPREAD improvement = `TWAP_spread - Adaptive_spread`

解释：

- BUY 希望 adaptive 买得更便宜，所以 adaptive 越低越好。
- SELL 希望 adaptive 卖得更贵，所以 adaptive 越高越好。
- SPREAD 希望 adaptive 的 buy-sell spread 更窄。

因此解读结果时：

- 正数：adaptive 优于 TWAP
- 负数：adaptive 差于 TWAP
- 越大越好

不要把 SELL improvement 解读成 `TWAP - Adaptive`。

## 9. 必须检查的风险点

完成任何因子实验前，逐项检查：

- 四个 ticker 都已处理，且没有遗漏。
- `Minute` 分桶正确，minute 内 tick 顺序正确。
- factor/threshold columns 没有严重 NaN 或 inf。
- rolling threshold 没有使用未来信息。
- `buy_op` / `sell_op` 和因子方向一致。买卖和因子的逻辑必须吻合
  - 比如：你认为在这分钟内未来价格会上涨，那么应该在这个tick就买
- fixed threshold 和 dynamic threshold 的来源清楚。
- trigger rate 不应完全接近 0 或 1；如果异常，要解释。
- overall result 和 per-asset result 都要看；不要只看 overall。
- BUY、SELL、SPREAD 的 improvement 方向按 higher is better 解读。
- notebook 从头到尾可重跑，不依赖隐藏状态。

## 10. 何时修改 `exec_framework`

默认不要修改 `exec_framework`。只有当逻辑明显可复用、多个 notebook 会共享、或现有框架无法表达需求时，才考虑改框架。

如果修改 `exec_framework`：

- 保持现有 API 风格和 dataclass/result table 结构。
- 不破坏 `run_factor_experiment`、`plot_compact_dashboard` 等已有入口。
- 更新 `exec_framework/README.md` 或 `exec_framework/FRAMEWORK_DETAIL.md` 中相关说明。
- 用一个小规模 smoke run 检查四个 ticker 至少能完成 backtest。
- 保持 improvement 方向为 higher is better。

## 11. 与用户沟通时的输出

完成一次因子实验后，回复用户时应简洁说明：

- 新增或修改了哪个 notebook / 文件
- 实现了哪些 factor
- 跑了哪些 validation/backtest
- fixed vs dynamic 哪个更好
- 哪些 ticker 表现不一致
- trigger/fallback 是否有异常
- 是否有未完成事项或需要用户判断的方向问题

不要只给代码；要给能支持研究判断的结果解释。

## 12. 参考文件

优先参考：

- `signal_test_frame.md`：项目标准因子研究 pipeline
- `obi_execution.ipynb`：OBI 因子、quantile validation、回测和详细图参考
- `spread_execution.ipynb`：spread signal 参考
- `nofp_execution.ipynb`：order-flow 类 signal 参考
- `exec_framework/README.md`：框架快速使用
- `exec_framework/FRAMEWORK_DETAIL.md`：框架口径和指标定义

辅助参考：

- `baseline.ipynb`：TWAP baseline 早期实现
- `amzn_validation.ipynb`、`amzn_validation_check.py`：数据 sanity check 参考
