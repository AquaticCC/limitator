# Limitator: Constraint-Based Direct Design of Task-Equivalent Low-Dimensional Projections

**Technical Overview & English Summary (v1.0.0)**

*Yingtao Chen (`aqu.chen@gmail.com`)*  
*December 28, 2026*

> **Slogan:** *Don't reduce the dimensions. Design the equivalent.*  
> **Core Question:** *Can we design complex systems without ever constructing their full state spaces?*  
> **Core Answer:** *Directly design low-dimensional task-equivalent projections and establish their validity through behavioral constraints.*

---

## Abstract

Conventional methods for high-dimensional control, planning, and learning treat the full physical state and action spaces as an unavoidable starting point, then apply state abstraction, model order reduction, or latent representation learning after the fact. We advance an inverted paradigm: **high-dimensional physical realization with low-dimensional native decision-making**. A **Limitator** is a task-oriented mechanism that actively designs behavioral constraints on a physical realization so as to establish and maintain a closed **task-equivalent low-dimensional projection** $\pi: X_{\rm adm}\twoheadrightarrow Y$, without requiring explicit construction, search, or optimization over the full high-dimensional space as a prerequisite.

We formalize this mechanism via constrained quotient/fiber projections, introduce a four-level hierarchy (**L1–L4**, with strict **L3a/L3b** separation) and a cross-domain quantifier table, and distill **four basic principles**: (1) ambiguity elimination and state sufficiency; (2) task-rank decoupling without edge pruning; (3) oracle-free residual certification with asymmetric fallback; and (4) cross-horizon closure and irreversible-bifurcation guarding. We validate these principles and expose their explicit failure boundaries across five domains:

1. **Single-system discrete scheduling (L3b Prototype Theorem, §3)**: A 1-D task projection $S_{t+1}=S_t-a_t$ maintained by a local fill-first Limitator reduces equivalence classes from $(N+1)^2$ to the exact minimum $3N+1$ ($N=6$: 1,871/1,871 sequences accepted vs. 1,361 failures for a load-balancing baseline), while adding size-4 requests yields an irreducible online counterexample (worst-case randomized success $\le 1/2$).
2. **1,024-DOF non-banded nonlinear control (L2 decoupling & strict L3b/L4 direct construction, §4–5)**: Under constant-nonlinearity scaling $\gamma(n)=200\cdot(n/32)$ (24%–32% quartic share), 3-regular expander graphs (`expander_d3`) inflate SuperLU fill-in to **79.1×** at $n=1024$ while 1%-certified action rank remains **4–5** (L2). Enforcing a strict **zero-full-nonlinear-solve construction ban**, matrix-free 6-D dual unrolling (`D_dual_unroll`, strict **L3b**, `0.0 ms` construction) certifies **231/231** sampled static-envelope points (`0.00120` max excess on `n=1024 expander_d3`, 3.8× tighter than 35-solve L2 sampling), achieves **0 / 3,600 full solves** across 9 online trajectories (`p99` slashed **18.7× vs. L2** and **131.3× vs. SPLU** down to **`1.05 ms`**, independently re-verified via exception-raising solver interception), and breaks the 98% random-switching zero-cache regime (**48/48 certified**, `1.58 ms` mean / `1.66 ms` max, **99.8× faster than SPLU**). On Vandermonde's separable quartic model, a native 1-D Cardano manifold achieves **$1.48\times 10^{-12}$ KKT in `0.10 ms`** at $n=1024$ (strict **L4**), proving intrinsic nonlinear dimension is distinct from linear span rank. A weak-grounding sweep ($d_0: 1.0\to 0.005$) exposes two distinct failure modes of diagonal L3 unrolling.
3. **Multi-step irreversible topological bifurcation & a-posteriori $\rho_k$ drift audit (§6.1–6.2)**: Full-link 3-circle barrier closed loops establish a 4-zone phase diagram ($P_0^{\rm nl}=0.4053\to P_1^{\rm nl}=0.5529\to P_2^{\rm nl}=1.3994$), dynamic escalation deadline $t_{\rm dead}\approx 4.5\text{ s}\ll 14.0\text{ s}$, 3-branch 1-bit covering ($m^*=2<3$), and an empirical $\rho_k$ audit revealing $\rho_k>1$ at contact switches (peak **`1.2616`**, Phase 2 mean `1.0008`), rigorously separating the exact recursive bound $\bar D_{k+1}=\rho_k\bar D_k+\Delta t\,r_n\sqrt{\mathrm{gap}_k/d_0}$ from the naive cumulative proxy $D_{\rm naive}$.
4. **Lightweight neural world models, policies & non-convex training (L1/L2, §6.3)**: Passive hand-only mini-JEPA deadlocks at **64%** across $N=30\dots 160$ while a 2-D Limitator port (L1) cuts $F_2$ MAE **3×–12×**; post-hoc linear filtering (`Filter-64`) explodes quartic budget to **152.9** (0/18) whereas canonical-nullspace tiny MLP + 70 µs certification reaches **18/18** (0.5% fallback, L2); certified 12-D dynamic updates on a 2,980-param MLP avoid static low-rank's **34×** distribution-shift collapse while reproducing isotropic-noise cache collapse under small-batch SGD (`40% → 0%`).
5. **Discrete compositional theorems, module replacement & exact bull graph online coloring (§7)**: In same-index synchronous multi-cluster scheduling, zero-spare lossless composition from empty state ($N\ge 2$) exists **iff the synchronous family $\mathcal H$ is laminar**; arbitrary existing states admit an exact suffix quotient via intersection counts $h_C$ (36,864 states) with a $\lceil\log_2\binom Nk\rceil$-bit initialization lower bound. The **Module Replacement Theorem** proves arbitrary-size laminar sub-modules can replace upper nodes under *any* crossing interaction graph via single-scalar upload $M_D$ and deferred binding, **preserving exact $s_{\min}$** (93,829 states, 1,032,119 requests; 8.04% escalation at 64 clusters). For two crossing tasks on three modules—equivalent to Milans & Wigal's (2020) open **bull graph online token coloring** problem—we prove **$f(w,B)=w+\lfloor(w+4)/6\rfloor$** (exact limiting ratio **$7/6$**) and a complete 6-counter iff winning-state characterization ($s\ge 1, w\le 6s+1$), verified across **58,977,232 states (0 errors)** by an independent C++17 solver and **39 unbounded integer SMT checks** in `cvc5` and `Z3`.

