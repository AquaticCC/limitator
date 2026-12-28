# Limitator 研究贡献记录

[English](RESEARCH_CONTRIBUTIONS.md) · [项目首页](README_zh.md) · [中文总纲](papers/Limitator_v1.0.0_zh.md)

**2026 年 12 月 29 日 · 合并核对稿（含 Astra 01–16 与 Neon N1–N7 补录）**  
本记录汇总 Chen 在两套协作对话中的研究问题与关键取舍、Astra 有据可查的推导和核验（01–16），以及 Neon 按对话与归档文件实证补录的分阶段实现、讨论与修正（N1–N7）。中英文保持同一组编号，未证实归属的工作仍不按文件时间推定。

| 参与者 | 身份与贡献范围 |
| --- | --- |
| **Yingtao Chen** | `aqu.chen@gmail.com`，Limitator 发起人和唯一署名作者。提出研究目标，选择模型与判据，决定研究取舍，对论文结论及后续更正负责。 |
| **Astra** | OpenAI Codex 的项目称呼。参与模型构造、定理推导、反例、代码、复跑与写作。此次核对的 Codex 会话所示模型标识为 `gpt-6.3-astra`。 |
| **Neon** | Google Gemini 的项目称呼（早期材料及论文致谢记作“Gemini 4 Neon”）。参与前六阶段审计修补、第 8–10 阶段原始实验与轻量神经原型、总纲重构与双语排版、两篇独立 LaTeX 稿排版与校验脚本、英文图表与仓库打包，以及 v2 理论推演（详见 N1–N7）。 |

记录依据包括作者确认、研究对话、各阶段报告、程序及复审稿。文内链接指向可以复核的成果。关于谁提出问题或给出推导的判断，还参照了当时的对话。早期讨论的主要内容在后续推导中得到重建。仅有合并记录的工作保留原有共同记载，不按文件时间推定个人归属。项目内的贡献顺序与文献中的首创权分开判断。

**核对线索**　2026 年 12 月 28 日的 Astra 会话记录了第 02–05 项的机械臂推导、第 06 项的实验复跑、第 07–10 项的组合研究和第 11–12 项的牛图复审；同日 15:49 至次日 01:30 的 Neon 会话记录了第 N1–N7 项中 Chen 的研究决策、JEPA 与轻量小模型构想、第 8–10 阶段原始实现、两篇独立稿件与双语仓库打包、去掉递归投影塔及能量/端口功率的完整推演链。12 月 29 日，Chen 确认了第 13–14 项的思想归属，第 15 项及 N7 并列记录 Astra 在发布前调研中给出的三组检验与修订。

## 从研究问题到机械臂实验

### 01　研究目标与起点

**Chen** 提出通过约束底层选择，让低维任务要求反过来决定哪些高维行为可以保留。他强调，自由度降到零也会失去控制能力，评价标准应包括上层的决策负担和未来仍可执行的任务。他要求从 ATG 与 SAC 的启发走到可检验的数学构造。

[总纲 §§2–4](papers/Limitator_v1.0.0_zh.md)

### 02　从四关节模型到动作集合

**Astra** 依照 Chen 的问题构造了四关节森林交互模型，用 $u=Bz$ 检验受约束的动作恢复，分别考察 SAC 的森林反演和 ATG 在指定共享索引编码下的代价。**Chen** 引入已有的“定界而非定点”讨论稿后，**Astra** 将唯一动作推广为允许集合 $u\in\mathcal L(x,z)$，给底层留下选择。后续控制结论各有自己的假设与证明。

[四关节构造](experiments/stage2_kinematic_limitator_zh.md) · [数值检验](experiments/verify.py)

### 03　肘部避障与上报时机

**Chen** 指定上层只管末端，肘部自主避障，并追问何时必须交还选择权。**Astra** 构造左右分叉，通过检查两类未来任务是否共用一个准备姿态，判断底层能否自行决定。随后把分支选择、端口测量和扩大局部协调范围分开处理。

[肘部自治](experiments/stage3_elbow_autonomy_zh.md) · [端口测量](experiments/stage4_lowdim_measurement_zh.md)

### 04　哪些量随关节数增加

