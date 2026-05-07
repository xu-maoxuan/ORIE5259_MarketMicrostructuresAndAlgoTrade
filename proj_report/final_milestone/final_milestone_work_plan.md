# Final Milestone 工作计划

本计划基于以下材料整理：

- `proj_report/milestone1/upload/milestone1_report_v4_standalone.html`
- `proj_report/milestone1/upload/milestone1_slides.html`
- `proj_report/project_plan.md` 中 `# Project Plan` 及其后续内容
- `Signals/` 下已有 signal notebooks
- `exec_framework/` 下已有回测框架

Final milestone 的目标不是继续堆很多“看起来新”的信号，而是把 Milestone 1 的探索结果收敛成一个清晰、稳健、point-in-time、可复跑的最终执行算法。这个算法需要能在当前训练数据上完整跑通，也要能在后续 out-of-sample 数据到来后不改逻辑、不重新调参地直接复用。

## 1. Milestone 1 已经建立的结论

### 强信号家族

| Signal family | 当前最佳结果 | 核心发现 | Final milestone 中的定位 |
|---|---:|---|---|
| Spread cost-state | `SpreadCompression_60s` dynamic q90，spread improve 约 `0.0502` | 在 AMZN/GOOG 这种 spread 有真实变化的资产上很强；在 INTC/MSFT 上因为 tick-constrained，结构性接近 0 | 只作为 AMZN/GOOG 的主要 cost signal，除非 validation 明确否定 |
| Fair-price pressure | MPQ fixed，spread improve 约 `0.0256` | 4 个资产都为正；`MicropriceEdge` 加 `QueuePressure` confirmation 后，base microprice improvement 约翻倍 | 作为主要跨资产 directional backbone |
| Imbalance | BookSlope dynamic 约 `0.0275`；QueuePressure fixed 约 `0.0192` | order book state 有多个独立信息维度；fixed/dynamic threshold 不能一刀切，必须匹配 signal property | 作为候选 secondary layer 或 confirmation layer |

### 探索型信号家族

| Signal family | Milestone 1 结果 | Final milestone 中的处理方式 |
|---|---|---|
| Intra-minute opportunity | Best-so-far dynamic 约 `0.0114`，但资产间不稳定 | 只测试为 late-minute rescue 或 tie-break execution layer，不作为 standalone final strategy |
| Order-flow events | Cancel Depletion fixed 约 `0.0056`；quantile validation 有 predictability，但 dollar edge 弱 | 只作为 optional filter / confirmation 测试，不作为主策略 |
| Calmness | BUY 经常为正，SELL 经常为负 | 重点测试 side-specific filter，尤其 BUY-only calmness filter；除非 validation 支持，否则避免 symmetric gating |

### 关键数据事实

当前训练数据中，每个资产约覆盖 270 分钟，时间大致为 09:30 到 13:59。

| Asset | Rows | Minutes | Mean spread | Spread uniqueness |
|---|---:|---:|---:|---:|
| AMZN | 175,338 | 270 | 0.1414 | 116 |
| GOOG | 100,048 | 270 | 0.3239 | 243 |
| INTC | 430,718 | 270 | 0.0125 | 7 |
| MSFT | 443,425 | 270 | 0.0124 | 8 |

这进一步确认了一个结构性分割：AMZN/GOOG 的 spread variation 足够大，可以做 spread-cost timing；INTC/MSFT tick 很密，但 spread-state variation 几乎不存在，所以 spread-only signal 在这两个资产上很难产生真实 alpha。

## 2. Final Milestone 要求转化成具体工作

Final milestone 最终需要交付：

- 一个 finalized execution algorithm，规则、参数和实现都要明确。
- 对 Milestone 1 中 1-3 个强方向做更深入探索，而不是浅层扩展很多弱方向。
- 一个 combined strategy，可以是 asset routing、signal combination、regime switching 或 layered logic。
- 清晰的 in-sample 和 out-of-sample performance tables，按 asset 和 overall 展示 BUY、SELL、SPREAD improvement。
- 能用于最终 2-page report 和 18-minute presentation 的干净图表。
- 严格 point-in-time 的 feature / threshold computation，不能有 future leakage。
- 一个干净、可读、end-to-end automated 的 workflow，后续 OOS 数据到来后可以直接重跑。

