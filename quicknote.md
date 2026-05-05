# spread

- spread_exe
  - 这个思路和课堂样例基本一样
  - 可能的问题：
    - AMZN，GOOG的分布还可以，但是INTC、MSFT的分布不太行
      - INTC、MSFT的 spread 变化range取值比较少
      - ma20会好一点：前者更正态；后者取值空间更多一点
    - quantile图看的话，AMZN的效果好点
    - tmd ma20和midprice标准化，ai都忘回测了，不过无所谓了。似乎反而没改进
  - Improvement：
    - 固定、动态都有提升
    - 分资产看：
      - Fixed:AMZN、GOOG有提升，其他两个0提升
      - Dyn: INTC,MSFT有微弱提升

- spread compression
  - - `SpreadCompression_60s = (PastMedianSpread_60s - Spread) / (PastMedianSpread_60s + eps)`
  - 当前spread相对于历史水平变小时，因子值变大，执行买卖交易
  - 总的来说，比 spread提升了
  - 可能的问题：
    - 依旧是对spread变化不频繁的INTC和MSFT，效果不行。最基本的fallback率就很高
      - trigger率低，通过动态阈值能改进，但依旧效果一般
    - per asset看的话
      - 动态效果好点
      - INTC buy 有改进，sell没有； MSFT相反。（个人认为只是因为大的趋势+fall back导致的数据误差。比如：INTC在下跌大趋势中，多次fallback买，就会导致buy有improvement）

- spread compression ddl
  - 通过根据time in 1 min，relax阈值
  - Relaxed fixed threshold：`0.05 * (1 - MinuteProgress)`。
  - Relaxed dynamic threshold：`DynThreshold * (1 - MinuteProgress)`。
  - trigger率有很好的提升
  - 虽然看似improvement降了一点，但是我们能发现，主要的性能损失是在buy improve方面。这是合理的，因为对于大跌趋势，buy执行，越不fall back，我们必然表现会差点
  - 至于INTC、MSFT因为spread数值原因，确实是不适合spread类

- spread best so far
  - `MinuteSpreadBestEdge = PrevMinSpreadSoFar - Spread`。
  - 当且仅当当前 `Spread` 小于本分钟此前最小 `Spread` 时，`MinuteSpreadBestEdge > 0`，表示出现了新的分钟内 best-so-far spread opportunity。
  - fixed: 只要大于0；Dynamic：设为，当处于历史99%quantile时
  - 一个低相关的想法吧，但是肯定没前面几个好用
  - 问题：
    - 显然，还是对INTC、MSFT这种spread变化少的股票很难有用。
      - 特别是，出现buy正，sell负的情况，这种基本就是fall back太多

## fairprice