---

## 1. Formal Framework: Constrained Quotient Projections & L1–L4

### 1.1 Definitions

Given a task family $\mathcal T$, let $(Y, Z, G_L, \mathcal P_Y)$ be a **directly designed low-dimensional task system** (base space $Y$, commands $Z(y)$, dynamics $G_L$, task feasibility predicate $\mathcal P_Y$). Let $(X, U, W, F)$ be the underlying physical realization. A **Limitator** $(L, D_L, \mathcal C)$ constrains admissible physical states $X_{\rm adm}\subseteq X$ and actions $L(x,z)\subseteq U$, implements local realization $u_t = D_L(x_t, z_t)\in L(x_t, z_t)$, and monitors validity via an online certificate/escalation gate $\mathcal C$, establishing a **task-equivalent quotient/fiber projection** $\pi: X_{\rm adm}\twoheadrightarrow Y$:

$$
y_t = \pi(x_t),\qquad z_t = \pi_{\rm pol}(y_t)\in Z(y_t),\qquad u_t = D_L(x_t, z_t),\qquad x_{t+1} = F(x_t, u_t, w_t), \tag{1}
$$

satisfying **dynamic closure** (exact or $\varepsilon_t$-certified):

$$
\pi\big(F(x_t, D_L(x_t, z_t), w_t)\big) = G_L\big(\pi(x_t), z_t\big) \quad \Big(\text{or } d\big(\pi(F(\cdot)),\,G_L(\pi(x_t),z_t)\big)\le \varepsilon_t\Big). \tag{2}
$$

Critically, $\pi$ is a **constrained quotient/fiber projection** rather than a linear orthogonal projection ($P^2=P$) on unconstrained $X$: the low-dimensional base space $Y$ is designed first from task laws, while physical redundancy lives in the fibers $\pi^{-1}(y)\cap X_{\rm adm}$. Moreover, emitting $n$ actuator commands ($T_{\rm exec}$) is accounted separately from high-dimensional decision search ($T_{\rm decide}$) under a **five-part lifecycle ledger**:

$$
\mathrm{Cost}_{\rm life} = (T_{\rm construct},\; T_{\rm decide},\; T_{\rm exec},\; T_{\rm cert},\; T_{\rm fallback}), \qquad \text{reported alongside } N_{\rm full}\text{ and }\mathrm{p99}/\max. \tag{3}
$$

### 1.2 Related Work Positioning