## 3. 核心研究路线

推荐的 final milestone 主线分两层：

1. 基于 Milestone 1 最强信号，先建立一个高可信的 asset-aware router。
2. 再测试适度的 layered combination 或 score-based combination，看看是否能在 validation 上提升，同时不引入明显 overfit。

这样既能保持对强信号的深度，也能继续探索不同组合结构，而不是陷入“只做一个简单策略”或“做太多花哨策略”的两端。

## 4. 候选最终算法

### Candidate A: Global MPQ Backbone

目的：建立一个稳健的 global baseline，避免一开始就进入脆弱的 per-asset optimizer。

规则：

- BUY：当 `MicropriceEdge_1 >= 0.10` 且 `QueuePressure_30s >= 0` 时执行。
- SELL：当 `MicropriceEdge_1 <= -0.10` 且 `QueuePressure_30s <= 0` 时执行。
- Fallback：`last`。

保留原因：

- Milestone 1 中 4/4 assets 都是正收益。
- Fixed threshold 和 dynamic threshold 在 spread improvement 上基本打平，但 fixed 更容易解释、更稳定。
- 这是最干净的 single algorithm candidate。

### Candidate B: Asset-Aware Router

目的：利用 Milestone 1 已经发现的资产微观结构差异。

初始规则：

- AMZN/GOOG：使用 `SpreadCompression_60s`，strict dynamic q90 threshold。
- INTC/MSFT：使用 MPQ fixed。
- Fallback：`last`。

为什么有潜力：

- 在 spread 有真实变化的资产上使用 spread signal。
- 避免把 spread strategy 硬套到 tick-constrained 的 INTC/MSFT 上。
- 规则简单，final presentation 中容易讲清楚，也容易防守。

主要风险：

- Per-asset routing 容易被质疑为 overfit，所以必须通过 train/validation selection，而不能直接凭 Milestone 1 overall result 决定。

### Candidate C: Layered Router With Secondary Rescue Signal

目的：在不牺牲 primary signal quality 的前提下，减少有害 fallback。

初始规则：

- 对 AMZN/GOOG，优先尝试 `SpreadCompression_60s`。
- 如果到 late-minute cutoff 后 primary signal 仍未触发，则允许 MPQ 或 BookSlope 在 directional pressure 一致时执行。
- 对 INTC/MSFT，优先尝试 MPQ。
- 如果到 late-minute cutoff 后 MPQ 仍未触发，则允许 BookSlope dynamic 或 QueuePressure fixed 在方向一致时执行。
- 如果仍然没有触发，则 fallback 到 `last`。

待测试参数：

- Late-minute cutoff：minute progress 的 50%、67%、75%。
- Secondary signal choice：MPQ only、BookSlope only、MPQ OR BookSlope。

为什么值得测试：

- Milestone 1 多次发现 fallback artifact 会主导结果。
- 一个受控的 rescue layer 可能减少 forced last-tick executions，同时不需要过度放松 primary threshold。

主要风险：

- “多个信号谁先触发就执行”可能引入 noisy triggers，导致执行质量下降。
- 必须单独拆分 signal-triggered minutes 和 fallback minutes，确认 improvement 不是 artifact。

### Candidate D: Small Score / Voting Model

目的：测试 signal-level combination，但不构建难解释的复杂 ML model。

可能的 BUY score：

```text
BuyScore =
  w_spread * rank_past(SpreadCompression_60s)
+ w_mpq    * MPQ_BuyConfirm
+ w_bs     * rank_past(BookSlopeImbalance_5)
+ w_qp     * rank_past(QueuePressure_30s)
```

SELL score 使用对应的 negative-direction ranks / signals。

约束：

- 只使用小规模 nonnegative weight grid。
- 所有 rank / threshold 必须使用 past-only rolling 或 expanding，并且 `shift(1)`。
- 权重只能在 development training 上选择。
- 只有 validation 明显提升，并且 per-asset behavior 稳定，才进入最终候选。

默认预期：

- 这是研究候选，不是默认 final answer。如果它只是在 in-sample 上小幅提升，应该拒绝，而不是为了更高数字强行采用。

