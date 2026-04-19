# exec_framework 详细说明（统一方向版）

## 1. 框架目标

`exec_framework` 用于做执行策略回测，对比：

- 基准策略：每分钟第一笔执行（TWAP baseline）
- 信号策略：分钟内按信号触发执行（adaptive）

框架本身不负责“发明因子”，只负责在你已算好的信号/阈值列上做统一回测、汇总和可视化。

## 2. 信号输入规范

核心入口是 `run_factor_experiment(...)` 或 `run_multi_asset_backtest(...)`。

输入为 `asset_frames: Mapping[str, pd.DataFrame]`，即 `ticker -> DataFrame`。  
每个 `DataFrame` 需要满足：

- 包含价格列：`AskPrice_1`（BUY 执行价）、`BidPrice_1`（SELL 执行价）
- 包含分钟列 `Minute`，或 index 是 `DatetimeIndex`（框架会自动补 `Minute`）
- 包含策略需要的信号列/阈值列

信号配置由 `FactorSpec` 定义：

- `buy_signal_col`, `buy_threshold_col`, `buy_op`
- `sell_signal_col`, `sell_threshold_col`, `sell_op`
- `fallback`（分钟内未触发时用 `last` 或 `first`）

其中 `op` 支持：`<=`, `<`, `>=`, `>`。

## 3. 执行逻辑

### 3.1 TWAP 基准执行

`execute_twap(df, side)` 对每分钟分组后取该分钟第一行：

- BUY 使用 `AskPrice_1`
- SELL 使用 `BidPrice_1`

得到基准执行序列 `twap_exec`。

### 3.2 信号执行

`execute_threshold_strategy(df, side, signal_col, threshold_col, op, fallback)`：

- 在每分钟内计算 `signal op threshold`
- 若有触发，取该分钟第一个满足条件的 tick 执行
- 若无触发，按 `fallback` 回退到该分钟最后一个或第一个 tick

输出 `adaptive_exec`，并记录：

- `trigger_hit`：是否真实信号触发
- `trigger_type`：`signal` 或 `fallback_last/fallback_first`
- `signal_value` / `threshold_value`

## 4. 指标定义与方向统一（本次修改重点）

### 4.1 单边改进值 `improvement`

在 `compute_improvement(...)` 中定义为：

- BUY：`TWAP - Adaptive`
- SELL：`Adaptive - TWAP`

解释：

- BUY 希望买得更便宜，所以 adaptive 价格越低越好
- SELL 希望卖得更贵，所以 adaptive 价格越高越好

因此 BUY 和 SELL 的 `improvement` 都满足：  
**正数 = 好，数值越大 = 越好。**

### 4.2 跨边 spread 改进

定义：

- `TWAP_spread = TWAP_buy - TWAP_sell`
- `Adaptive_spread = Adaptive_buy - Adaptive_sell`
- `Spread_improvement = TWAP_spread - Adaptive_spread`

若 adaptive 同时让 BUY 更低、SELL 更高，spread 会变窄，`Spread_improvement` 为正。

### 4.3 汇总表 Improvement 口径

本次已统一 `summary_table` / `overall_table` 的 `Improvement` 列方向：

- `Average Buy Price`: `TWAP - Adaptive`
- `Average Sell Price`: `Adaptive - TWAP`
- `Average BUY-SELL Spread`: `TWAP_spread - Adaptive_spread`

所以整张表都满足“正数更好”。

## 5. 回测/测试逻辑

### 5.1 单资产单因子

`run_side_backtest_threshold(...)`：

- 生成 TWAP 执行序列
- 生成信号执行序列
- 计算对应 side 的 `improvement`

### 5.2 单资产双边整合

`build_full_backtest_result(buy_result, sell_result)`：

- 对齐 BUY/SELL 序列长度
- 生成 buy/sell/spread 三类改进值
- 生成 `summary_table`

### 5.3 多资产回测

`run_multi_asset_backtest(asset_frames, spec)`：

- 遍历每个资产独立跑 BUY+SELL
- 汇总 `per_asset_table`
- 汇总 `overall_table`
- 统计触发/回退比率 `overall_trigger_table`
- 返回描述统计 `overall_describe`

### 5.4 多实验比较

- `compare_experiments_overall(results)`：比较各实验整体 Buy/Sell/Spread 改进
- `compare_experiments_per_asset(results)`：比较各实验在每个资产上的改进均值

当前输出已保证 `Buy_Improve` / `Sell_Improve` / `Spread_Improve` 都是正数更好。

## 6. 常用输出对象

- `SideBacktestResult`
- `FullBacktestResult`
- `AssetBacktestResult`
- `MultiAssetBacktestResult`

常看表格：

- `per_asset_table`
- `overall_table`
- `overall_trigger_table`
- `overall_describe`

## 7. 最小使用示例

```python
from exec_framework import run_factor_experiment

res = run_factor_experiment(
    asset_frames=asset_frames,
    factor_name="OBI Dynamic",
    buy_signal_col="OBI_5",
    buy_threshold_col="OBI_BuyDynThreshold",
    buy_op="<=",
    sell_signal_col="OBI_5",
    sell_threshold_col="OBI_SellDynThreshold",
    sell_op=">=",
    fallback="last",
    minute_col="Minute",
)

print(res.overall_table)  # Improvement 列：正数表示好
print(res.per_asset_table[["Asset", "Buy_ImproveMean", "Sell_ImproveMean", "Spread_ImproveMean"]])
```

## 8. 实务检查建议

- 检查信号列与阈值列是否按同一时间索引对齐
- 检查 rolling/quantile 阈值是否存在未来信息泄漏
- 检查 `Minute` 分桶前是否已按时间稳定排序
- 检查 `fallback` 比例是否过高（过高通常说明触发条件太苛刻）