- microprice
  - `Microprice_1 = (AskPrice_1 * BidSize_1 + BidPrice_1 * AskSize_1) / (BidSize_1 + AskSize_1)`
  - `MicropriceEdge_1 = (Microprice_1 - MidPrice)/spread
  - BUY 触发：`MicropriceEdge_1 >= threshold`，也就是价格有上行压力时尽早买。
  - SELL 触发：`MicropriceEdge_1 <= threshold`，也就是价格有下行压力时尽早卖。
  - 这个是带方向判断的，所以可以看看quantile图
    - AMZN，MSFT的quantile能看出来，INTC、MSFT的ratios能看出来
  - 对应的，在AMZN、INTC、MSFT上都有很好的效果，GOOG也有，但是不稳
  - fixed换dynamic后，也要很好提升
  - trigger rate都挺高的

- fairprice + queue pressure 确认
  -  `Microprice_1 = (AskPrice_1 * BidSize_1 + BidPrice_1 * AskSize_1) / (BidSize_1 + AskSize_1)`
  - `QueuePressure_30s = rolling_30s_sum(DeltaBidSize_1 - DeltaAskSize_1) / rolling_30s_sum(|DeltaBidSize_1| + |DeltaAskSize_1|)`

  - **BUY signal**：只有当 `QueuePressure_30s >= 0` 时保留 `MicropriceEdge_1`，否则设为 `NaN`
  - **SELL signal**：只有当 `QueuePressure_30s <= 0` 时保留 `MicropriceEdge_1`，否则设为 `NaN`

  - #TODO：queue pressure 这个似乎分布又很正态，未来价格预测也不错。可以考虑试试这个
  - MPQ fixed/dyn 效果都还可以
  
- fairprice + wdi
  - `WDI_5 = (∑_i (1/i) * BidSize_i - ∑_i (1/i) * AskSize_i) / (∑_i (1/i) * BidSize_i + ∑_i (1/i) * AskSize_i)`，其中 `i = 1..5`

  - BUY signal：只有当 `WDI_5 >= 0` 时保留 `MicropriceEdge_1`，否则为 `NaN`
  - SELL signal：只有当 `WDI_5 <= 0` 时保留 `MicropriceEdge_1`，否则为 `NaN`

  - #TODO：同样的wdi5也和queue pressure类似
  - 确认后，也是效果还行，但改进似乎没有很明显

- fairprice + queue pressure + relax 
  - dynamic这块，能改进一点

- fairprice + queue pressure + soft gate
  - 其实就是确认时候的阈值，不直接设为0，而是+-0.05
  - 没啥意义，也没什么明显的改进

- fairprice + queue pressure + spread
  - 也就是在spread小的时候，才确认信号
  - dynamic的改进看似是有的，但是很明显可以看到，更低的trigger ratio + buy有改进，但是sell变差，说明其实没有改进本质，只是享受下落趋势
  - AMZN的dyn sell改进了，这个小点可以以后再确认

## imbalance

- book slope imbalance
  - 本次研究的 factor 名称是 `BookSlopeImbalance_5`，目标是刻画 5 档 order book 的深度价格阶梯形状，而不是直接使用 top-level microprice、queue imbalance 或 WDI。直觉上，如果 ask 侧从 best ask 往深档移动得更快，且可见 size 加权后的平均距离更大，说明 ask ladder 相对更陡或更薄；如果 bid 侧更陡，则反向。

  - `AskSlope_5 = sum_i AskSize_i * (AskPrice_i - AskPrice_1) / sum_i AskSize_i`, `i = 1..5`
  - `BidSlope_5 = sum_i BidSize_i * (BidPrice_1 - BidPrice_i) / sum_i BidSize_i`, `i = 1..5`
  - `BookSlopeImbalance_5 = (AskSlope_5 - BidSlope_5) / (AskSlope_5 + BidSlope_5 + eps)`
  - 数学公式定义完备，分布不错，挺正态的
  - 看quantile图啥的，感觉对未来收益率变化倒还好，不是很强
  - fixed
    - 在AMZN、GOOG的improvement、trigger都可以
    - 在INTC、MSFT的trigger太低，所以即使buy improvement有点用也没用
  - dyn
    - trigger比较高水平下，比较好的improvement，可以的

- obi
  - 没写好，暂时问题比较大

- queue pressure
  - 分布好
  - quantile看了，对未来价格变化确实好
  - dynamic可能还得调，trigger率被降了，导致sell部分的improvemnt没了

- queue hybrid
  - buy 用 dyn，sell 用 fixed
  - 也有点道理。但主要我们看quantile，short部分也就是左侧的quantile组，不是线性的，所以可能sell侧直接fixed更稳健。
  - 但这个有点过拟合

- WDI
  - 主信号：`WDI_5 = (sum_i w_i * BidSize_i - sum_i w_i * AskSize_i) / (sum_i w_i * BidSize_i + sum_i w_i * AskSize_i)`
  - 权重设计：`w_i = 1 / i`，因此更靠近盘口顶部的 level 权重更高
  - `WDI_5` 为正表示近端 bid liquidity 更强，更像上行压力
  - `WDI_5` 为负表示近端 ask liquidity 更强，更像下行压力
  - 和queue pressure类似
    - 分布还可以
    - #TODO 怎么似乎没我wdi confirm的那个文件里的quantile表现好，我去确认下（确认了，一样的因子，效果也差不多，确实一般）
    - 但这个的dynamic的效果不错，trigger不错，反而是fixed一般

## Opportunity

- best so far edge
  - 本 notebook 研究一个**因果的分钟内 best-so-far 执行边际**：只在当前 quote 明确优于本分钟此前所有可见 best quote 时触发交易。它不是微价格方向预测因子，而是一个更偏执行时点选择的信号，因此预期和 microprice 类信号相关性较低。
  - BUY: `PrevBestAskSoFar = groupby(Minute).AskPrice_1.cummin()` 后在同一分钟内 `shift(1)`；`BuyBestSoFarEdge = PrevBestAskSoFar - AskPrice_1`。
  - SELL: `PrevBestBidSoFar = groupby(Minute).BidPrice_1.cummax()` 后在同一分钟内 `shift(1)`；`SellBestSoFarEdge = BidPrice_1 - PrevBestBidSoFar`。
  - 当 BUY edge `> 0` 时，当前 ask 比本分钟此前所有 ask 都低；当 SELL edge `> 0` 时，当前 bid 比本分钟此前所有 bid 都高。
  - 每分钟第一笔 tick 的 `PrevBest*SoFar` 是 `NaN`，因此第一笔不会由本因子触发；没有改善时按 `fallback='last'` 执行。
  - 想法可以，但是回测不稳定，可能需要配合别的信号来确认交易机会
  
- price dege
  - 把点位确认的基准改为minute first
  - 分布啥的比best so far好点
  - 最终结果也没啥，goog的buy还可以，之后可以确认下原因
  
- spread price edge confirm
  - 但效果不显著
  
## orderflow event

- cancel depletion

    `CancelDepletionPressure_30s`，即 30 秒滚动撤单/删除流动性消耗压力。

    对每个 tick 记：

    - `Direction_t = Direction_1=Buy_-1=Sell_t`，沿用项目数据口径：`+1` 表示 bid/buy 一侧订单，`-1` 表示 ask/sell 一侧订单。
    - `Size_t = Size_t`。
    - `PartialCancel_t = PartialCancel_1=Yes_0=No_t`。
    - `FullDelete_t = FullDelete_1=Yes_0=No_t`。
    - `CancelDeleteFlag_t = max(PartialCancel_t, FullDelete_t)`。
    - `eps = 1e-12`。

    - 本实验选择 `max` 而不是 sum，是为了把同一 tick 上的 撤单/删除 视为一个 流动性移除事件，避免在极少数双 flag 情况下重复计量；在正常互斥数据中两者等价。
    - CancelDepletionPressure_30s_t = rolling_30s_sum(-Direction_t * Size_t * CancelDeleteFlag_t)
                                    / (rolling_30s_sum(Size_t * CancelDeleteFlag_t) + eps)

  - 分布还可以
  - 但是只在GOOG、INTC，的buy上有效果
  
- burst imbalance
  - 分布不行
  - 似乎是反向的因子，#TODO后续再看
  - 暂时的效果不太行

- exhaustion pressure
  - 分布和上个一样，不太行
  - quantile看还不错
  - fixed的效果也不错
****
- new order replenish
  - 分布一般
  - quantile看是有一定预测力
  - 结果一般，得再研究下
  
- passive liquidity flow
  - 分布不错
  - quantile很好
  - 最后结果暂时不太行，dyn虽然比fixed改进了trigger，但是sell感觉依旧不太行

- nofp
  - 分布不错
  - 最后结果，暂时是buy好 sell 差

## Calmness

- event calm liquidity
  - 一般

- quote age
  - quote age全为正书，非常左偏
  - 之后log后，fixed了，但是没啥效果

- 感觉上面两类里面很多想法，比较creative，但是效果暂时一般，还得深入研究