## 5. Development Split 与 Validation Protocol

因为官方 OOS 数据通常会在最终展示前 1-2 天才给到，所以当前数据需要先做内部 development split。

主要切分：

- Development train：前 2/3 分钟，约 09:30-12:29。
- Development validation：后 1/3 分钟，约 12:30-13:59。

稳健性检查：

- Walk-forward slices：用更早窗口训练，用后续连续窗口验证。
- 看 per-asset validation，不能只看 overall。
- 对每个 asset 和 side 拆分 trigger/fallback。
- 做 fallback-only vs signal-triggered improvement decomposition。

最终汇报口径：

- 冻结 final algorithm 之后，当前完整训练文件作为 in-sample 结果汇报。
- OOS 数据到来后，使用完全相同的 frozen code 直接跑，不重新调参。

## 6. Signal Deepening Tasks

### SpreadCompression deepening

重点资产：

- AMZN
- GOOG

参数网格：

- Past median window：30s、60s、120s。
- Dynamic quantile：q80、q85、q90、q95。
- Dynamic threshold window：180s、300s、600s。
- Strict vs deadline-relaxed。

决策规则：

- 如果 strict dynamic q90 在 validation 上仍然最好，或接近最好且更稳定，则保留。
- 如果 DDL 的 trigger-rate gain 换来的 spread improvement 损失过大，则拒绝 DDL。
- 不要把 INTC/MSFT 的 spread result 解读为真实 alpha，除非 signal-triggered minutes 本身也显示 improvement。

### MPQ deepening

重点资产：

- AMZN
- GOOG
- INTC
- MSFT

参数网格：

- `MicropriceEdge` fixed threshold：0.05、0.10、0.15。
- `QueuePressure` window：10s、30s、60s。
- Confirmation gate：strict sign gate vs small soft gate。
- Fixed vs dynamic threshold 只作为 stability check。

决策规则：

- 如果 validation spread 和 dynamic 打平，优先 fixed。
- BUY 和 SELL 都必须保持合理，不能只靠一边撑起 spread improvement。
- 检查 threshold 是否应该保持 symmetric，还是需要 side-specific。

### Imbalance deepening

候选信号：

- QueuePressure fixed。
- BookSlope dynamic。
- WDI dynamic 只作为 weaker reference。

具体任务：

- 做 MPQ 与 imbalance signals 的 correlation / overlap analysis。
- 看 trigger overlap：BookSlope 是否能抓到 MPQ miss 的 minutes。
- 看 conditional improvement：BookSlope 是否能改善 MPQ fallback minutes。

决策规则：

- 只有在 validation 上能增加 MPQ 之外的额外 improvement，且不损害 SELL，才把 imbalance 放进 secondary layer。

### Exploratory filter deepening

候选信号：

- EventCalmScore。
- QuoteAge。
- CancelDepletionPressure 或另一个代表性 order-flow event signal。
- Best-so-far opportunity edge。

处理方式：

- 不作为 standalone final algorithm。
- 如果 calmness filter 能改善 BUY 且不破坏 SPREAD，可以测试 BUY-only filter。
- Opportunity edge 只作为 late-minute rescue 测试。
- 如果 validation 中出现 sell-side asymmetry 或 fallback artifact，直接拒绝。

## 7. Engineering Plan

### 新 notebook

建议创建：

```text
Signals/Final/final_strategy_execution.ipynb
```

Notebook 章节建议：

1. Final strategy objective and Milestone 1 carry-over。
2. Data loading, train/validation split, and sanity checks。
3. Reusable factor computation functions。
4. Reproduce key Milestone 1 baselines。
5. Candidate A: MPQ global。
6. Candidate B: asset-aware router。
7. Candidate C: layered router。
8. Candidate D: score/voting model。
9. Validation comparison and final selection。
10. Frozen final algorithm。
11. Full in-sample run。
12. OOS run hook for future data。
13. Final tables and plots for report。

### Reusable code

如果 final router 可以清晰地放在 notebook 中，就先放在 notebook 中，避免不必要地修改 `exec_framework`。

只有在确实需要复用功能时，才考虑修改 `exec_framework`，例如：