| Related Research Program | Core Approach | Essential Distinction of Limitator |
| :--- | :--- | :--- |
| **Approximate bisimulation / symbolic abstraction** $^{[2,14]}$ | Given plant $F$, passively extract a finite/low-dim abstraction $G$ | Reverses the design arrow: specifies low-dim $Y$ from task laws and shapes constraints so $X_{\rm adm}$ closes onto $Y$ |
| **Compositional supervisory control** $^{[6,7,17]}$ | Modular abstraction & synthesis equivalence avoiding full product automata $^{[17]}$ | Extends beyond event languages to quantitative spare-capacity formulas (§7), continuous nonlinear optimization, and online dual certification |
| **Assume–guarantee contracts** $^{[15]}$ | Design-time interface specifications for compositional verification | Adds runtime oracle-free residual certification and dynamic boundary escalation/fallback |
| **Virtual constraints / HZD / convex safety layers** $^{[1,12,13]}$ | Feedback constraints inducing zero dynamics or post-hoc projection layers | Unifies state equivalence classes, task-rank decoupling, multi-step escalation bits, and full-lifecycle cost (exposing post-hoc linear filter failure in §6.3) |
| **Online token coloring & incremental frequency allocation** $^{[18-20]}$ | Forbidden induced subgraphs (bull graph) and competitive ratios on bipartite/hex graphs | Closes the exact integer palette $w+\lfloor(w+4)/6\rfloor$ and iff partial-coloring characterization for the bull graph, embedding it in module replacement |
| **Latent world models / JEPA** $^{[16]}$ | Passively learn latent predictors from high-dim observations | Passive encoding hits Myhill–Nerode ambiguity walls (64% deadlock); Limitator co-designs constraints for identifiable native ports |

*Boundary on ATG/SAC*: Arithmetic Tensor Geometry $^{[8]}$ and Synthetic Arithmetic Cohomology $^{[9]}$ provided initial conceptual inspiration; all proofs herein rely strictly on explicit combinatorics, convex analysis, and linear algebra without claiming any formal isomorphism.

### 1.3 Cross-Domain Unified Quantifier Table

To prevent conflating incomparable guarantees across domains, each domain's exact preserved quantifier is stated separately:

| Domain | Preserved Capability Quantifier | Guarantee Mechanism | Explicit Mismatch / Open Scope |
| :--- | :--- | :--- | :--- |
| **Discrete single-cluster (§3)** | **All** finite legal suffix sequences (arbitrary order) | Exact proof (Theorem 1) + full enumeration | Monotone, no release/migration; fails upon adding size 4 |
| **Discrete composition (§7)** | **All** legal suffix sequences (or continuations within quota promise) | Proofs of Theorems 3–6. The bull graph result also has 58,977,232 in-scope state comparisons and 39 SMT checks. | Monotone same-index model; leaf targeting, release, and multi-crossing centers open |
| **Continuous fixed-pose / 400-step (§4–5)** | Single-step primal feasibility & $F\le C(v)+\varepsilon$ on sampled envelopes/trajectories | Propositions 3–4 + $2d_0 I$-dual certificate + 3,600-step intercepted replay | 231 static points & 192 switches are sampled benchmarks; fallback branch remains present |
| **Continuous two-phase bifurcation (§6.1–6.2)** | Full-link clearance & $F\le 1$ on specified barrier & branch trajectories | Numerical phase diagram + causal adaptive tolerance + a-posteriori $\rho_k$ audit | Thresholds depend on controller/grid; no reference-free causal $\rho_k$ bound or recovery-time proof yet |
| **Lightweight neural prototypes (§6.3)** | 3-seed unseen trajectory safety or low shift-regime validation MSE | 70 µs physical dual gate / orthogonal gradient residual $\eta_t\le 0.12$ | L1/L2 only; small-batch SGD noise collapses cache; not a large-scale DL/RL benchmark |

---

## 2. Four Basic Principles Under Direct Projection Design

1. **Principle 1 (Ambiguity Elimination & State Sufficiency)**: Actively constraining reachable states collapses Myhill–Nerode future-suffix ambiguity without expanding upper-level observation dimension.
2. **Principle 2 (Task-Rank Decoupling Without Edge Pruning)**: Pruning nonlinear couplings, freezing quadratic bases, or applying post-hoc linear filters fails near nonlinear boundaries; retaining full coupling under tolerance $\varepsilon>0$ (or using nonlinear dual parameterizations) decouples decision dimension from physical DOF $n$ and spatial graph treewidth $w$.
3. **Principle 3 (Oracle-Free Independent Certification & Asymmetric Fallback)**: Low-dimensional execution must be paired with cheap residual certification (`accept` only on hard certificate; `escalate/fallback` on insufficiency, never silent rejection). High-entropy isotropic excitation and weak grounding define sharp operating boundaries.
4. **Principle 4 (Cross-Horizon Closure & Irreversible-Bifurcation Guarding)**: Single-step approximation error accumulates into pose drift that can breach irreversible topological boundaries; instantaneous tolerance must couple to future margin, dynamic deadline $t_{\rm dead}$, and recursive drift dynamics $\bar D_{k+1}=\rho_k\bar D_k+\Delta t\,r_n\sqrt{\mathrm{gap}_k/d_0}$.

