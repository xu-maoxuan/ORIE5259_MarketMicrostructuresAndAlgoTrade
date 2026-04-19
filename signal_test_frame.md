# Signal test frame

该文件定义了该项目中，标准的因子计算/检验/回测的框架。
当我们有一个因子大致的想法时，你需要遵循这个框架，建立notebook并完成流程。

下面是框架：

## 1. 因子想法

你会被给到一个大的因子主题或者一些细分的想法。你需要确定会具体研究的因子个数、分别是什么、具体表达式等等。你需要把因子的名称、表达式、大致逻辑(包括方向如buy op, sell op)，简单写在notebook的开头

## 2. 数据和参数

该项目中，我们的数据是不变的，都是4个股票的5levels_train的数据。
处理时的格式方法，可参考 @obi_execution.ipynb。
数据里特征的含义等，写很清楚了。注意好数据类型就行。

## 3. 因子计算

3.1 你需要严格按照定义实现每个因子/特征的计算。

Tips：
    我们会有多个因子、多个ticker，你需要都计算好。\\
    滑动窗口按照具体时间或者行数(tick)定义得搞清楚。\\
    缺失值等数据处理时，检查是否有未来数据泄漏问题。\\

3.2 需要对计算完的因子，画出它们数值的时序走势图、柱状分布图。

Tips：
    可参考 @obi_execution.ipynb

## 4 因子检验

实验(可参考 @obi_execution.ipynb)：
    4.1 对于每个tick（每行）的每个因子/特征，我想检验每个tick下的bid1 / ask1 price和该分钟的第一个tick的bid1 / ask1 price1的比较计算差值。
    4.2 检验：tick时间下，每个因子/特征，各自的大小，和这个差值的关系
    4.3 因子分20组quantile，从小到大，体现因子大小； 对每组，统计上文里计算的差值的正负比例和组内平均数。
    4.4 该实验对每个股票ticker都要做，平行画图，横轴为分组，纵轴为要体现的数值；图上不要中文文字；柱状图的颜色浅一点。

## 5 因子回测

可参考 @obi_execution.ipynb

5.1 我们会有固定阈值和动态阈值

5.2 compare_experiments_overall

5.3 plot_compact_dashboard

5.4 per asset

5.5 详细图：参考obi_execution里的：## 9) 详细图：分布 + 触发/回退标注 + 因子值时间序列。

NOTES:
    框架中涉及的exec_framework，可以像上问一样参考@obi_execution.ipynb的对应部分代码，也可以参考 @exec_framework/README.md
