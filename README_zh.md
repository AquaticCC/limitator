<div align="center">

# Limitator

### *不要压缩高维空间，直接设计低维等效。*

**Limitator：基于约束的低维等效投影直接设计机制**

[English](README.md) · [中文说明](README_zh.md) · [研究贡献记录](RESEARCH_CONTRIBUTIONS_zh.md) · [完整英文总纲 v1.0.0](papers/Limitator_v1.0.0_en.md) · [完整中文总纲 v1.0.0](papers/Limitator_v1.0.0_zh.md) · [英文精简总览](papers/Limitator_Overview_EN.md) · [Limitator 独立理论论文（模块替换定理，LaTeX）](papers/module_replacement/limitator_module_replacement.tex) · [牛图在线着色精确界（LaTeX）](papers/bull_token_coloring/bull_token_coloring.tex)

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25733642.svg)](https://doi.org/10.5281/zenodo.25733642)
![License: MIT / CC-BY-4.0](https://img.shields.io/badge/License-MIT%20(Code)%20%7C%20CC--BY--4.0%20(Docs)-blue)
![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB)
![Reproducible Audits](https://img.shields.io/badge/只读不变量复核-11%20套全通过-brightgreen)

</div>

> [!IMPORTANT]
> **修订声明 · 2027 年 1 月 1 日**
>
> 本页介绍已归档的 [v1.0.0](https://doi.org/10.5281/zenodo.25733642)。v1.0.1 正在修订，尚未发布。阅读或引用下文时，请以以下更正为准。
>
> - 备用量精确公式适用于牛图及满足模块替换定理条件的扩展，不能推广到任意交叉系统。
> - 231 个静态测试点均通过了单位预算下 0.01 的绝对间隙检验。由此不能保证相对最优代价的超额在 1% 以内。
> - 撤回 99.8 倍加速的结论。[原计时实验](experiments/direct_construct/direct_switching_l3.csv)中，SPLU 测了 12 个请求，直接法测了 48 个请求。

---

> **核心问题：** *我们能否在不显式构造完整状态空间的情况下，直接设计复杂系统？*
>
> **核心回答：** *直接设计具有任务等效性的低维投影，并通过行为约束使其成立。*

**高维物理实现，低维原生决策（High-dimensional physical realization with low-dimensional native decision-making）。**
传统方法将完整高维物理状态与动作空间视作必经计算起点，再于事后实施状态抽象、模型降维或潜空间压缩。**Limitator** 反转了这一研究箭头：高维物理空间客观存在并可作为理论参照，但**未必是预测、规划与决策的必要前提**。维数下降、通信压缩与计算加速是机制的导出结果，而非其本质目标。

---

## 从测量到构造

换掉底层结构，哪些结果仍然不变？这份研究札记把 Limitator 的模块替换与算术张量曲线（ATC）中更换张量价的例子放在一起比较。

[八项对照](docs/limitator-and-atc/README_zh.md#八项对照) · [出处与适用条件](docs/limitator-and-atc/README_zh.md#出处与适用条件) · [高清 PNG](docs/limitator-and-atc/zh/from-measurement-to-construction.png) · [单页 PDF](docs/limitator-and-atc/zh/from-measurement-to-construction.pdf)

![从测量到构造。在各自的适用条件下，层状模块替换保留最少统一备用编号数，更换张量价保留 ATC 第 XXIX 篇选定系统的完整周期矩阵。](docs/limitator-and-atc/zh/from-measurement-to-construction.png)

---

## 三范式对照与 L1–L4 严格层级

本文所称**低维等效投影**并非无约束全空间上的线性正交投影（$P^2=P$），而是由 Limitator 约束诱导的**受约束商/纤维投影关系** $\pi: X_{\rm adm} \twoheadrightarrow Y$，使物理演化沿该投影闭合到直接设计的低维任务规律 $G_L$：

$$\pi\big(F(x_t, D_L(x_t, z_t), w_t)\big) = G_L\big(\pi(x_t), z_t\big) \quad \text{（精确或 }\varepsilon\text{-认证闭合）}.$$

为保证所有主张透明可证伪，本仓库每一项实验均严格归位至避免高维计算的四个层级：

| 层级 | 严格定义 | 本仓库已证实实例 | 诚实残留边界 |
| :--- | :--- | :--- | :--- |
| **L1** | 上层决策与预测不读取完整高维状态 | 第 8 阶段 0/1-bit 分叉协议；`Active-Limitator-JEPA` 2D 原生端口（`small_model_pilot`） | 底层实现或采样仍可能触及全态 |
| **L2** | 在线高频决策免全维优化，但接口构造或回退仍调用全维求解器 | 第 7、9 阶段千维非带状采样基与 `online_newton`；64 维零空间小策略与 2,980 参数 MLP 12D 更新 | 离线采样（`n=1024` 扩图 35 次全解 / 895.6 ms）；回退尾延迟 `p99 = 19.6 ms`；MLP 仍算完整梯度 |
| **L3a** | 构造与决策零全维非线性最优样本，但构造期仍用少量全尺寸线性稀疏 LU | 第 10 阶段 `C_multiscale_lin`、`D_hybrid_nl` | $n<1024$ 或非扩展图调用 2 次稀疏线性 LU |
| **L3b（严格 L3）** | **全程零全维非线性优化且零 $n\times n$ 矩阵分解**；底层保留 $O(E)$ 局部并行向量迭代与残差认证 | **第 1 阶段单机群与第 11 阶段层状/模块替换/牛图控制器**；第 10 阶段 `C_krylov_mf`、`D_dual_unroll`（6D 对偶 QP）与 `D_l3_online`（独立拦截复跑确认 **0 / 3,600 次全维求解**） | 连续 `D_dual_unroll` 局部执行仍包含 $O(E)$ 边向量迭代（`exec_ms` 单独入账；零全解不等同于零高维迭代），保留后备回退分支，受弱接地条件数限制 |
| **L4** | 构造、决策、局部映射与认证全部原生低维化（闭式坐标映射 + 1 维标量求根；零 $n$ 维优化与矩阵） | **第 10 阶段 Vandermonde 原生 1-D Cardano 非线性流形**（$n=1024$ 闭式 Cardano 坐标 + 6 步标量牛顿、$10^{-12}$ KKT、0.10 ms） | 通用强耦合图如何达严格 L4 仍属开放问题 |

---

## 核心已验证成果（阶段 1–11 + 轻量神经验证）

1. **第 11 阶段：离散组合四大定理与牛图在线着色精确界**（[第11阶段组合定理.md](experiments/composition/第11阶段组合定理.md) · [牛图独立复审](experiments/composition/bull_review_20261228/审查结论.md)）
   * **层状充要分界**：空载同号同步调度下，零备用无损在线组合存在**当且仅当同步族为层状**；任意既有状态由交集计数 $h_C$ 给出严格后缀商（36,864 起点、225,536 转移全验），无共享历史初始化则存在 $\lceil\log_2\binom Nk\rceil$ 比特单向通信下界。
   * **模块替换定理（物理实现无关性与可替换性）**：任意交叉上层图中的每个虚拟节点均可替换为任意规模层状子模块（单标量上报 $M_D$ + 延迟绑定），**精确守恒离线可行性与最小统一备用量 $s_{\min}$**（93,829 联合状态、1,032,119 请求全验；64 群三块饱和流仅 8.04% 上报上层）。任意深度层状实现在内部通过 $K_C=\ell_C^{\rm node}+\max_{C'\prec C}K_{C'}$ 本地汇总负载，**无须改变或向上叠加上层任务投影 $Y$**（同时注意上层状态维数与叶数无关不代表局部存储或广播开销与叶数无关）。
   * **牛图在线着色精确界（闭合 Milans & Wigal 2020 开放问题）**：证明对一切整数宽度 $w\ge 1$ 成立 $f(w,B)=w+\lfloor(w+4)/6\rfloor$（极限比 $7/6$），及 $s\ge 1, w\le 6s+1$ 下 6 计数器充要胜态判据；经独立 C++17 原图求解器核验 **58,977,232 态零误判**，cvc5 1.5.0 与 Z3 5.5.0 复核 39 条无界整数命题全通过。
2. **第 7、9、10 阶段：千维非带状图解耦与严格 L3b/L4 直接构造**（[阶段 10 报告](experiments/direct_construct/直接低维构造与L3验证报告.md)）
   * 恒定非线性标度 $\gamma(n)=200\cdot(n/32)$ 下，`expander_d3`（$n=1024$）SuperLU 填元达 **79.1×**，1% 动作秩仍稳居 **4–5**。
   * 免分解 6D 对偶展开 `D_dual_unroll`（严格 L3b，构造 0.0 ms）静态包络 231/231 全通过认证（`n=1024` 扩图超额 `0.00120` 优于 L2 采样基 3.8×）；`D_l3_online` 跨 9 组 3,600 步实现 **0 次全解**（经独立进程拦截 `optimum`/`splu` 复跑验证：3,470 复用 + 130 展开 + 0 全解），`p99` 尾延迟由 L2 `19.61 ms` / SPLU `138.05 ms` 压降至 **`1.05 ms`**；98% 随机切换零缓存 48/48 认证（`1.58 ms`，快于 SPLU **99.8×**）。
   * 显式给出弱接地扫频 $d_0: 1.0\to 0.005$ 的**双机理条件数失效界**（环图长波扩散停滞 vs 扩展图 $1/d_0$ 证书松弛）。
3. **第 8 阶段与小模型原型**：全连杆双阶段分叉四区相图、$t_{\rm dead}\approx 4.5\text{ s}$、3 分支 1-bit 覆盖、事后 $\rho_k$ 审计（接触切换峰值 `1.2616` 证实须用递推上界 $\bar D_{\rm rec}$）；被动 mini-JEPA 死锁 64% 歧义墙 vs 原生 2D 端口 MAE 降 3×–12×；64D 事后线滤预算爆炸至 152.9 vs Limitator 认证闭环 18/18（0.5% 回退）；2,980p MLP 动态 12D 更新避开静态 34× 崩塌并复现小批量 SGD 噪声缓存边界。

![第10阶段总览图](experiments/direct_construct/direct_overview.png)

![轻量神经网络原型总览图](experiments/small_model_pilot/pilot_overview.png)

> 注：`experiments/` 中保留全部中文原图（供本说明及 [完整中文总纲 v1.0.0](papers/Limitator_v1.0.0_zh.md) 引用）；`docs/figures/` 提供与上述 6 张核心总览图一一对应的全英文版本（可由 `python3 -B docs/build_english_figures.py` 从原始 CSV 一键重绘）。

---

## 一键只读复核

```bash
pip install -r requirements.txt
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -B run_all_checks.py
```

以上命令运行 **11 组只读检查**，包括第 1–11 阶段的记录核验、第 10 阶段 3,600 步拦截复跑、牛图博弈存档核对、两篇论文的 LaTeX 静态检查，以及模块替换论文与 CSV 的数值比对。[自动化流程](.github/workflows/ci.yml)还会编译两篇论文，并在发布 GitHub Release 时附上 PDF。

---

## 研究贡献与 AI 使用说明

**Yingtao Chen**（`aqu.chen@gmail.com`）发起 Limitator 研究，是项目唯一署名作者。他提出在保留未来任务选择的前提下扩大底层自治，并坚持让不同物理实现直接满足同一套上层任务规律。

**Astra**（OpenAI Codex）和 **Neon**（Google Gemini）参与数学推演、程序实现、核验和写作。[研究贡献记录](RESEARCH_CONTRIBUTIONS_zh.md)按问题列出可追溯的构造、反例、修正和相应材料。[English contribution record](RESEARCH_CONTRIBUTIONS.md)

Chen 对研究结论承担科学责任。[核验程序](run_all_checks.py)检查存档结果并复跑部分实验。数学论证及适用条件见各篇正文。

## 引用

引用 Limitator 时，请使用 [CITATION.cff](CITATION.cff) 中的信息并注明所用版本。

## 引用与许可协议

* **引用（Zenodo DOI）**：`v1.0.0` 归档 DOI 为 [10.5281/zenodo.25733642](https://doi.org/10.5281/zenodo.25733642)，完整引用元数据见 [CITATION.cff](CITATION.cff)。
* **源代码**（`*.py`, `*.cpp`）：**MIT License**
* **论文、报告、图表与数据表**（`*.md`, `*.tex`, `*.pdf`, `*.png`, `*.csv`）：**CC BY 4.0**（详见 [LICENSE](LICENSE)）