---

## 3. Single-System Discrete Prototype (L3b)

Consider $N$ identical machines of capacity 6 (3 slots of size 2) serving irrevocable, non-migratable requests of sizes $\{2, 6\}$ (1 or 3 slots). Unconstrained placement yields exactly $(N+1)^2$ Myhill–Nerode equivalence classes indexed by $(S, F)$ (total free slots $S$, empty machines $F$).

**Theorem 1 (Discrete Direct-Projection Prototype, L3b).** Directly design the 1-D task projection $Y=\{0,\dots,3N\}$ with dynamics $G_L(S,a)=S-a$ and predicate $a\le S$. Imposing the local *fill-first* Limitator (place 1-slot jobs into partially filled machines whenever available) maintains the exact invariant $F=\lfloor S/3\rfloor$, rendering $\pi(x)=\sum_i x_i=S$ an exact lossless quotient with the minimum possible $3N+1$ classes, without ever enumerating the $4^N$ physical states or $(N+1)^2$ unconstrained classes.

*Verification*: Independent enumeration confirms $N=1\dots 8$ exact counts; at $N=6$, across all **1,871** feasible ordered sequences, fill-first accepts **1,871/1,871** while a load-balancing baseline fails **1,361/1,871**. Adding size-4 requests on $N=2$ immediately yields an irreducible online counterexample ($(2,2,4,4)$ vs. $(2,2,6)$; any randomized strategy has worst-case success $\le 1/2$), resolvable only via 1-bit lookahead, delayed placement, or bounded migration cost.

---

## 4. Continuous Nonlinear Theory & Mathematical Refinements

For an $n$-DOF planar redundant arm ($n\in\{32,\dots,1024\}$) with normalized velocity $x=\dot q/r_n$, $r_n=0.2\sqrt{32/n}$, and constraints $R=[y;a;N]\in\mathbb R^{(m+2)\times n}$, we retain all quadratic and quartic coupling edges:

$$
F(x) = x^\top K(q)x + \frac{\gamma(n)}{4}\sum_{e\in E_q}(x_{u_e}-x_{v_e})^4, \qquad \gamma(n)=200\cdot\frac{n}{32}, \tag{4}
$$

where $K(q)\succeq d_0 I$ (standard $d_0=1$, weak-grounding sweep $d_0\in[0.005,1]$) ensures $2d_0$-strong convexity. Scaling $\gamma(n)\propto n$ eliminates the implicit $O(1/n)$ quartic decay of constant $\gamma=200$ (which dropped quartic share from 37.7% at $n=32$ to 3.7% at $n=1024$), holding quartic share consistently at **23.8%–32.1%** across $n=32\dots 1024$.

![Stages 1-6 Audit & Patches Quantitative Controls](../docs/figures/stage1_6_audit_summary.png)