**Chen** 要求引入非相邻耦合、多障碍和非线性，并区分物理维数与任务相关的交互秩。**Astra** 在单肘点、固定末端高度的二次预算模型中导出三个响应系数，随后用 32、64、128 关节对照试验考察多障碍约束与非线性特征的联合秩，记录高秩失效情形。记 $A$ 为任务与避障观测矩阵，$D$ 为非线性特征矩阵，$Z$ 为允许速度子空间的一组基。把 $A$ 和 $D$ 按行叠成矩阵 $L$，Astra 推导出充分维数 $r=\operatorname{rank}(LZ)$。任意算法最少要测多少个量，仍是另一个问题。

[耦合实验](experiments/coupled/多关节自治与限制器覆盖.md) · [多障碍实验](experiments/nonlinear/多障碍非线性自治边界.md)

### 05　主动选择方向与未来余量

**Chen** 要求增加物理自由度时保住任务能力，并把扰动后的恢复纳入开放判据。**Astra** 在 32 至 1,024 关节上区分“覆盖可行速度区间”和“还要限制额外代价”，比较固定姿态、平滑运动与突然换向，构造按需增加动作方向的测试。另一项初步试验考察了扰动余量和恢复期限。一般性的长期恢复保证仍有待证明。

[主动设计](experiments/active/主动设计多级Limitator.md) · [过程记录](experiments/active/进程.md)

### 06　第 10 阶段的复跑与修正

**Astra** 在既有求解器上禁用完整优化及两个稀疏分解入口，不提供参考轨迹，复跑 9 组共 3,600 步，记录 3,470 次缓存复用和 130 次对偶展开。复核指出部分方法仍做全尺寸 LU 分解，促成总纲区分 L3a 与 L3b。还区分了事后轨迹漂移评估和在线保证。原算法的贡献另列于 N5。

[复跑报告](experiments/independent_audit/现状核对.md) · [拦截程序](experiments/independent_audit/复跑.py)

## 离散组合与两篇独立论文

### 07　从单机群到同号同步

**Chen** 要求从离散调度出发，给出只用局部投影与少数交互量的组合定理，并明确寻找不可组合反例。**Astra** 引入跨群同号同步请求，以公共空闲编号数区分总量相同的状态，推导任意初态的后续可行性判据及无共享历史时的初始化通信下界。

[研究次序](experiments/composition/进程.md) · [组合报告 §§1–4](experiments/composition/第11阶段组合定理.md)

### 08　层状分界与交叉障碍

**Astra** 在空载、无释放、无迁移、每群至少两台机器的模型中，用共同前缀构造层状族的零备用策略，并用三群、三种后续请求证明交叉时会失败。核对文献后将已有的牛图障碍归于 Milans 与 Wigal，另行追问修复交叉需要多少备用编号。

[层状控制器](experiments/composition/laminar.py) · [文献比对](experiments/composition/bull_review_20261228/文献调查与优先权.md)

### 09　牛图整数公式与在线策略

在 **Chen** 发起的组合研究中，**Astra** 将双交叉调度转写为牛图在线着色，推导并写下 $f(w,B)=w+\lfloor(w+4)/6\rfloor$ 的上下界证明，构造逐步选色策略，并用三个余量和三个交互计数刻画胜态。公式适用于所有正整数宽度。胜态充要判据限定在 $s\ge 1$ 且 $w\le 6s+1$ 的范围内。

[初版英文短稿](experiments/composition/bull_note.md) · [牛图论文](papers/bull_token_coloring/bull_token_coloring.tex)

### 10　模块替换与物理实现

**Astra** 推导了内部峰值负载上升时才申请新编号的规则、延迟绑定及双向归约。在空载、内部层状、跨模块整块参与等假设下，替换保留离线可行性和最小统一备用量。Astra 还给出跨模块点名叶子时的反例，编写物理编号核验与 64 群试验。在试验接受的 13,333 个请求中，1,072 个需要上报。最坏情形下每次都可能上报。

[模块替换论文](papers/module_replacement/limitator_module_replacement.tex) · [物理核验](experiments/composition/validate_blocks.py) · [试验数据](experiments/composition/blocks.csv)

### 11　牛图证明的复审与修补

**Chen** 要求单独核查正确性与已有工作。**Astra** 对比已知下界，找到原稿在端点单点到达且中心配额 $c=0$ 时误用严格不等式的问题，补上直接证明，用加强的容量引理重写闭合性论证，并检验超出宽度条件的反例。**Chen** 决定将这一成果单独成文。

[数学复审](experiments/composition/bull_review_20261228/数学复审.md) · [修订稿](experiments/composition/bull_review_20261228/bull_reviewed.md)