- `run_router_experiment(asset_frames, specs_by_asset)`
- custom per-minute trigger priority logic
- signal-vs-fallback decomposition tables

如果修改 `exec_framework`，必须同步更新 `exec_framework/README.md` 或 `exec_framework/FRAMEWORK_DETAIL.md`，并在四个资产上做 smoke checks。

### 输出文件

建议后续输出目录：

```text
proj_report/final_milestone/
```

后续可逐步生成：

- `final_milestone_work_plan.md`
- `final_strategy_result_summary.md`
- `results/final_overall_comparison.csv`
- `results/final_per_asset_comparison.csv`
- `results/final_trigger_fallback.csv`
- `figures/final_compact_dashboard.png`
- `figures/final_per_asset_detail_*.png`

## 8. Final Algorithm Selection Criteria

主指标：

- Validation `Spread_ImproveMean`，因为它同时综合 BUY 和 SELL execution quality。

必须检查：

- Overall validation spread improvement 为正，并且能和 Milestone 1 的强信号竞争。
- Per-asset spread improvement 不能只由单一资产贡献。
- BUY 和 SELL 不能出现严重不对称，除非有清楚解释。
- Trigger rate 不能退化：除非机制本身支持，否则避免接近 0% 或接近 100%。
- Fallback 不能主导结果。
- Signal-triggered minutes 必须显示真实 improvement，而不是只靠 fallback artifact。
- Dynamic thresholds 必须 past-only 且 shifted。
- Causal backtest 中不能使用 full-sample quantile fill。

Tie-breakers：

- 简单规则优先于复杂规则。
- Per-asset 行为稳定优先于 overall 数字更高但集中在单一资产。
- 如果 performance 打平，且 signal 已经是 composite signal，则 fixed threshold 优先于 dynamic。

## 9. Main Risks and Controls

| Risk | 为什么重要 | Control |
|---|---|---|
| Overfitting per-asset routes | Asset-aware routing 可能只是记住了 Milestone 1 结果 | 用 train/validation selection，并在 OOS 前冻结 |
| Fallback artifact | Last-tick fallback 在趋势期可能伪装成 alpha | 汇报 signal-triggered vs fallback decomposition |
| Tick-size compression | INTC/MSFT 即使方向预测正确，dollar edge 也很小 | 看 relative stability，避免 spread-only logic |
| Dynamic threshold leakage | Rolling threshold 可能不小心看到 current/future data | 使用 rolling/expanding history + `shift(1)`，不做 global fill |
| SELL-side degradation | 多个 calmness / order-flow signals 帮 BUY 但伤 SELL | BUY 和 SELL 分开测试，允许 side-specific filters |
| Model choices 太多 | 最终策略会变成难解释的迷宫 | 限制 final candidates，提前定义 rejection criteria |

## 10. Immediate Next Steps

1. 创建 `Signals/Final/final_strategy_execution.ipynb`。
2. 抽取或重写干净的 factor functions：SpreadCompression、MPQ、QueuePressure、BookSlope，以及少量 selected filters。
3. 加入基于 minute time 的 development train/validation splitter。
4. 在 final notebook 中复现 Milestone 1 主要 baselines，作为 regression check。
5. 先实现 Candidate A 和 Candidate B。
6. 只有在 fallback decomposition 可用后，再加入 Candidate C。
7. 只有当 A/B/C 明显还有提升空间时，再加入 Candidate D。
8. 在 OOS 数据到来前冻结 final algorithm。

## 11. Expected Final Narrative

最终项目叙事大概率应该是：

- Milestone 1 证明了 market microstructure signals 确实有用，但前提是 signal mechanism 必须匹配 asset microstructure。
- Spread compression 对 wide-spread assets 很强，但对 tick-constrained assets 结构性较弱。
- MPQ 是 robust cross-asset directional backbone。
- Imbalance signals 如果能覆盖 MPQ missed minutes，可以作为 secondary layer 增加价值。
- Exploratory signals 说明了 prediction 不一定能转化成 execution edge，因此最终只谨慎地作为 filters 使用。
- Final algorithm 不是一个“magic factor”，而是一个有纪律的 asset-aware execution system：规则 point-in-time、逻辑可解释、代码 OOS-ready。