* **Propositions 3 & 4 (Scalar Port Scope)**: For a **1-D scalar task port ($d=1$)**, reachability requires rank $\le 2$ and $\varepsilon$-suboptimal linear rank obeys $r_\varepsilon^{\rm lin}(d=1)\le \min\{n-1,\,1+2\lceil 1/\varepsilon\rceil\}$ (existence via sampling, L2; general $d$-dimensional port bounds $k\le f(d,\varepsilon,\kappa)$ remain open).
* **Theorem 2 (Vandermonde Separation: Linear Span Rank vs. Intrinsic Nonlinear Manifold, L4)**: For $F(x)=\sum_{i=1}^n (x_i^2+c_i x_i^4)$ ($c_i>0$ distinct) with $\sum_i x_i=v$, any fixed linear subspace achieving $\varepsilon=0$ requires full rank $r_0^{\rm lin}=n$ (non-singular Vandermonde derivatives), and any rank-$k$ linear subspace obeys the universal Eckart–Young excess lower bound $\sum_{r>k}\sigma_r^2(X^*)/\sum_j F(x^*(v_j))$. Yet the exact optimal set forms a **1-D native nonlinear Cardano manifold** $x_i(\lambda)=\mathrm{cardano}(2,4c_i,\lambda)$ solved by 1-D scalar Newton on $\sum_i x_i(\lambda)=v$ with zero $n\times n$ matrices (strict **L4**).
* **Oracle-Free $2d_0 I$-Dual Certificate & Recursive Drift Bound**: Maximizing $\ell(x,\lambda)=F(x)-\lambda^\top(Rx-t)-\frac{1}{4d_0}\|\nabla F(x)-R^\top\lambda\|_2^2\le C(v)$ requires only an $(m+2)$-dim Schur-complement NNLS. Across multi-step trajectories with local sensitivity $\rho_k=\|\Phi_{\rm full}(q_k)-\Phi_{\rm full}(q_k^{\rm ref})\|/\|q_k-q_k^{\rm ref}\|$, true pose drift obeys the exact recursive bound
  $$\|q_{k+1}-q_{k+1}^{\rm ref}\|_2 \le \bar D_{k+1} = \rho_k \bar D_k + \Delta t\,r_n\sqrt{\mathrm{gap}_k/d_0}, \tag{5}$$
  whereas naive cumulative sum $D_{\rm naive}=\sum_{j<k}\Delta t\,r_n\sqrt{\mathrm{gap}_j/d_0}$ is strictly an online proxy whenever $\rho_k>1$ can occur.

---

## 5. Continuous High-DOF Validation: L2 Decoupling to Strict L3b/L4 Construction

![Stage 7 Active Multi-Level Limitator Action Rank](../docs/figures/stage7_active_overview.png)

![Stage 9 Non-Banded Graph Decoupling](../docs/figures/stage9_solver_overview.png)

### 5.1 Stage 9 (L2): Treewidth vs. Task Rank Decoupling
Holding edge count $E\approx 2n$ and $\gamma(n)=200\cdot(n/32)$ fixed across `chain` ($w=1$), `paired_ring` ($w=2$), `grid_2d` ($w=\sqrt n$), and 3-regular `expander_d3` ($w=\Theta(n)$), SuperLU fill-in explodes to **35.3×** ($n=512$) and **79.1×** ($n=1024$) on `expander_d3`, yet 1%-certified action rank remains **4–5** across 48/48 poses. With Gram orthogonalization + Lawson–Hanson LDP damped Newton + matrix-free Block Jacobi-PCG fallback, `n=1024 expander_d3` 400-step mean drops to `1.079 ms` (`103.8× SPLU / 16.0× PCG`), but 13 full-solve fallbacks still cap `p99` at `19.6–23.1 ms` (L2 limitation).

### 5.2 Stage 10 (Strict L3b & L4): Zero-Full-Solve Lifecycle Comparison

Enforcing `construct_full_calls == 0` for Methods C and D, we distinguish **L3a** (`C_multiscale_lin` / `D_hybrid_nl`, calling sparse linear LU twice for $n<1024$ or non-expander) from **strict L3b** (`C_krylov_mf`, `D_dual_unroll`—6D diagonal-metric dual QP + $O(E)$ local steps, and `D_l3_online`):

| $n=1024$ `expander_d3` Benchmark | Method (Level) | Full Solves | Construct / Total (ms) | Mean / **p99 (max)** (ms) | Max Excess / Drift |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **Static envelope** (11 pts, 0 fallback) | `B_sampled` $k=4$ (L2) | 35 | `895.6` / — | `0.33` / — | `0.00458` (10/11 cert) |
| **Static envelope** (11 pts, 0 fallback) | `C_multiscale_lin` $k=10$ (L3a) | **0** | `6.6` / — | `0.42` / — | `0.10934` (2/11 cert) |
| **Static envelope** (11 pts, 0 fallback) | **`D_dual_unroll` $d=6$ (L3b)** | **0** | **`0.0`** / — | `0.95` (`0.22/0.58/0.15`) | **`0.00120` (11/11 cert)** |
| **400-step online lifecycle** | `A_full_splu` / `A_full_pcg` | 400 / 400 | `0` / `42,281` · `6,059` | `105.7` / `138.1` · `15.1` / `24.9` | `0.0000` ref |
| **400-step online lifecycle** | `B_online_sampled` (L2) | 13 | `42.6` / `379.1` (`fb=219.3`) | `0.948` / **`19.61`** (`23.46`) | `0.0010` rad |
| **400-step online lifecycle** | **`D_l3_online` (L3b)** | **0** | `41.9` / **`165.5` (`fb=0.0`)** | **`0.414`** / **`1.05`** (`1.55`) | **`0.0009` rad** |
| **98% random switching** (48 steps) | `A_full_splu` / `B_cap8` (L2) | all / 18 | — | `157.2` / `13.93` (`max 40.65`) | `0` / `0.00107` |
| **98% random switching** (48 steps) | **`D_dual_unroll` (L3b, 0 cache)** | **0** | `0.0` | **`1.58`** / **`1.66` max** | **`0.00115` (48/48 cert)** |