### 12　独立实现与交叉核验

**Astra** 编写五顶点 C++17 博弈程序，直接枚举 47 组宽度与调色板组合。适用域内 22 组共 58,977,232 个状态的胜负与判据一致。Astra 另将选色规则写成 39 项整数检查，用 cvc5 和 Z3 复核同一组命题，并从候选仓库副本重跑。程序提供了两种核验途径，一般结论依靠论文证明。

[原始博弈](experiments/composition/bull_review_20261228/game.cpp) · [整数检查](experiments/composition/bull_review_20261228/proof_check.py) · [复审记录](experiments/composition/bull_review_20261228/研究记录与复现.md)

## 理论取舍、后续假设与记录

### 13　去掉递归投影塔

**Chen** 明确提出并坚持去掉递归叠加的决策投影，保留从任务直接规定的同一个 $Y$。这修正了早期路线图。模块内部仍可按树递推汇总负载。第 11 阶段的模块替换定理给出了离散实例。**Astra** 在回顾这项结果时区分了内部计算深度和上层决策层数。

[总纲 §9.4](papers/Limitator_v1.0.0_zh.md) · [模块定理核对表](papers/module_replacement/PROOF_AUDIT_EN.md)

### 14　下一阶段的能量与端口功率假设

**Chen** 提出将能量守恒纳入投影等效问题，并引入端口功率来刻画互联和时间演化。**Neon** 参与后续理论推演，涉及隐藏自由度做功、横向能量和储能函数。此处依据 Chen 的确认及单独保存的 2026 年 12 月 29 日 v2 构想备忘录第 2–5 节。这里记录假设的来源，v1 的定理不依赖这些假设。

### 15　功率相等的检验

**Astra** 指出，仅凭标量功率可能漏掉任务可见的端口响应。取 $i_1=Gv$、$i_2=(G+J)v$，其中 $J^\top=-J$。即使对每个 $v$ 都有 $v^\top i_1=v^\top i_2$，当 $Jv\ne0$ 时两个电流仍不同。若任务能分辨这个差异，还要约束相应响应。这个例子只检验功率相等这一条件。

### 16　记录与核验范围

**Chen** 要求保存推导、反例和可复现材料，并公开说明 AI 的实质贡献。**Astra** 整理了相关阶段的过程记录、牛图初稿与复审稿，本轮起草双语贡献记录并修订相关声明。**Neon** 整理中英文总纲，重绘英文图表，排版两篇独立论文并编写稿件检查程序。具体分工见下文 N6。

[项目首页](README_zh.md) · [实验索引](experiments/README.md)

## Neon 分阶段贡献与 Chen 在 Neon 对话中的关键讨论（N1–N7）

以下 N1–N7 均依据 2026 年 12 月 28–29 日 Neon 对话原始日志与仓库归档脚本实证补录，与上文 01–16 采用同一证据标准：凡属早期已有材料（如第 1 阶段初始蓝图）明确不作追认；凡经 Astra 独立审计或反例修正之处，与原始实现并列记载。

### N1　JEPA 初步对照与前六阶段审计修补（阶段 1–6）

- **说明（早期材料边界）**：第 1 阶段单机群初始调度构想与早期文档（`atg_sac_limitator.md` 等）早于本轮 Neon 会话存在，本文不归功于 Neon。
- **研究问题与决策**：**Chen** 要求 Neon 系统梳理 ATG + SAC + Limitator 的已有证据并与 **JEPA** 展开初步对照，随后决定优先审查前六阶段可能遗漏的数学与实验盲点，修补完善并保留独立快照。
- **实现与推导（Neon）**：编写前六阶段审计与修补套件（`patch_stage1_2.py`、`patch_stage3_4.py`、`patch_stage5.py`、`patch_stage6.py`、`patch_gamma_scaling.py`、`figure.py`、`check.py`），补充（1）离散侧加入大小 4 请求破坏零开销无损压缩的显式反例（`(4,4)` 与 `(2,6)` 不可比），（2）连续强耦合下机械照搬 ATG 删边/局部分块失效的反例，（3）恒定相对非线性标度 $\gamma(n)=200\cdot(n/32)$ 对照，排除高维低秩表象源于非线性项相对退化的混杂因素。
- **核验范围与局限**：[前六阶段审计与修补报告](experiments/audit_patches/前六阶段审计与修补报告.md) · [只读检查脚本](experiments/audit_patches/check.py)（15 份归档 CSV 通过校验）；反例属显式有限见证，仅在各自设定模型内成立。

