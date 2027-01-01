<div align="center">

# Limitator

### *Don't reduce the dimensions. Design the equivalent.*

**Constraint-Based Direct Design of Task-Equivalent Low-Dimensional Projections**

[English](README.md) · [中文说明](README_zh.md) · [Research contributions](RESEARCH_CONTRIBUTIONS.md) · [Full Monograph v1.0.0 (English)](papers/Limitator_v1.0.0_en.md) · [Full Monograph v1.0.0 (Chinese)](papers/Limitator_v1.0.0_zh.md) · [Concise Overview (EN)](papers/Limitator_Overview_EN.md) · [Module Replacement Paper (LaTeX)](papers/module_replacement/limitator_module_replacement.tex) · [Bull Graph Note (LaTeX)](papers/bull_token_coloring/bull_token_coloring.tex)

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25733642.svg)](https://doi.org/10.5281/zenodo.25733642)
![License: MIT / CC-BY-4.0](https://img.shields.io/badge/License-MIT%20(Code)%20%7C%20CC--BY--4.0%20(Docs)-blue)
![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB)
![Reproducible Audits](https://img.shields.io/badge/Read--Only%20Audits-11%20Suites%20Verified-brightgreen)

</div>

> [!IMPORTANT]
> **Revision notice · 1 January 2027**
>
> This page describes [v1.0.0](https://doi.org/10.5281/zenodo.25733642). Work on v1.0.1 is ongoing. Please apply these corrections when interpreting or citing the results below.
>
> - The exact surplus formula applies to the bull graph and extensions covered by the module replacement theorem. It does not hold for arbitrary crossing systems.
> - The 231 static tests passed an absolute gap threshold of 0.01 on a unit budget. A guarantee of 1% relative to the optimum does not follow.
> - We withdraw the 99.8× speedup claim. The [original benchmark](experiments/direct_construct/direct_switching_l3.csv) compared 12 SPLU requests with 48 direct-method requests.

---

> **Question:** *Can we design complex systems without ever constructing their full state spaces?*
>
> **Answer:** *Directly design low-dimensional task-equivalent projections and establish their validity through behavioral constraints.*

**High-dimensional physical realization with low-dimensional native decision-making.**
Traditional methods treat the full physical state and action spaces as an unavoidable computational starting point, then apply state abstraction, model order reduction, or latent representation learning after the fact. **Limitator** inverts this arrow: high-dimensional physical space may exist objectively and serve as a theoretical reference, yet it need not be a prerequisite for prediction, planning, or decision-making. Dimensionality reduction, communication savings, and wall-clock speedups are consequences of this mechanism—not its definition.

---

## From Measurement to Construction

What stays the same when the underlying structure changes? This research note compares module replacement in Limitator with a change of tensor price on the arithmetic tensor curve (ATC).

[Eight points of comparison](docs/limitator-and-atc/README.md#eight-points-of-comparison) · [Sources and scope](docs/limitator-and-atc/README.md#sources-and-scope) · [Full-size PNG](docs/limitator-and-atc/en/from-measurement-to-construction.png) · [PDF](docs/limitator-and-atc/en/from-measurement-to-construction.pdf)

![From Measurement to Construction. A laminar module preserves minimum uniform spare capacity. For selected systems in ATC XXIX, changing the tensor price preserves the full period matrix.](docs/limitator-and-atc/en/from-measurement-to-construction.png)

---

## Three Paradigms & The L1–L4 Hierarchy

| Dimension | Passive Reduction | Active Compressibility (L2) | **Limitator: Direct Projection Design (L3/L4)** |
| :--- | :--- | :--- | :--- |
| **Starting point** | Given high-dim space $X$ | Given $X$ + behavioral constraints | **Task requirements and necessary task laws** |
| **Primary object** | Low-dim approximation of $X$ | Low-rank subspace extracted from $X$ | **Directly designed task-equivalent projection $Y$** |
| **Role of $X$** | Mandatory input | Mandatory offline/fallback oracle | **Physical reference; not a decision prerequisite** |
| **Role of constraints** | Post-hoc safety filter | Suppress optimal solution rank | **Establish & maintain closed equivalence $\pi: X_{\rm adm} \twoheadrightarrow Y$** |
| **Long-term trajectory** | Better encoders / ROMs | Faster high-dim fallbacks | **Realization invariance & direct spatiotemporal composition** |

Here a **task-equivalent projection** $\pi: X_{\rm adm} \twoheadrightarrow Y$ is not an unconstrained orthogonal projection ($P^2=P$) on ambient space $X$, but a constrained quotient/fiber projection closing the physical dynamics $F$ onto a directly designed low-dimensional task dynamics $G_L$:

$$\pi\big(F(x_t, D_L(x_t, z_t), w_t)\big) = G_L\big(\pi(x_t), z_t\big) \quad \text{(exact or }\varepsilon\text{-certified).}$$

To keep all claims scientifically transparent, every result in this repository is strictly classified across **four levels of avoiding high-dimensional computation**:

| Level | Strict Definition | Verified Instances in This Repository | Honest Residual Dependencies |
| :--- | :--- | :--- | :--- |
| **L1** | Upper-level decision/prediction never reads full physical state | Multi-step bifurcation 0/1-bit protocols (Stage 8); `Active-Limitator-JEPA` 2D native port (`small_model_pilot`) | Underlying training/execution may still touch full state |
| **L2** | Online high-frequency decisions avoid full optimization, while basis construction or fallback still invokes full solves | 1,024-DOF non-banded sampled subspaces & `online_newton` (Stages 7, 9); 64-DOF nullspace tiny policy & 2,980-param MLP 12D update (`small_model_pilot`) | Offline sampling (35 full solves / 895.6 ms on `n=1024 expander_d3`); fallback tail latency (`p99 = 19.6 ms`); MLP still computes full gradient |
| **L3a** | Construction & online decision never sample full-dim nonlinear optima (zero full nonlinear solves), though construction may use sparse linear LU | `C_multiscale_lin` & `D_hybrid_nl` (Stage 10) | Calls 2 sparse linear LU factorizations for $n<1024$ or non-expander topologies |
| **L3b (Strict L3)** | **Zero full-dim nonlinear optimization AND zero $n\times n$ matrix factorizations** across construction and online control; lower layer retains $O(E)$ local vector iterations & residual certification | **Discrete SAC single-system (Stage 1) & Stage 11 laminar / module-replacement / bull controllers**; **Continuous `C_krylov_mf`, `D_dual_unroll` (6D dual QP), `D_l3_online`** (independently verified **0 / 3,600 full solves** across all 9 configs) | Continuous `D_dual_unroll` still executes $O(E)$ local parallel vector iterations (`exec_ms` reported separately; zero full solves $\neq$ zero $O(E)$ iterations), retains a fallback branch, and fails under weak grounding ($\kappa(D^{-1}H)\gg 60$ or small $d_0$) |
| **L4** | Construction, decision, local mapping, and certification all natively low-dimensional (closed-form map + 1-D scalar root-finding; zero $n$-dim optimization or matrices) | **Vandermonde 1-D Cardano nonlinear manifold** (Stage 10 Exp 3A: closed-form Cardano coordinate map + 6 scalar Newton steps, $10^{-12}$ KKT at $n=1024$ in `0.10 ms`) | Strict L4 on general non-separable strongly coupled graphs remains open |

---

## Core Verified Results (Stages 1–11 + Small-Model Pilot)

### 1. Discrete Composition Theorems & Exact Online Token Coloring of the Bull Graph (Stage 11)
* **Standalone LaTeX Papers**: [Compositional Limitators & Module Replacement](papers/module_replacement/limitator_module_replacement.tex) · [Exact Bull Graph Online Coloring](papers/bull_token_coloring/bull_token_coloring.tex) · [Independent Audit Summary](experiments/composition/bull_review_20261228/AUDIT_SUMMARY_EN.md)
* In the same-index synchronous multi-cluster scheduling model (local 1-slot tasks + same-index whole-machine tasks $v_A$, $A \in \mathcal{H}$, no release/migration):
  * **Laminar Iff Theorem**: Starting from empty clusters ($N \ge 2$), a zero-spare lossless online compositional Limitator exists **if and only if $\mathcal{H}$ is laminar**. Active prefix alignment eliminates all interaction state ($m$ scalars, $(3N+1)^m$ exact classes); arbitrary existing states require interaction counts $h_C$ (verified across **36,864 fragmented states & 225,536 transitions**), while unaligned initialization incurs an unavoidable $\lceil \log_2 \binom{N}{k} \rceil$-bit one-way communication lower bound.
  * **Module Replacement Theorem (Physical Realization Invariance)**: Under **any** crossing upper-level interaction graph, each upper virtual node can be replaced by an arbitrary-size laminar sub-module (single-scalar upload $M_D = e_D + \max_{i\in D}(\ell_i + \lceil r_i/3\rceil)$ + deferred index binding), **exactly preserving offline feasibility and the minimum uniform spare capacity $s_{\min}$** (exhaustively checked on **93,829 joint states & 1,032,119 requests**; 64 clusters in 3 modules escalate only **8.04%** of accepted requests). Arbitrary-depth laminar realizations aggregate load locally via $K_C = \ell_C^{\rm node} + \max_{C'\prec C} K_{C'}$ without altering or stacking extra abstraction layers onto the upper task projection $Y$ (while leaf-level storage and broadcast work still scale with leaf count).
  * **Exact Bull Graph Theorem**: For two crossing synchronous tasks on three modules—equivalent to **Milans & Wigal (2020)**'s open online token coloring problem on the **bull graph $B$** (and online multigraph edge coloring on a 5-edge tree)—we prove the exact integer formula for all $w \ge 1$:
    $$f(w, B) = w + \left\lceil\frac{\lfloor w/2 \rfloor}{3}\right\rceil = w + \left\lfloor\frac{w + 4}{6}\right\rfloor \qquad (\text{limiting ratio } 7/6),$$
    closing the gap from the prior upper bound $3\lceil w/2\rceil$ (e.g., $w=64$: $[75, 96] \to 75$), together with an **exact if-and-only-if winning-state characterization** for any proper partial coloring under $s \ge 1, w \le 6s + 1$ using 3 quotas + 3 irreplaceable intersection counters $(i, j, t)$. Independently verified by a raw 5-vertex C++17 graph-game solver across **58,977,232 states inside the theorem domain (0 false positives, 0 false negatives)** and **39 unbounded integer SMT checks** in both `cvc5 1.5.0` (`check-proofs`) and `Z3 5.5.0`, plus $N = 10^{12}$ bucket execution (`~5–7 µs/req`).

### 2. Continuous 1,024-DOF Non-Banded Nonlinear Control: From L2 Decoupling to Strict L3b/L4 Direct Construction (Stages 7, 9, 10)
* **Spatial Treewidth vs. Task Action Rank Decoupling (Stage 9, L2)**: Under constant-nonlinearity scaling $\gamma(n)=200\cdot(n/32)$ (24%–32% quartic share), even as 3-regular expander graphs (`expander_d3`) blow up SuperLU fill-in to **35.3×** ($n=512$) and **79.1×** ($n=1024$), the 1%-certified action subspace rank remains **4–5** across 48/48 poses.
* **Zero-Full-Solve Direct Construction (Stage 10, Strict L3b)**:
  * **Static envelope (zero fallback, 231 sampled points)**: Matrix-free 6D dual unrolling (`D_dual_unroll`, `0.0 ms` construction, 0 full solves, 0 matrix factorizations) achieves **231/231 feasible & $\le 1\%$ certified**; on `n=1024 expander_d3`, `max_extra = 0.00120` (**3.8× tighter** than L2 full-sampled `B` at `0.00458` which spent 35 full solves / `895.6 ms`).
  * **400-step online lifecycle (9 configs, 3,600 steps)**: `D_l3_online` achieves **0 / 3,600 full-dimensional nonlinear solves** (independently confirmed in a clean Python process where `GraphArm.optimum` and `splu` raise exceptions on call: **3,470 reuses + 130 dual unrolls + 0 full solves**). On `n=1024 expander_d3`, total lifecycle time drops from `42,281 ms` (`SPLU`) / `6,059 ms` (`PCG`) / `379 ms` (`L2`) to **`165.5 ms`**, slashing empirical **`p99` tail latency from `19.61 ms` (L2) and `138.05 ms` (SPLU) down to `1.05 ms` (18.7× / 131.3× reduction; empirical benchmark quantile, not a formal WCET proof)**.
  * **98% random switching (zero cache)**: On `n=1024 expander_d3`, `D_dual_unroll` certifies **48/48** in **`1.58 ms` mean / `1.66 ms` max** (**99.8× faster than SPLU, 22.9× faster than PCG, 24.5× lower max latency than L2 `cap=8`**).
  * **Vandermonde L4 separation**: While any fixed linear subspace requires growing rank (and full rank $n$ at $\varepsilon=0$), the native 1-D Cardano manifold hits **$1.48\times 10^{-12}$ KKT in `0.10 ms`** at $n=1024$ with intrinsic dimension **1**.

![Stage 10 Overview: Direct L3/L4 Construction, Lifecycle p99, Weak-Grounding Boundary, Vandermonde L4, and Drift rho Audit](docs/figures/stage10_direct_overview.png)

### 3. Multi-Step Irreversible Bifurcation, $\rho_k$ Drift Audit & Small-Model Transfer (Stages 8, 10, Pilot)
* **Full-link two-phase bifurcation (Stage 8)**: 64-DOF nonlinear 4-zone diagram ($P_0^{\rm nl}=0.4053 \to P_1^{\rm nl}=0.5529$ [+36.4%, 0 bit] $\to P_2^{\rm nl}=1.3994$ [2.53×, 1 bit]), sharp dynamic deadline $t_{\rm dead}\approx 4.5\text{ s}\ll T_{\rm close}=14.0\text{ s}$, 3-branch 1-bit covering ($m^*=2<3$), and non-banded `n=512 expander_d3` closed-loop speedup (**7.6×–16.2× SPLU**).
* **A-posteriori $\rho_k$ drift audit (Stage 10 Exp 3B)**: Direct measurement along knife-edge bifurcation trajectories exposes $\rho_k > 1$ during Phase 2 contact switching (up to **`max_rho = 1.2616`**, Phase 2 mean `1.0008` at `amp=0.72 adaptive`), proving naive cumulative sum $D_{\rm naive}$ is an online heuristic proxy while the exact recursive bound $\bar D_{k+1} = \rho_k \bar D_k + \Delta t\,r_n\sqrt{\mathrm{gap}_k/d_0}$ covers 9/9 trajectories (7/9 closed-loop success).
* **Small-model & non-convex MLP pilot (L1/L2)**: Passive hand-only mini-JEPA deadlocks at **64%** balanced accuracy across $N=30\dots 160$, whereas a 2D Limitator port (L1) cuts $F_2$ MAE **3×–12×**; on 64-DOF closed-loop control (3 seeds, 18 rollouts), post-hoc linear filtering (`Filter-64`) explodes quartic budget to **152.9** (75.1% violation, 0/18), whereas canonical-nullspace tiny MLP + 70 µs certification reaches **18/18** (0.5% full fallback, L2); on a 2,980-param MLP under distribution shift, certified 12D dynamic updates avoid static low-rank's **34×** collapse while reproducing the exact isotropic-noise cache collapse under small mini-batch SGD (`40% → 3.3% → 0%`).

![Small-Model Pilot Overview](docs/figures/small_model_pilot_overview.png)

---

## Explicit Honest Negative Boundaries

We treat negative boundaries as first-class scientific findings—not footnotes:

1. **Task-family sensitivity (discrete)**: Adding size-4 requests to $\{2,6\}$ on 2 capacity-6 machines immediately breaks zero-lookahead lossless equivalence (randomized worst-case success $\le 1/2$); crossing synchronous sets require spare capacity $s_{\min}(w)=\lfloor(w+4)/6\rfloor$; cross-module leaf targeting breaks module replacement.
2. **Flat linear L3 limit**: On non-uniform random `expander_d3` quartic edges, fixed linear L3 subspaces (`C_multiscale_lin` / `C_krylov_mf`) degrade to `0.11–0.28` excess cost—nonlinear dual unrolling is required.
3. **Weak-grounding dual-mechanism failure boundary (Stage 10 Exp 2C)**: Sweeping $d_0: 1.0 \to 0.005$ ($\kappa(D^{-1}H)\to 3500\text{--}4600$) breaks diagonal-metric `D_dual_unroll` via *two distinct mechanisms*: long-wavelength primal diffusion stall on `paired_ring` (`max_extra` blows up to `3.34`), and $1/d_0$ dual-certificate loosening on `expander_d3` (primal excess stays `0.00407`, yet certified gap grows to `2.04`).
4. **Simple banded graphs & tiny dimensions**: On tridiagonal `chain` ($w=1, n=1024$), specialized `full_band` (`0.283 ms`) beats online caching (`0.382 ms`); on `n=64 paired_ring` 98% switching, `full_splu` (`0.73 ms`) beats `D_dual_unroll` (`1.02 ms`).
5. **Isotropic high-entropy excitation**: L2 caches collapse under both 98% random control switching (`cap=4`: 14%–22% reuse) and small-batch SGD noise (`40% → 0%` reuse).
6. **Unaddressed physical & theoretical scope**: Continuous experiments remain deterministic first-order planar kinematics with fixed topology; second-order noisy dynamics, model-error balls, online causal $\rho_k$ bounds, multi-crossing shared centers, release/reclamation scheduling, and continuous compositional error propagation remain open.

---

## Quickstart & One-Command Reproducibility

Requires Python 3.12+ with `numpy` and `scipy` (`matplotlib` and `torch` optional for regenerating plots or re-running the small-model pilot; `c++17` optional to re-run `game.cpp` from scratch):

```bash
pip install -r requirements.txt
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -B run_all_checks.py
# Optional: regenerate all 6 English overview figures from archived CSVs
python3 -B docs/build_english_figures.py
```

`run_all_checks.py` runs **all 11 read-only invariant & audit suites** (Stages 1–11, independent monkey-patched 3,600-step `D_l3_online` zero-full-solve replay, bull graph 136M-state record verification, and static LaTeX checks for both papers and a CSV comparison for the module paper) without modifying any archived data.

---

## Repository Structure

```text
.
├── .github/workflows/ci.yml               # Automated CI (11/11 checks) & LaTeX PDF release build
├── README.md                              # English overview (this file)
├── README_zh.md                           # Chinese overview
├── CITATION.cff                           # Citation metadata
├── LICENSE                                # MIT (code) + CC-BY-4.0 (manuscripts/data/figures)
├── requirements.txt                       # Python dependencies
├── run_all_checks.py                      # One-command read-only verification suite
├── docs/
│   ├── build_english_figures.py           # Reproducible generator for all 6 English figures
│   └── figures/                           # English overview figures (Stages 1–10 + Neural Pilot)
├── papers/
│   ├── Limitator_v1.0.0_en.md             # Complete English monograph (v1.0.0, all 10 sections & 6 EN figures)
│   ├── Limitator_v1.0.0_zh.md             # Complete Chinese monograph (v1.0.0, 18.3k chars)
│   ├── Limitator_Overview_EN.md           # Concise 10-min English executive technical overview
│   ├── module_replacement/                # Standalone Limitator theory paper (Module Replacement, LaTeX)
│   └── bull_token_coloring/               # Exact online token coloring of the bull graph (LaTeX)
└── experiments/                           # Complete stage-by-stage code, CSVs & audits (see experiments/README.md)
    ├── README.md                          # English index of all stages, scripts & reports
    ├── stage2–4 notes (*_en.md / *_zh.md) # Early 4-link kinematics, elbow autonomy & low-dim measurement notes
    ├── audit_patches/                     # Stages 1–6 audit, gamma(n) scaling & counterexamples
    ├── coupled/                           # Stage 5 paired-coupling arm
    ├── nonlinear/                         # Stage 6 multi-obstacle nonlinear boundaries
    ├── active/                            # Stage 7 active low-rank interfaces (L2)
    ├── bifurcation/                       # Stage 8 multi-step topological bifurcation
    ├── solver_opt/                        # Stage 9 lightweight subspace Newton & non-banded graphs
    ├── small_model_pilot/                 # Mini-JEPA, 64-DOF tiny policy, 2,980p MLP training
    ├── direct_construct/                  # Stage 10 zero-full-solve L3a/L3b/L4 & rho_k audit
    ├── independent_audit/                 # Independent monkey-patched zero-full-solve replay
    └── composition/                       # Stage 11 compositional theorems, bull graph C++17 & SMT
```

---

## Research contributions and use of AI

**Yingtao Chen** (`aqu.chen@gmail.com`) initiated Limitator and is its sole author. He asked how much autonomy the lower level can retain while preserving future task choices. He also argued for keeping the task description fixed across different physical implementations.

The project used **Astra** (OpenAI Codex) and **Neon** (Google Gemini) in mathematical research, software development, verification and writing. The [research contribution record](RESEARCH_CONTRIBUTIONS.md) links specific questions, derivations, counterexamples and corrections to the underlying work. [中文贡献记录](RESEARCH_CONTRIBUTIONS_zh.md)

Chen takes responsibility for the claims. The [verification suite](run_all_checks.py) checks recorded results and replays selected experiments. The manuscripts give the mathematical arguments and state their assumptions.

---

## Citation

Please use [CITATION.cff](CITATION.cff) to cite Limitator (`v1.0.0`, DOI: [10.5281/zenodo.25733642](https://doi.org/10.5281/zenodo.25733642)) and include the version you used.

## License

* **Source code** (`*.py`, `*.cpp`): licensed under the **MIT License**.
* **Manuscripts, reports, figures, and CSV datasets** (`*.md`, `*.tex`, `*.pdf`, `*.png`, `*.csv`): licensed under **CC BY 4.0**. See [LICENSE](LICENSE).