* **Independent monkey-patched replay**: Intercepting `GraphArm.optimum`, `model9.splu`, and `model10.splu` to raise exceptions in a fresh Python process confirmed **3,470 reuses + 130 dual unrolls + 0 full solves** across all 9 `(n, topo)` configs (3,600 steps).
* **Vandermonde L4 ($n=16..1024$)**: 1-D Cardano achieves KKT residual `6.93e-14` (`n=16`) to `1.48e-12` (`n=1024`) in `0.05–0.10 ms` (6 Newton steps), whereas Eckart–Young universal linear lower bound grows `1 → 2 → 3 → 6` (SVD projection `3 → 5 → 6 → 10`, numerical rank `18`, exact $\varepsilon=0$ rank `n=1024`).
* **Honest Weak-Grounding Boundary ($n=256$, $d_0: 1.0\to 0.005$)**: As $\kappa(D^{-1}H)$ rises to `4,604` on `paired_ring`, 20-step diagonal unrolling stalls in primal diffusion (`D_extra = 3.34` vs. `C_ms = 0.039`); on `expander_d3` ($\kappa = 3,501$), spectral expansion keeps primal excess tiny (`0.00407`) yet $1/d_0$ certificate scaling loosens the dual gap to `2.04`.

![Stage 10 Direct Construction Overview](../docs/figures/stage10_direct_overview.png)

---

## 6. Multi-Step Bifurcation, $\rho_k$ Drift Audit & Neural Prototypes

![Stage 8 Bifurcation Overview](../docs/figures/stage8_bifurcation_overview.png)

* **Bifurcation & $\rho_k$ Audit (Stages 8 & 10)**: On 64-DOF full-link 3-circle barriers ($\gamma=400$), active preparation lifts 0-bit autonomy +36.4% ($P_0^{\rm nl}=0.4053\to P_1^{\rm nl}=0.5529$) and 1-bit branching extends reach 2.53× ($P_2^{\rm nl}=1.3994$) with sharp dynamic deadline $t_{\rm dead}\approx 4.5\text{ s}\ll 14.0\text{ s}$ and 3-branch 1-bit covering ($m^*=2<3$). On 30 knife-edge runs, `fixed_0.05` fails 2/30 via accumulated Phase 1 drift (`0.020 rad`), while `adaptive`, `fixed_0.01`, and `fixed_0.0005` all pass 30/30 (`adaptive` reduces Phase 1 drift to `0.00118 rad` vs. `0.00805 rad` for `fixed_0.01` at `92.0%` vs. `95.7%` reuse). A-posteriori reference-trajectory measurement of $\rho_k$ detects $\rho_k > 1$ during Phase 2 contact switching (peak **`1.2616`**, mean `1.0008` at `amp=0.72 adaptive`): recursive bound $\bar D_{\rm rec}$ covers **9/9** runs (7/9 closed-loop success), confirming $D_{\rm naive}$ is strictly a proxy.
* **Lightweight Neural Prototypes (L1/L2)**: On 3 seeds, passive hand-only mini-JEPA deadlocks at **64%** balanced accuracy ($N=30\dots 160$) while `Active-Limitator-JEPA` (2D port, L1) cuts $F_2$ MAE **3×–12×** and lifts physical feasibility from 45.0% to 81.2%. On 64-DOF closed-loop control (18 unseen trajectories), `Direct-64` and `Filter-64` both score **0/18** (`Filter-64` explodes quartic budget to **152.9**, 75.1% violation), `Limitator-Pure-ML` reaches **10/18** (`0.054 ms`, 0% budget violation), and `Limitator-Cert-CE` achieves **18/18** (`0.5%` full fallback, `33.8%` pure-ML pass-through, L2). On a 2,980-param MLP under task shift, L2 certified 12-D dynamic updates (`41%` reuse, MSE `0.00862`) avoid static low-rank's **34×** collapse (`0.308`) while reproducing isotropic-noise cache collapse under small mini-batch SGD (`40.0% → 3.3% → 0.8% → 0.0%`).

![Lightweight Neural & Subspace Training Pilot Overview](../docs/figures/small_model_pilot_overview.png)