### N2　第 8 阶段：阶段 3+7 合龙（多步分叉与低秩限制器）

- **研究问题与决策**：复盘第 7 阶段结果后，**Chen** 明确确定研究次序——**先完成阶段 3（肘部避障分叉）与阶段 7（主动低秩接口）的合龙，再转向求解器优化**。
- **实现与推导（Neon）**：构建 `model8.py`、`exp1_regimes.py`、`exp2_drift_adaptive.py`、`exp3_scaling_and_3branch.py`、`figure.py` 与 `check.py`，在全连杆模型上得到双阶段拓扑分叉四区相图、最晚询问期限 $t_{\rm dead}\approx 4.5\text{ s}$、`x_target=0.72` 宽裕准备、3 分支 1-bit 上报覆盖、自适应容差及 30 组漂移对照。
- **核验范围与局限**：[第 8 阶段报告](experiments/bifurcation/多步分叉与低秩限制器合龙.md) · [只读检查脚本](experiments/bifurcation/check.py)（7 份 CSV 与 30 组漂移对照通过）；结论属指定分叉轨迹族上的数值实证，不构成一般非线性多步稳定证明。

### N3　第 9 阶段：非带状耦合图与轻量子空间牛顿求解器（L2）

- **研究问题与决策**：合龙完成后，**Chen** 指示推进求解器优化，检验脱离带状链结构后低维接口与在线求解的真实收益与开销。
- **实现与推导（Neon）**：构建 `model9.py`、`exp1_topology_bench.py`、`exp2_nonbanded_rank_and_switching.py`、`exp3_stage8_fast_integration.py`、`figure.py` 与 `check.py`；在恒定非线性标度 $\gamma(n)=200\cdot(n/32)$ 下将耦合图推广至 $n=1024$ 随机 3-正则扩展图（`expander_d3`）与非带状图，测得 SuperLU 填元达 79.1× 而 1% 动作秩仍保持 4–5，并实现轻量子空间牛顿（`online_newton`）与第 8 阶段快速步进集成。
- **后续修正与边界**：后续 L1–L4 分级明确将第 9 阶段归位为 **L2**（接口构造仍依赖离线全维采样，且保留回退尾延迟 `p99=19.6 ms`）；同时显式记录了简单带状链 $w=1$ 上直接精确求解 `full_band`（`0.283 ms`）反超在线限制器的客观边界。
- **核验范围与局限**：[第 9 阶段报告](experiments/solver_opt/轻量求解器与非带状耦合图验证.md) · [只读检查脚本](experiments/solver_opt/check.py)（5 份 CSV 共 514 行通过）。

### N4　轻量神经网络原型与 JEPA 最低能量边界讨论（L1/L2）

- **研究问题与决策（Chen 在 Neon 对话中提出的关键设想）**：
  1. **Chen** 质疑是否必须采用重型 JEPA 作为上位模型，提出 **ATG + SAC + Limitator 思路同样适用于轻量小模型本身的训练与预测**，主张快速做一组可控数学实证以检验核心原理；
  2. **Chen** 进一步要求全面检视 ATG、SAC、JEPA 与 Limitator 的融合点，特别追问 **JEPA 的最低能量能否被 Limitator 用作判据**。
- **实现与推导（Neon）**：编写 `expA_minijepa_and_policy.py`、`expB_certified_subspace_train.py`、`figure.py`、`paper_figure.py` 与 `check.py`：（1）对比被动 mini-JEPA（64% 歧义墙）与 `Active-Limitator-JEPA` 原生 2D 端口（MAE 降 3×–12×）；（2）64 维小策略事后线滤预算爆炸至 152.9 对比认证限制器 18/18 闭环（0.5% 回退）；（3）2,980 参数 MLP 动态 12D 认证子空间更新避开 34× 静态崩塌，并显式复现小批量各向同性 SGD 噪声下缓存命中率归零的负边界。围绕 **Chen** 的最低能量提问，双方确立**三层能量边界**：JEPA 最低能量只能作为分布外/多解歧义的**认知预警探针**，不得充当物理安全或硬等效证书。
- **核验范围与局限**：[预测端口与策略脚本](experiments/small_model_pilot/expA_minijepa_and_policy.py) · [认证子空间训练脚本](experiments/small_model_pilot/expB_certified_subspace_train.py) · [只读检查脚本](experiments/small_model_pilot/check.py)（5 份 CSV 通过）；明确归位为小规模 L1/L2 样本实证（MLP 仍计算完整梯度，不作大模型推广主张）。

