# slides大纲：

1. 适用一页slide，明确项目的主要任务：是时序的算法交易执行，baseline是每分钟第一个tick Buy/Sell trade 1 market order 的价格，我们每分钟都需要执行一次，如果信号没触发执行，则fall back到最后一个tick执行。关于任务背景和内容，你可以参考@AGENTS.md和@/proj_report/project_plan.md.

2. 简单介绍我们的 Pipeline。可以参考/Signals/Spread/spread_compression*.ipynb。Signals/中每个idea下面的每个notebook文件，都是一次标准pipeline。slides页数你自己把控: 
   - 因子/信号的计算与检验（分布、时序变化等等）
   - 检验信号的对未来价格变化的预测能力
   - monetization，模拟执行实现回测
     - 固定阈值执行
     - 动态阈值执行
     - Buy/Sell 灵活搭配 op 实现不同逻辑

3. 依次介绍/Signals/下3个有比较好结果的idea方向，每个idea都要详细，slides页数不限。
   1. #TODO 具体的每个idea下的结构想法，你根据我们讲的去补充好
   - Spread
   - Fairprice
   - Imbalance
4. 依次介绍/Signals/下3个比较creative的idea方向。
   1. #TODO 具体的每个idea下的结构想法，你根据我们讲的去补充好
   - Orderbook Event
   - Calmness
   - Opportunity