---

## 7. Stage 11: Compositional Theorems, Module Replacement & Bull Graph Exact Bound

Under same-index synchronous scheduling across $m$ clusters ($N$ machines of 3 slots each, local 1-slot tasks $u_i$, same-index whole-machine tasks $v_A$ for $A\in\mathcal H$, no release/migration):

* **Theorem 3 (Exact Suffix Quotient for Laminar Families)**: For laminar $\mathcal H$ and any fragmented state $x$, $\pi(x)=((S_i)_i,(h_C)_{C\in\mathcal H})$ satisfies $\pi(x)=\pi(x')\iff R(x)=R(x')$, with exact feasibility inequalities $r_i+3\sum_{A\ni i}k_A\le S_i$ and $\sum_{A\supseteq C}k_A\le h_C$ (verified on **36,864 starting states & 225,536 transitions**).
* **Theorem 4 (Lossless Zero-Spare Composition $\iff$ Laminarity + Communication Lower Bound)**: From empty clusters ($N\ge 2$), a zero-spare lossless online strategy exists **iff $\mathcal H$ is laminar** (active prefix alignment maintains $h_C=\min_{i\in C}\lfloor S_i/3\rfloor$, eliminating all interaction state to $(3N+1)^m$ classes). Any crossing pair $(A,B)$ induces a 3-suffix bull obstruction (randomized worst-case success $\le 2/3$; 228 crossing pairs verified). Initializing interaction state from arbitrary unaligned $k$-free clusters requires at least $\lceil\log_2\binom Nk\rceil$ one-way bits.
* **Theorem 5 (Module Replacement Theorem — Physical Realization Invariance & Replaceability)**: Under *any* crossing upper-level graph, replacing each virtual cluster $D$ by an arbitrary-size laminar sub-module (whole-module participation in cross-module tasks, empty initial state) using single-scalar upload $M_D = e_D + \max_{i\in D}(\ell_i+\lceil r_i/3\rceil)$ and deferred local-to-actual index binding **exactly preserves offline feasibility and minimum uniform spare capacity $s_{\min}$** (checked on **93,829 states & 1,032,119 requests**; 64 clusters in 3 modules escalate only **8.04%** of accepted requests). Inside any nested laminar realization, local load aggregates via $K_C = \ell_C^{\rm node} + \max_{C'\prec C} K_{C'}$ without altering the fixed upper task projection $Y$ (while leaf-level storage, local label binding, and cross-module broadcast still scale with leaf count and $O(\log(N+s))$ bit-width). Targeting an individual leaf across modules immediately breaks the interface. Standalone Limitator theory paper: [limitator_module_replacement.tex](module_replacement/limitator_module_replacement.tex) · [Proof Audit](module_replacement/PROOF_AUDIT_EN.md).
* **Theorem 6 (Exact Bull Graph Bound & Iff Winning-State Characterization)**: For two crossing tasks on three modules (Milans & Wigal's $^{[18]}$ online token coloring of the bull graph $B$, equivalently known-degree online multigraph edge coloring of a 5-edge tree),
  $$f(w, B) = w + \left\lceil\frac{\lfloor w/2\rfloor}{3}\right\rceil = w + \left\lfloor\frac{w + 4}{6}\right\rfloor \qquad (\text{limiting ratio } 7/6), \tag{6}$$
  with an exact if-and-only-if winning-state characterization $(i\ge p, j\ge q, u\ge h, t\ge g)$ for $s\ge 1, w\le 6s+1$ (sharp: $w=8,s=1$ empty state is a false positive without the width bound; each of $i,j,t$ is irreplaceable within the counter family). Independently audited via a raw 5-vertex C++17 solver (**58,977,232 states in-scope, 0 errors**) and **39 unbounded integer SMT checks** in both `cvc5 1.5.0` and `Z3 5.5.0`. Standalone LaTeX manuscript: [bull_token_coloring.tex](bull_token_coloring/bull_token_coloring.tex).

### Open Spatiotemporal & Realization-Invariance Agenda

Stage 11 establishes **physical realization invariance** under arbitrary crossing upper graphs: the directly designed macro-task projection $Y$ stays invariant even as the underlying laminar execution pools expand arbitrarily, without requiring bottom-up multi-layer abstraction towers. Rather than stacking hierarchical reduction layers, key open problems for v2.0 center on two direct spatiotemporal axes: (1) **spatial active fiber neutralization**—actively constraining cross-subsystem fiber leakage so local task equivalence lifts directly to global equivalence across continuous and general crossing networks; (2) **temporal active fiber repair**—non-monotone scheduling with task release/reclamation and disturbance recovery with reference-free causal bounds; (3) multiple crossing sets sharing a center; and (4) noisy second-order dynamics and physics-engine / real-hardware deployment.

---

## Research contributions and use of AI

**Yingtao Chen** (`aqu.chen@gmail.com`) initiated Limitator and set the research question of preserving future task choices under local autonomy. He is the sole author and takes responsibility for the conclusions.

Chen used **Astra** (OpenAI Codex) and **Neon** (Google Gemini) for mathematical development, software, verification, figures and writing. The [research contribution record](../RESEARCH_CONTRIBUTIONS.md) documents the derivations and corrections that can be attributed individually. The [experiment index](../experiments/README.md) identifies the numerical tests and replays. The general theorems rely on the arguments in the manuscripts.

---

## References

[1] J. W. Grizzle and C. Chevallereau, *Virtual Constraints and Hybrid Zero Dynamics for Realizing Underactuated Bipedal Locomotion*, arXiv:1706.01127 (2017).  
[2] A. Girard and G. J. Pappas, *Hierarchical Control System Design Using Approximate Simulation*, Automatica 45(2), 566–571 (2009).  
[3] A. L. Stolyar, *MaxWeight Scheduling in a Generalized Switch*, Ann. Appl. Probab. 14(1), 1–53 (2004).  
[4] A. Ahmetoglu et al., *Skill-Driven Neurosymbolic State Abstractions*, NeurIPS 38 (2025).  
[5] J. Achterhold, M. Krimmel, and J. Stueckler, *Learning Temporally Extended Skills in Continuous Domains as Symbolic Actions for Planning*, PMLR 205, 225–236 (2023).  
[6] P. J. Ramadge and W. M. Wonham, *Supervisory Control of a Class of Discrete Event Processes*, SIAM J. Control Optim. 25(1), 206–230 (1987).  
[7] D. Kuperberg and A. Majumdar, *Width of Non-deterministic Automata*, STACS 2018, 48:1–48:14.  
[8] OpenAI, *Arithmetic Tensor Geometry*, preprint, Dec 11, 2026; [GitHub preprint](https://github.com/openai/math/blob/main/preprints/Arithmetic-tensor-geometry-December-11-2026/paper.pdf) (conceptual motivation).  
[9] OpenAI, *Synthetic Arithmetic Cohomology I. Construction and Riemann–Roch*, preprint, Dec 25, 2026; [GitHub preprint](https://github.com/openai/math/blob/main/preprints/Synthetic-arithmetic-cohomology-I-Construction-and-Riemann-Roch-December-25-2026/paper.pdf) (conceptual motivation).  
[10] L. Trevisan, *Notes on the Myhill–Nerode Theorem*, Stanford CS103 (2014).  
[11] K. M. Lynch and F. C. Park, *Modern Robotics*, Cambridge Univ. Press (2017), Sec. 5.3.  
[12] J. Tordesillas et al., *RAYEN: Imposition of Hard Convex Constraints on Neural Networks*, arXiv:2307.08336 (2026).  
[13] S. Yang et al., *Differentiable Safe Controller Design through Control Barrier Functions*, arXiv:2209.00034 (2023).  
[14] P. Tabuada, *Verification and Control of Hybrid Systems: A Symbolic Approach*, Springer (2009).  
[15] A. Benveniste et al., *Contracts for System Design*, Found. Trends Electron. Des. Autom. 12(2–3), 124–400 (2018).  
[16] Y. LeCun, *A Path Towards Autonomous Machine Intelligence*, OpenReview v0.9.2 (2022).  
[17] S. Mohajerani, R. Malik, and M. Fabian, *A Framework for Compositional Synthesis of Modular Nonblocking Supervisors*, IEEE Trans. Autom. Control 59(1), 150–162 (2014).  
[18] K. G. Milans and M. C. Wigal, *Online Coloring a Token Graph*, Graphs and Combinatorics 36(1), 153–165 (2020), doi:10.1007/s00373-019-02125-z, arXiv:1712.08699.  
[19] M. Chrobak, Ł. Jeż, and J. Sgall, *Better Bounds for Incremental Frequency Allocation in Bipartite Graphs*, Theor. Comput. Sci. 514, 75–83 (2013), arXiv:1102.3393.  
[20] M. G. Christ, L. M. Favrholdt, and K. S. Larsen, *Online Multi-Coloring with Advice*, Theor. Comput. Sci. 596, 79–91 (2015), arXiv:1409.1722.