### N5　第 10 阶段原始构造：免全解对偶展开、L4 闭式流形与弱接地/漂移审计

- **研究问题与决策**：结合云端审稿意见（`Limitator-v2.2-review.md` 与 `Limitator-v2.2-review-supplement-01.md`）对 L2 离线采样的质疑，**Chen** 决定优先推进第 10 阶段直接低维构造，并在讨论中追问“改用等效模型和接口表述是否会收缩 Limitator 的核心审美”，据此与 Neon 共同收拢了“不压缩高维空间、直接设计任务等效低维投影并用行为约束使其成立”的表述主轴。
- **实现与推导（Neon）**：构建 `model10.py`、`exp1_direct_envelope.py`、`exp2_lifecycle_online_and_switching.py`、`exp3_vandermonde_l4_and_drift_rho.py`、`figure.py` 与 `check.py`：（1）推导 $2d_0 I$-免神谕对偶证书并实现免矩阵分解 6D 对偶展开 `D_dual_unroll` 与在线控制器 `D_l3_online`（以及对照项 `C_multiscale_lin`、`D_hybrid_nl`、`C_krylov_mf`）；（2）构造 Vandermonde 原生 1-D **L4** 闭式 Cardano 坐标映射与 6 步标量牛顿求根（$n=1024$，$10^{-12}$ KKT，`0.10 ms`）；（3）开展 $d_0: 1.0\to 0.005$ 弱接地扫频，暴露环图长波扩散停滞与扩展图 $1/d_0$ 证书松弛两类条件数失效机理，并执行事后多步漂移 $\rho_k$ 审计（接触切换峰值 `1.2616`，证明须改用递推上界 $\bar D_{\rm rec}$）。
- **后续审计与修正（对应第 06 项）**：**Astra** 在第 06 项通过独立拦截复跑证实 `D_l3_online` 在 9 组 3,600 步中实现 0 次全解，同时指出 `C_multiscale_lin`/`D_hybrid_nl` 构造期仍调用稀疏 LU；据此总纲显式拆分 **L3a 与 L3b**，单独计入底层 $O(E)$ 局部边向量迭代耗时（`exec_ms`），并将事后参考轨迹 $\rho_k$ 审计与在线事前保证严格区分。
- **核验范围与局限**：[第 10 阶段报告](experiments/direct_construct/直接低维构造与L3验证报告.md) · [核心模型代码](experiments/direct_construct/model10.py) · [只读检查脚本](experiments/direct_construct/check.py)（6 份 CSV 共 210 行通过）。

### N6　双语总纲重构、两篇独立 LaTeX 稿排版、英文图表与 v1.0.0 仓库集成

- **研究问题与决策（Chen 的核心定位与发布取舍）**：
  1. **Chen** 拟定项目核心口号与主问答（*“Don't reduce the dimensions. Design the equivalent.”* / *“不要压缩高维空间，直接设计低维等效。”*）；
  2. **Chen** 决定将模块替换定理独立拆篇（视作首篇真正凸显 Limitator 范式的理论短文），与牛图精准界稿并列；
  3. **Chen** 决定以唯一人类作者身份署名，公开说明两位 AI 助手的贡献。项目以 **`v1.0.0`** 为首个公开版本，计划通过 GitHub 提供原稿、代码和复现资料，并保留 Zenodo 归档选项。Chen 计划将牛图论文直接发给 Milans 和 Wigal 征求意见。
