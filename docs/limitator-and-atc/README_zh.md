# Limitator 与算术张量曲线

[项目首页](../../README_zh.md) · [English](README.md) · [八项对照](#八项对照) · [出处与适用条件](#出处与适用条件)

研究图解 · 2027 年 1 月 1 日

## 从测量到构造

在调度问题中，用一个模块替换上层节点。在算术几何中，更换构造曲线所用的张量价。这两种变化各自保留了什么？图中还用两根竖杆与两列系数说明，各项的值尚未确定，彼此的关系却可能已经确定。

[高清 PNG](zh/from-measurement-to-construction.png) · [单页 PDF，含原文链接](zh/from-measurement-to-construction.pdf)

![在各自的适用条件下，Limitator 的模块替换保留最少统一备用编号数，ATC 第 XXIX 篇选定系统的完整周期矩阵在更换张量价后保持不变。图下方对照了杆高之比和系数之差。](zh/from-measurement-to-construction.png)

## 八项对照

两台机器各有三格，接下两个各占一格的任务后，还剩四格。此时能接下一个需要整台机器的任务吗？只知道总余量，答案仍不确定。如果可以决定任务放在哪里，把两个小任务集中到同一台机器上，就能留出另一台空机。

[高清 PNG](zh/eight-dimensions-comparison.png) · [单页 PDF，含原文链接](zh/eight-dimensions-comparison.pdf)

![八项对照涵盖认知、替换、选择、排除、问题切入点、主动构造、组合边界和最终目的。等效与替换最相近，构造能改变什么则有所不同。](zh/eight-dimensions-comparison.png)

Neon、Carbon、Astra 是Yingtao Chen在项目讨论中使用的 AI 助手称呼。各栏给出对思想和方法相似程度的定性判断，不计总分，也不构成同行评审。第 07 项将整体观测可能遗漏的差异与系统的演化方式分开比较。

## 出处与适用条件

| 问题 | 依据与边界 |
| --- | --- |
| 设计问题从哪里来？ | [Limitator v1.0.0 第 2.2 节](https://github.com/AquaticCC/limitator/blob/1141757b78e4b6233a31bb89f9ec4fec057f900c/papers/Limitator_v1.0.0_zh.md#L85-L89)记录了[算术张量几何](https://github.com/openai/math/tree/2c4c41bc28c6b9ea621a8ca587988cfff55c269c/preprints/Arithmetic-tensor-geometry-December-11-2026)与[合成算术上同调第一篇](https://github.com/openai/math/tree/5fb5af031f96140e0879663415a68e2969072960/preprints/Synthetic-arithmetic-cohomology-I-Construction-and-Riemann-Roch-December-25-2026)带来的启发。与 [ATC 第一篇](https://github.com/openai/math/blob/c2ab1aacf3956511db957253dc2a81f987ce529a/preprints/The-arithmetic-tensor-curve-December-30-2026/I/README.md)的对照是事后回顾，各自结论依赖各自的证明。 |
| 调度者能从读数中确定什么？ | [两台机器的例子](https://github.com/AquaticCC/limitator/blob/1141757b78e4b6233a31bb89f9ec4fec057f900c/papers/Limitator_v1.0.0_zh.md#L157-L191)只考虑占一格或整台的任务。[模块替换定理](https://github.com/AquaticCC/limitator/blob/1141757b78e4b6233a31bb89f9ec4fec057f900c/papers/module_replacement/limitator_module_replacement.tex#L555-L573)要求从空载开始，内部请求涉及的集合两两相离或彼此包含，跨模块请求涉及所参加模块的全部叶子。若允许[点名内部叶子](https://github.com/AquaticCC/limitator/blob/1141757b78e4b6233a31bb89f9ec4fec057f900c/papers/module_replacement/limitator_module_replacement.tex#L691-L706)，原有读数可能不够。 |
| 更换张量价后保留什么？ | [ATC 第 XXIX 篇](https://github.com/openai/math/blob/c2ab1aacf3956511db957253dc2a81f987ce529a/preprints/The-arithmetic-tensor-curve-December-30-2026/XXIX/paper.tex#L354-L402)比较了允许的张量价下选定系统的完整周期矩阵。[能否推广到所有系统仍是开放问题](https://github.com/openai/math/blob/c2ab1aacf3956511db957253dc2a81f987ce529a/preprints/The-arithmetic-tensor-curve-December-30-2026/XXIX/paper.tex#L240-L251)。两张网面只示意不同选择，不能据此推断曲线整体等价。 |
| 哪些量可变，哪些关系不变？ | 两根竖杆立在水平地面上，受到同一束斜射平行光照射。在[第 XXIX 篇的奇素数例子](https://github.com/openai/math/blob/c2ab1aacf3956511db957253dc2a81f987ce529a/preprints/The-arithmetic-tensor-curve-December-30-2026/XXIX/paper.tex#L488-L547)中，固定曲线后，对指定秩零分量的检验能确定同阶两项系数之差。[整体行列式检验](https://github.com/openai/math/blob/c2ab1aacf3956511db957253dc2a81f987ce529a/preprints/The-arithmetic-tensor-curve-December-30-2026/XXIX/paper.tex#L1133-L1179)则可能遗漏分量差异。 |
| 非负性可以排除什么？ | 项目中的矩问题给定单位区间上分布的前三阶矩。两个非负多项式给出第四阶矩的精确界，这个例子中每个端点都对应唯一分布。[ATC 第一篇](https://github.com/openai/math/blob/c2ab1aacf3956511db957253dc2a81f987ce529a/preprints/The-arithmetic-tensor-curve-December-30-2026/I/paper.tex#L16699-L16712)利用多个副本上的截面空间秩的极限排除非整数重数。 |

**时间线。** 图中统一采用北京时间（UTC+8）。[SAC 合并](https://github.com/openai/math/pull/11)、[Limitator v1.0.0 发布](https://github.com/AquaticCC/limitator/releases/tag/v1.0.0)和 [ATC 合并](https://github.com/openai/math/pull/12)是公开仓库事件。蓝图、低维接口笔记、两根杆附记分别采用项目文件的修改、创建和修改时间。这些日期只说明所列事件的先后。

**说明。** 引语出自 Chen 在 2026 年 12 月 31 日的讨论。题图由 ImageGen 生成，图中几何图形均为示意。[DOI 10.5281/zenodo.25733642](https://doi.org/10.5281/zenodo.25733642) 对应 Limitator v1.0.0，两幅图均在该版本发布后制作。