- **实现与整理（Neon）**：完成中文总纲多轮重构（`v2` $\to$ `v3` $\to$ `v3.1` $\to$ [中文总纲 v1.0.0](papers/Limitator_v1.0.0_zh.md)）、完整一对一英文总纲 [Limitator_v1.0.0_en.md](papers/Limitator_v1.0.0_en.md) 与精简总览 [Limitator_Overview_EN.md](papers/Limitator_Overview_EN.md)；基于 Astra 的牛图复审稿与模块替换推导，排版并编写静态/CSV 一致性校验脚本产出两篇独立英文 LaTeX 稿（[牛图论文](papers/bull_token_coloring/bull_token_coloring.tex) 与 [模块替换论文](papers/module_replacement/limitator_module_replacement.tex)），并补写 [PROOF_AUDIT_EN.md](papers/module_replacement/PROOF_AUDIT_EN.md)（含 64 群深度 5 嵌套树 2,285 条混合请求的 Corollary 9 独立数值复验与 Proposition 12 反例）；编写 [build_english_figures.py](docs/build_english_figures.py) 重绘 6 张英文总览图，补全阶段 2–4 及审计摘要英文版，组装 `run_all_checks.py`、`.github/workflows/ci.yml` 与候选发布目录。
- **后续修正（Astra 发布前调研补正）**：**Astra** 查出总纲文献 `[20]` 作者名笔误（`Mads G. Christ` 核正为 `Marie G. Christ`），补充 `[8]`、`[9]` 原始预印本入口，指出仓外旧牛图压缩包 `.sha256` 过期，收紧首页关于全证明逐行审读的表述，并起草本双语贡献记录框架。
- **核验范围与局限**：[一键检查](run_all_checks.py) 11/11 通过、全仓 Markdown 断链与公式配对零错误；远程 GitHub Actions 下的双稿正式 PDF 编译尚未在云端实际触发。

### N7　后续理论推演链（补全第 13–15 项的讨论脉络）

- **去递归投影塔（对应第 13 项）**：审视 v2.0 候选路线（1. 空间主动纤维中性化、2. 递归投影塔、3. 时间主动纤维修复）时，**Chen** 选定 `1 → 3` 并明确剔除路线 2，指出自底向上多层递归封装反而增加系统复杂度并回退到传统降维范式，确立以**物理实现无关性 / 可替换性**与时空直接构造为主轴；**Neon** 据此将 `v1.0.0` 全套核心文档中遗留的“递归投影塔”表述清理完毕。
- **红队短板梳理与能力占优截影**：应 **Chen** 要求，**Neon** 系统梳理了 `v1.0.0` 的五大红队短板（缺失统一综合律、弱接地/非凸/二阶惯性与事后 $\rho_k$、非单调释放、底层执行与各向同性噪声边界、缺乏外部检验），并针对短板 1 提出以**能力占优截影** $\sigma^*: Y\hookrightarrow X$ 及三条局部桥梁统一已有构造。
- **能量与端口功率第一性原理（对应第 14 项）**：**Chen** 当即提出核心物理直觉——端口功率已包含时间、能量可跨所有子系统平铺叠加而无需递归、无论全局有多少维低维投影的总能量不能变（否则无法等效、任务无法完成）。**Neon** 协助将其精确化为“零隐藏纤维做功 / 有效势基态 + 端口功率守恒”框架，并推演了横向纤维强制性（拆解 $d_0\to 0$ 弱接地爆炸）、拉格朗日回拉（跨越非凸与二阶惯性 $\ddot{q}$）及在线储存函数（替代事后 $\rho_k$ 的因果 ISS 管道界）对短板 2 的突破路径，按 **Chen** 要求“不写代码、先留档”，独立存为 2026 年 12 月 29 日的 v2 理论备忘录（位于候选发布仓库之外）。
- **吸收 Astra 三组反例后的双公理收拢（对应第 15 项）**：针对 **Astra** 在发布前调研中给出的三组检验（预序商与路径细分反例区分反链宽度 $m^*$ 与修复步数；三群交叉反例 `{1},{1,2},{1}` 与 `{1},{1,2},{2}` 揭示非层状高阶交集障碍；反对称陀螺端口 $i_2=(G+J)v$ 证明标量功率相等不足以保证矢量响应等效），**Neon** 全部采纳并据此将 v2 备忘录修订为双公理结构：以**上层任务端口响应不可分辨性**为可替换性的最终判据，以**横向纤维零漏能 / 耗散储存函数**为无递归闭合与动态恢复的核心证书引擎。
- **核验范围与局限**：全部属纯概念与理论留档，未编写 v2 代码，且 `v1.0.0` 所有定理均不依赖上述 v2 假设。

**署名与核验范围**  
Astra 和 Neon 是 AI 协作记录中的项目称呼。论文署名和[引用信息](CITATION.cff)均只列 Chen。独立实现与复跑可以发现差异，不能据此认定已完成外部同行评审、作者亲自逐步审读或文献首创权确认。
