# Limitator: Constraint-Based Direct Design of Task-Equivalent Low-Dimensional Projections

> **Monograph v1.0.0 · Research draft**  
> This volume brings together discrete scheduling, robotic control and small-model experiments from Stages 1–11. Stage 11 also has separate papers on [module replacement](module_replacement/limitator_module_replacement.tex) and [bull graph coloring](bull_token_coloring/bull_token_coloring.tex). See the [composition report](../experiments/composition/第11阶段组合定理.md), [bull graph review](../experiments/composition/bull_review_20261228/AUDIT_SUMMARY_EN.md) and [continuous-control replay](../experiments/independent_audit/STATUS_AUDIT_EN.md).
>
> **Research contributions and use of AI**  
> **Yingtao Chen** (`aqu.chen@gmail.com`) initiated Limitator. He proposed that the need to preserve future task choices should govern local autonomy, and argued for a single task projection across physical implementations. He is the sole author and takes responsibility for this work.
>
> Chen used **Astra** (OpenAI Codex) and **Neon** (Google Gemini) for mathematical development, counterexamples, software, verification and writing. Astra helped construct the early arm models, replayed the Stage 10 experiment and helped derive module replacement and the exact bull graph bound in Stage 11; Neon assisted with the Stages 1–6 audit patches, original Stages 8–10 and small-model pilot implementations, monograph structuring and bilingual editing, standalone LaTeX typesetting, English figures and repository packaging. The consolidated [research contribution record](../RESEARCH_CONTRIBUTIONS.md) details stage-by-stage attribution and subsequent corrections. Proofs support the general statements. Numerical checks cover the specified instances and conditions.
>
> [Project overview](../README.md) · [Chinese monograph](Limitator_v1.0.0_zh.md)

---

## Abstract

Conventional methods for high-dimensional decision-making and control treat the full physical state and action spaces as an unavoidable computational starting point, then reduce complexity after the fact via state abstraction, model order reduction, latent representation learning, or numerical approximation. We advance a theoretical framework with an inverted starting point: for complex systems serving explicit task requirements, the high-dimensional physical space may exist objectively and serve as a theoretical reference, yet it **need not be a prerequisite for prediction, computation, or decision-making**. We define a **Limitator** as a task-oriented mechanism that actively designs behavioral constraints to **establish and maintain a task-equivalent relationship between a directly designed low-dimensional projection and the actual physical realization**, without requiring explicit construction, search, or compression of the full high-dimensional space as an intermediary—**high-dimensional physical realization with low-dimensional native decision-making**. In this view, compressibility, dimensionality reduction, and computational speedup are derived consequences of the mechanism rather than its fundamental objective: a Limitator does not merely improve our ability to process high-dimensional complexity; it reduces the necessity of processing high-dimensional complexity explicitly at all.

We formalize direct low-dimensional projection design through a **task-equivalent constrained quotient/fiber projection** $\pi: X_{\rm adm}\twoheadrightarrow Y$, establish a four-level hierarchy for avoiding high-dimensional computation (**L1**: upper-level decisions and predictions do not read full physical states; **L2**: online decisions avoid full optimization; **L3**, split into **L3a** avoiding full nonlinear optimal sampling during construction and **L3b** additionally avoiding all $n\times n$ matrix factorizations; and **L4**: construction, decision, local realization, and certification all natively closed-form low-dimensional), enforce a cross-domain **unified quantifier table** separating what each domain preserves, and distill **four basic principles**: (1) ambiguity elimination and state sufficiency; (2) task-rank decoupling without edge pruning; (3) oracle-free independent certification with asymmetric event-triggered fallback; and (4) cross-horizon closure and irreversible-bifurcation guarding. We prove and cross-validate these principles across five progressive dimensions:

1. **Discrete exact scheduling single-system prototype (L3b foundational theorem, §4)**: On $N$ identical machines of capacity 6 serving requests of sizes $\{2,6\}$, we design a 1-D state projection $S_{t+1}=S_t-a_t$ and predicate $a_t\le S_t$ directly from task conservation laws; a local *fill-first* Limitator enforces the invariant $F=\lfloor S/3\rfloor$, making this 1-D projection strictly task-equivalent (collapsing equivalence classes from $(N+1)^2$ to the theoretical minimum $3N+1$; at $N=6$, accepting **1,871/1,871** feasible sequences vs. **1,361** failures for a load-balancing baseline). Adding size-4 requests yields an irreducible online counterexample on $N=2$ machines (worst-case randomized success $\le 1/2$).
2. **L2 decoupling and L3/L4 direct construction on 1,024-DOF full-nonlinear coupled graphs (§5–6)**: Across $n\in\{32,\dots,1024\}$ under constant-nonlinearity scaling $\gamma(n)=200\cdot(n/32)$ (maintaining a constant 24%–32% quartic budget share) and four equal-sparsity topologies of escalating treewidth (`chain`, `paired_ring`, `grid_2d`, `expander_d3`), we restrict the scalar rank bound $1+2\lceil 1/\varepsilon\rceil$ explicitly to $d=1$ ports and prove a **Vandermonde separation theorem**: fixed linear span rank degenerates to full dimension $n$ at $\varepsilon=0$, whereas the exact optimal set forms a **1-D native nonlinear Cardano manifold** achieving $10^{-12}$ KKT accuracy in `0.05–0.10 ms` at $n=16\dots 1024$ (strict **L4**). On general non-banded strong-coupling graphs, Stages 7 and 9 (L2) demonstrate that 3-regular expander graphs (`expander_d3`, $n=1024$) inflate SuperLU fill-in to **79.1×** while 1%-certified action rank stays **3–5**. Stage 10 enforces a strict **zero-full-nonlinear-solve construction ban** (Methods A/B/C/D under a five-part lifecycle ledger): the factorization-free 6-D dual unrolling operator `D_dual_unroll` (strict **L3b**, `0.0 ms` construction, 0 matrix factorizations) certifies **231/231** sampled static-envelope points within $\le 1\%$ (`0.00120` max excess on `n=1024 expander_d3`, **3.8×** tighter than 35-solve / `895.6 ms` L2 sampling). Its online architecture `D_l3_online` achieves **0 / 3,600 full nonlinear solves** across all 9 `(n, topo)` trajectories (independently confirmed via exception-raising interception of `optimum`/`splu`: **3,470 reuses + 130 unrolls + 0 full solves**), cutting `n=1024 expander_d3` total runtime to `165.5 ms` and slashing **`p99` tail latency from `19.61 ms` (L2) and `138.05 ms` (SPLU) down to `1.05 ms`** (**18.7× / 131.3×** reduction). On 98%-load 5-D random switching (zero cache, 192 requests), `D_dual_unroll` certifies **48/48** on `n=1024 expander_d3` in `1.58 ms` mean (`1.66 ms` max, **99.8× faster than SPLU**, **22.9× faster than PCG**). A weak-grounding sweep ($d_0: 1.0\to 0.005$) exposes two distinct conditioning failure modes of pure diagonal L3 unrolling.
3. **Multi-step irreversible topological bifurcation and a-posteriori $\rho_k$ recursive drift audit (§7.1–7.3)**: On full-link 3-circle barrier closed loops, we map a 64-DOF full-nonlinear four-regime phase diagram ($P_0^{\rm nl}=0.4053\to P_1^{\rm nl}=0.5529\to P_2^{\rm nl}=1.3994$), a sharp dynamic escalation deadline $t_{\rm dead}\approx 4.5\text{ s}\ll T_{\rm close}=14.0\text{ s}$, and 3-branch 1-bit covering ($m^*=2<3$). Auditing the local sensitivity factor $\rho_k$ a-posteriori along reference trajectories detects $\rho_k>1$ during Phase 2 contact switching at `amp=0.72` (peak **`1.2616`**, Phase 2 mean **`1.0008`**), establishing the exact recursive drift bound $\bar D_{k+1}=\rho_k\bar D_k+\Delta t\,r_n\sqrt{\mathrm{gap}_k/d_0}$ (covering 9/9 trajectories through completion or abort, with 7/9 closed-loop passes) and clarifying that the naive cumulative sum $D_{\rm naive}$ is an online proxy (which drives a causal adaptive tolerance rule passing 30/30 knife-edge runs while cutting Phase 1 drift from `0.00805` to `0.00118 rad` vs. `fixed_0.01`, and accelerating `n=512 expander_d3` loops **7.6×–16.2×**).
4. **Tiny neural world models, closed-loop policies, and non-convex training transfer (L1/L2, §7.4)**: With 1.1k–1.5k parameter networks, passive hand-only mini-JEPA deadlocks at a **64%** Myhill–Nerode ambiguity wall even after 5.3× more training data, whereas a native 2-D Limitator port (**L1**) cuts continuous cost-prediction MAE **3×–12×**; on 64-DOF closed-loop control (3 seeds, 18 unseen trajectories), post-hoc linear filtering (`Filter-64`) explodes quartic budget to **152.92** (75.1% violation, **0/18**), while canonical-nullspace pure-ML inference reaches **10/18** (0% budget violation, `0.054 ms/step`), and adding a 70 µs dual certificate + 1 counterexample round achieves **18/18** (**0.5%** full fallback, **L2**). On a 2,980-parameter MLP under distribution shift, L2 certified 12-D dynamic updates avoid static low-rank's **34×** collapse while reproducing isotropic-noise cache collapse under small mini-batch SGD (`40% → 3.3% → 0%`).
5. **Multi-system discrete compositional theorems, module replacement, and exact bull-graph online coloring (Stage 11, §9)**: In same-index synchronous multi-cluster scheduling, we prove: (a) lossless zero-spare composition from empty state ($N\ge 2$) exists **if and only if the synchronous family is laminar** (otherwise any crossing pair induces a three-suffix bull obstruction with randomized success $\le 2/3$, and initializing interaction state from arbitrary unaligned $k$-free clusters requires at least $\lceil\log_2\binom Nk\rceil$ one-way bits); (b) the **Module Replacement Theorem**: every virtual node in an *arbitrary* crossing upper graph may be replaced by an arbitrary-size laminar sub-module via single-scalar upload $M_D$ and deferred label binding while **exactly preserving offline feasibility and minimum uniform spare capacity $s_{\min}$** (verified over 93,829 joint states and 1,032,119 requests; 64 clusters in 3 modules escalate only **8.04%** of accepted requests); and (c) for two crossing tasks on three modules (Milans & Wigal's $^{[18]}$ open bull-graph online token coloring problem), the exact integer palette **$f(w,B)=w+\lfloor(w+4)/6\rfloor$ (limiting ratio $7/6$)** and a complete 6-counter iff winning-state characterization for $s\ge 1, w\le 6s+1$, independently audited via a raw 5-vertex C++17 solver across **58,977,232 in-scope states (0 errors)** and **39 unbounded-integer SMT checks** in both `cvc5 1.5.0` and `Z3 5.5.0`.

We delineate six explicit negative boundaries with a five-part lifecycle ledger (§8) and carefully separate proven discrete compositional theorems from open long-term problems including release/reclamation, multi-crossing centers, and continuous cross-subsystem fiber neutralization (§9.3–9.4).

**Keywords**: Limitator, task-equivalent low-dimensional projection, direct low-dimensional design, constrained quotient map, L1–L4 hierarchy, factorization-free dual unrolling, non-banded coupling graphs, Module Replacement Theorem, online token coloring of the bull graph.

---

## 1. Introduction: Why High-Dimensional Physical Spaces Need Not Be Necessary Decision Spaces

Consider two identical machines of capacity 6 each, after two small jobs of size 2 have already arrived. Placed separately, the remaining capacity vector is $(4,4)$; placed together on one machine, it is $(2,6)$. If an upper-level scheduler reads only total free capacity, both configurations report 8—yet an incoming whole-machine job of size 6 succeeds only in the second state.

Faced with this decision ambiguity, the conventional paradigm takes the full physical state space as given and follows the sequence **augment observations → construct high-dimensional representation → apply post-hoc dimensionality reduction**: report the count of empty machines as well, or in more complex domains train an encoder compressing full physical states into latent variables. Yet a fundamentally different constructive path exists: start from the task law itself, **directly design** the minimal 1-D projection we want the upper layer to operate on (track only total free capacity $S$, evolve via $S_{t+1}=S_t-a_t$, decide via $a_t\le S_t$), and then enforce a single local behavioral constraint (fill partially occupied machines first) so that $(4,4)$ never arises—thereby guaranteeing that the directly designed 1-D projection is strictly task-equivalent.

These two paths differ not as "passive reduction" versus "slightly better reduction," but by a **fundamental inversion of starting point, causal direction, and computational prerequisites**:

| Comparison Axis | Paradigm I: Passive Reduction / Latent Compression | Paradigm II: Active Compressibility (Transitional, L2) | **Paradigm III: Limitator Direct Projection Design (L3/L4)** |
| :--- | :--- | :--- | :--- |
| **Starting point** | Given full high-dimensional physical space $X$ | Given full space + lower-level constraints | **Task requirements and necessary task laws** |
| **Primary object** | Post-hoc low-dim approximation of $X$ | Low-rank subspace of constrained $X$ | **Directly designed task-equivalent projection $Y$** |
| **Role of high-dim space** | Necessary input for construction & search | Necessary intermediary for sampling/fallback | **Objective physical reference, not a decision prerequisite** |
| **Role of low-dim space** | Derived compressed output | Extracted approximate interface | **Design starting point & native decision space** |
| **Role of constraints** | External safety fence or post-hoc filter | Lower effective rank of optimal set | **Establish & maintain task equivalence between $Y$ and $X_{\rm adm}$** |
| **Core objective** | Improve efficiency of solving given high-dim tasks | Cut online high-frequency solve complexity | **Reduce the necessity of high-dim construction/search itself** |
| **Long-term trajectory** | Stronger encoders & numerical ROMs | Faster high-dim fallbacks & adaptive bases | **Physical realization invariance & direct spatiotemporal composition** |

This establishes our central thesis: **high-dimensional physical realization with low-dimensional native decision-making**. Reduced dimension, fewer communication bits, lower sample complexity, and wall-clock speedups are natural downstream benefits where the mechanism applies, not its definition. Treating a Limitator merely as "another dimensionality reduction technique" misses its core: **we do not survey an entire high-dimensional mountain first and then print a compressed contour map; we design the low-dimensional projection directly from the traversal task and constrain the physical realization to remain on the admissible manifold where that projection closes faithfully.**

### Theoretical Spine: Four Basic Principles and Full-Project Evidence Map

Beneath this thesis, four structural principles recur across all four orthogonal experimental domains in this monograph (discrete scheduling—spanning single-system and multi-system composition—1,024-DOF non-banded nonlinear control, multi-step irreversible topological bifurcation, and tiny neural models/non-convex training). We deliberately call them *basic principles* rather than unconditional universal laws; every principle carries explicit mathematical hypotheses and falsification boundaries:

| Basic Principle | Role in Direct Projection Design | Core Mathematical Conditions & Counterexample Boundaries | Primary Evidence & Level |
| :--- | :--- | :--- | :--- |
| **Principle 1: Ambiguity Elimination & State Sufficiency** | **Establish the projection**: actively constrain reachable physical states to collapse Myhill–Nerode suffix ambiguity | Depends on task-family structure; adding size-4 jobs (§4.3) or unobservable uncontrollable state triggers irreducible obstructions | Discrete 1-D exact projection (§4, **L3b**); active bifurcation prep +36.4% (§7.1); mini-JEPA 64% wall vs. 2-D port MAE cut 3×–12× (§7.4, **L1**) |
| **Principle 2: Task-Rank Decoupling Without Edge Pruning** | **Fix dimension**: under strong nonlinear coupling, edge pruning, frozen quadratic bases, and post-hoc linear filters fail; retaining full coupling under $\varepsilon>0$ (or nonlinear dual coordinates) decouples decision dimension from $n$ and spatial treewidth $w$ | Fixed linear span rank degenerates to $n$ at $\varepsilon=0$ (Theorem 2), yet intrinsic nonlinear dimension can stay 1 (Vandermonde Cardano **L4**); non-uniform expanders require nonlinear L3 unrolling rather than flat linear L3 | Propositions 3–4 & Theorem 2 (§5.2); expander 79.1× fill-in vs. rank 4–5 (§6.1, **L2**); `D_dual_unroll` 6-D factorization-free 0 full solves (§6.2, **L3b**); `Filter-64` budget 152.9 & static low-rank 34× collapse (§7.4) |
| **Principle 3: Oracle-Free Independent Certification & Asymmetric Fallback** | **Guard equivalence**: pair low-dim execution with cheap residual certification; insufficiency triggers explicit fallback/escalation, never silent rejection | Requires well-conditioned local preconditioning ($\kappa(D^{-1}H)\lesssim 60$) and bounded strong convexity $2d_0$; weak grounding (§6.2 Exp 2C) and isotropic mini-batch SGD noise (§7.4) define sharp failure boundaries | $2d_0 I$-dual certificate (§5.3); `D_l3_online` 0/3,600 full solves, p99 cut 18.7×–131×, 98% switching breakthrough (§6.2, **L3b**); 64-D tiny policy 70 µs cert 18/18 (§7.4, **L2**) |
| **Principle 4: Cross-Horizon Closure & Irreversible-Bifurcation Guarding** | **Protect the future**: single-step closure does not guarantee multi-step equivalence; instantaneous tolerance $\varepsilon_k$ must couple to future margin, dynamic deadline $t_{\rm dead}$, and recursive drift bound $\bar D_k$ | When contact switching causes $\rho_k>1$ (measured peak 1.2616), naive cumulative sum $D_{\rm naive}$ is no longer a strict upper bound and serves only as a contraction-regime proxy | Dynamic $t_{\rm dead}\approx 4.5\text{ s}$, 3-branch 1-bit cover (§7.1, §7.3); `fixed_0.05` critical failure & a-posteriori $\rho_k$ audit (§7.2) |

The remainder of the monograph proceeds from related work and positioning (§2), formal definitions and L1–L4 (§3), the discrete SAC single-system prototype (§4), continuous nonlinear theory and mathematical refinements (§5), continuous high-DOF L2 decoupling and L3/L4 direct construction (§6), multi-step bifurcation, $\rho_k$ auditing, and lightweight neural prototypes (§7), six negative boundaries and lifecycle ledger (§8), to Stage 11 discrete compositional theorems, the Module Replacement Theorem, the exact bull-graph bound, and the physical realization-invariance & spatiotemporal agenda (§9), closing with conclusions (§10) and full reproducibility appendix.

---

## 2. Related Work and Academic Positioning

Defining a Limitator as "task-oriented, constraint-based direct design and closed-loop maintenance of task-equivalent low-dimensional projections" requires drawing crisp boundaries against six closely related classical research programs so no existing concept is merely relabeled.

### 2.1 Precise Positioning Against Six Related Programs

| Related Program & Key References | Core Approach & Achievements | Essential Distinction of Limitator & New Boundaries Here |
| :--- | :--- | :--- |
| **Approximate bisimulation & symbolic abstraction** (Girard & Pappas $^{[2]}$; Tabuada $^{[14]}$) | Given fixed high-dim dynamics $F$, construct a finite or low-dim abstraction $G$ with bounded output error | Reverses the design arrow: instead of passively abstracting fixed $F$ (often hit by the curse of dimensionality), Limitator specifies low-dim $Y$ from task laws and shapes constraints so closure holds where none existed |
| **Supervisory control, compositional synthesis & history determinism** (Ramadge & Wonham $^{[6]}$; Kuperberg & Majumdar $^{[7]}$; Mohajerani, Malik & Fabian $^{[17]}$) | Disable controllable events to enforce specifications; compositional synthesis uses modular abstraction and synthesis equivalence to avoid building full global products $^{[17]}$ | Compositional supervisory control avoids full product automata $^{[17]}$ but does not target continuous nonlinear optimization or exact quantitative spare-capacity invariance; Limitator unifies quantitative task-equivalent projections, direct local realization maps, exact spare-capacity formulas (§9), and online continuous dual certification |
| **Online token coloring, incremental frequency allocation & multicoloring** (Milans & Wigal $^{[18]}$; Chrobak, Jeż & Sgall $^{[19]}$; Christ, Favrholdt & Larsen $^{[20]}$) | Studies irrevocable online coloring on fixed host graphs or bipartite/hex graphs with advice; Milans & Wigal characterized forbidden subgraphs for online-perfect hosts (including the bull graph) and bounded $f(w,B)$ | Left the asymptotics of the bull graph open and did not establish spare-capacity invariance under modular expansion; §9 (Stage 11) closes the exact integer palette $f(w,B)$ and iff winning-state characterization and embeds them inside the Module Replacement Theorem |
| **Assume–guarantee contracts** (Benveniste et al. $^{[15]}$) | Design-time interface contracts for compositional verification | Primarily offline specification checking; Limitator emphasizes **runtime oracle-free dual residual certification plus dynamic boundary escalation/fallback** (handling §7.2 critical drift and §6.2 weak-grounding breakdown) across continuous optimization and neural control |
| **Virtual constraints / HZD / convex safety layers** (Grizzle & Chevallereau $^{[1]}$; RAYEN $^{[12]}$; differentiable CBF $^{[13]}$) | Induce low-dim zero dynamics via feedback constraints or project neural outputs onto hard convex sets | Typically focuses on single-system local stability or single-step output filtering; Limitator unifies state equivalence classes, nonlinear task-rank decoupling, multi-step escalation bits, and full-lifecycle cost—and falsifies post-hoc linear filtering under quartic coupling (§7.4) |
| **Heavy-traffic collapse, skill abstraction & latent world models (JEPA)** (Stolyar $^{[3]}$; Ahmetoglu et al. $^{[4]}$; Achterhold et al. $^{[5]}$; LeCun $^{[16]}$) | Exploits asymptotic queuing collapse or passively learns latent world models/skills from high-dim observations | Heavy-traffic collapse is asymptotic rather than exact finite-size design; passive JEPA encoding leaves physical behavior unconstrained and hits Myhill–Nerode ambiguity walls (64% deadlock in §7.4). Limitator co-designs physical constraints so native low-dim ports are directly identifiable and physically realizable |

**Asymmetric dual-gate positioning of JEPA minimum compatibility energy**: When coupling a Limitator with a latent world model, JEPA's minimum compatibility energy $E_{\rm JEPA}^*(s_x,a,s_y)=\min_z D(\mathrm{Pred}(s_x,a,z),s_y)+R(z)$ lacks physical conservation laws and convex dual lower bounds, and therefore **must never serve as a hard acceptance or hard physical rejection criterion** (latent-state aliasing yields dangerous false-safes, while out-of-distribution valid actions may be wrongly blocked). While keeping physical acceptance gated strictly by hard certificates, $E_{\rm JEPA}^*$ fits naturally as an **asymmetric epistemic early-warning gate** (high energy only triggers conservative tolerance tightening $\varepsilon_k\downarrow$, temporary observation lift, or counterexample collection), and multi-modal low-energy splitting in $z$ can flag Myhill–Nerode bifurcation ambiguities awaiting active constraint elimination (see §8.2).

### 2.2 Explicit Boundary Regarding ATG and SAC

Initial conceptual intuition drew inspiration from Arithmetic Tensor Geometry (ATG) on tensor approximation and coupling bounds $^{[8]}$ and Synthetic Arithmetic Cohomology (SAC) on computing target invariants directly from compact data $^{[9]}$. We draw a strict boundary here: **every mathematical theorem in this monograph rests exclusively on explicitly stated combinatorics, convex analysis, linear algebra, and optimization hypotheses; no proof invokes arithmetic cohomology theorems, and no formal isomorphism between ATG/SAC and continuous control or scheduling is claimed.** References `[8]` and `[9]` are retained strictly as conceptual motivation notes (pending external archival citation verification before any traditional journal submission). Indeed, the Stage 2 and Stage 5 audit counterexamples in §5.1 explicitly show that discrete edge-pruning or local-block intuitions cannot be transferred blindly to strongly coupled continuous nonlinear systems.

---

## 3. Formal Framework: Task-Equivalent Projections, Limitators, and L1–L4

### 3.1 Core Definitions: Constrained Quotient/Fiber Projections and the Limitator

To avoid confusion with linear orthogonal projections acting on unconstrained ambient spaces ($P:X\to X,\,P^2=P$), we formalize our notion in the sense of geometric quotient maps and fiber projections.

**Definition 1 (Task specification and directly designed low-dimensional projection).** Given a task family $\mathcal{T}$ (finite or horizon-based task requests and success predicate $\mathcal{P}_{\mathcal{T}}$), let $(Y, Z, G_L, \mathcal{P}_Y)$ be a low-dimensional decision system **designed directly from task laws**, where $Y$ is the low-dimensional task base space, $Z(y)$ the admissible low-dimensional command set, $G_L: Y\times Z\to Y$ the low-dimensional task dynamics, and $\mathcal{P}_Y$ the low-dimensional feasibility predicate. Let the underlying physical realization have state space $X$, actuator space $U$, admissible disturbances $W$, and true dynamics $x_{t+1}=F(x_t,u_t,w_t)$.

**Definition 2 (Limitator mechanism and task-equivalent projection).** A **Limitator** for task family $\mathcal{T}$ consists of a behavioral constraint rule $L$ (defining an admissible physical state set $X_{\rm adm}\subseteq X$ and admissible action set $L(x,z)\subseteq U$), a local realization map $D_L(x,z)\in L(x,z)$, and an online certification/escalation gate $\mathcal{C}$ that together establish and maintain a **task-equivalent projection** $\pi: X_{\rm adm}\twoheadrightarrow Y$ between the constrained physical realization $X_{\rm adm}$ and the directly designed base space $Y$. Closed-loop execution proceeds via:

$$
y_t = \pi(x_t),\qquad z_t = \pi_{\rm pol}(y_t)\in Z(y_t),\qquad u_t = D_L(x_t, z_t)\in L(x_t, z_t),\qquad x_{t+1} = F(x_t, u_t, w_t). \tag{1}
$$

The mechanism must satisfy three structural conditions:
1. **Dynamic projection closure (exact or $\varepsilon$-certified)**: physical evolution closes onto the directly designed low-dimensional dynamics along $\pi$:
   $$
   \pi\big(F(x_t, D_L(x_t, z_t), w_t)\big) = G_L\big(\pi(x_t), z_t\big) \quad\big(\text{or } d\big(\pi(F(\cdot)),\,G_L(\pi(x_t),z_t)\big)\le \varepsilon_t\big); \tag{2}
   $$
2. **Task equivalence**: for every $x\in X_{\rm adm}$ and $y=\pi(x)$, the set of tasks deemed feasible by $(G_L,\mathcal{P}_Y)$ coincides with the set of tasks safely realizable by the constrained physical system (or incurs loss bounded by a certified tolerance $\Delta$ while preserving future recovery margin);
3. **Maintenance and boundary detection**: throughout evolution, task switching, and perturbations, $\mathcal{C}$ continuously certifies (2) and hard physical constraints; upon boundary exit, it explicitly triggers fallback, graceful degradation, or upward escalation—never silently emitting a false equivalence.

Three concepts must stay strictly separated: the **task-equivalent projection** $(Y,Z,G_L,\pi)$ encodes minimal task laws (while physical redundancy lives inside the fibers $\pi^{-1}(y)\cap X_{\rm adm}$); the **Limitator** $(L,D_L,\mathcal{C})$ shapes $X_{\rm adm}$ and guards closure (2); and **physical actuator realization** $u_t\in\mathbb{R}^n$ is an execution cost that must be accounted separately from **high-dimensional decision search/optimization**—having $n$ physical actuators does not imply that decision-making must occur in $\mathbb{R}^n$.

### 3.2 Four Strict Levels for Avoiding High-Dimensional Spaces (L1–L4)

To quantify honestly how far each theorem and experiment avoids constructing or optimizing over full high-dimensional spaces, we adopt a four-level scale and place every experiment in this monograph into its exact level:

| Level | Strict Definition | Verified Evidence in This Monograph | Residual High-Dimensional Dependency & Honest Boundary |
| :--- | :--- | :--- | :--- |
| **L1** | **Upper-level decisions and predictions do not read full high-dimensional states** | Stage 3/8 0/1-bit bifurcation protocols (§7.1–7.3); `Active-Limitator-JEPA` 2-D native port prediction (§7.4) | Lower-level realization or training data collection may still access full state |
| **L2** | **High-frequency online decisions avoid full optimization, but interface construction, basis initialization, or fallback still calls a full solver** | Stage 7/9 sampled low-rank interfaces `B_sampled` / `online_newton` (§6.1); 64-D nullspace tiny policy & 2,980-param MLP 12-D updates (§7.4) | Offline construction takes 33–40 full solves (`895.6 ms` on `n=1024 expander_d3`); online fallback locks p99 at `19.6–40.7 ms`; MLP still computes full gradients |
| **L3a** | **Construction and decisions avoid full nonlinear optimal samples**, but construction may still perform a few full-size sparse linear factorizations | Stage 10 `C_multiscale_lin` and `D_hybrid_nl` (§6.2) | `construct_C_multiscale` uses PCG only on `n>=1024 expander_d3` and calls sparse linear LU twice elsewhere |
| **L3b (Strict L3)** | **Zero full nonlinear optimizations and zero $n\times n$ matrix factorizations across construction and decisions**; lower layer retains $O(E)$ local parallel vector iterations and residual certification | **Discrete SAC single-system prototype (§4) and Stage 11 laminar/module-replacement/bull controllers (§9)**; Stage 10 `C_krylov_mf`, `D_dual_unroll`, and `D_l3_online` (independent intercepted replay confirms **0 / 3,600 full solves & 0 LU**, §6.2) | Continuous `D_dual_unroll` still executes $O(E)$ local parallel edge-vector iterations (logged separately in `exec_ms`; zero full solves $\neq$ zero $O(E)$ iterations), keeps a backup fallback branch in code, and is bounded by weak-grounding $\kappa(D^{-1}H)$ and $1/d_0$ certificate scaling |
| **L4** | **Construction, decision, local mapping, and certification are all natively low-dimensional** (closed-form coordinate map + 1-D scalar root-finding, with zero $n$-dim optimization or matrices) | **Stage 10 Vandermonde native 1-D Cardano nonlinear manifold (§5.2, §6.2)**—closed-form Cardano map + 6 1-D scalar Newton steps to $10^{-12}$ exact KKT | Achieving strict L4 on general non-separable strongly coupled graphs remains an open problem |

**Cross-Domain Unified Quantifier Table** (preventing conflation of incomparable capability guarantees across domains):

| Domain & Section | Strictly Preserved Capability Quantifier | Guarantee Mechanism | Explicit Mismatch / Open Scope |
| :--- | :--- | :--- | :--- |
| **Discrete single-cluster (§4)** | **All** finite legal suffix sequences (arbitrary arrival order) | Mathematical theorem (Theorem 1) + exhaustive enumeration | Monotone, no release/migration; breaks upon adding size 4 |
| **Discrete multi-cluster composition (§9)** | **All** legal suffix sequences under fixed same-index family (or all continuations within width promise) | Proofs of Theorems 3–6. The bull graph result also has 58,977,232 in-scope state comparisons and 39 SMT checks. | Monotone same-index model; cross-module leaf targeting, release, and multi-crossing centers remain open |
| **Continuous fixed-pose / 400-step smooth loop (§5–6)** | Single-step primal feasibility & $F\le C(v)+\varepsilon$ on sampled 1-D velocity envelopes / trajectories | Propositions 3–4 + $2d_0 I$-dual certificate + 3,600-step intercepted zero-full-solve replay | 231 static points & 192 switches are sampled benchmarks; does not prove arbitrary unseen disturbances never hit backup fallback |
| **Continuous two-phase bifurcation (§7.1–7.3)** | Full-link clearance & $F\le 1$ on specified 3-circle barrier and branch trajectories | Numerical phase diagram + causal adaptive tolerance + a-posteriori reference-trajectory $\rho_k$ audit | Thresholds depend on controller/grid; reference-free online causal $\rho_k$ bound and disturbance recovery time remain open |
| **Lightweight neural models & non-convex training (§7.4)** | 3-seed unseen trajectory safety or low shift-regime validation MSE | 70 µs physical dual gate / orthogonal gradient residual $\eta_t\le 0.12$ | Remains L1/L2; mini-batch SGD noise collapses cache; not a substitute for large-scale DL/RL benchmarks |

### 3.3 Task Equivalence Classes, Minimum Communication Bits, and Five-Part Lifecycle Ledger

In deterministic disturbance-free settings, let $R(x)$ denote the set of all finite future request sequences admitting at least one valid physical realization from $x$. By the Myhill–Nerode theorem $^{[10]}$, the number of distinct suffix equivalence classes $M(K)=|\{R(x):x\in K\}|$ on reachable set $K$ establishes a strict lower bound on lossless state representations ($\lceil\log_2 M(K)\rceil$ bits for fixed-length codes). Similarly, for a discrete future branch set $\mathcal{G}=\{g_1,\dots,g_B\}$ whose valid pre-closure preparation sets are $A_g$, define the minimum common-preparation cover number

$$
m^* = \min\Big\{m \;\Big|\; \exists\,\mathcal{G}_1,\dots,\mathcal{G}_m \text{ covering }\mathcal{G},\;\forall j,\;\bigcap_{g\in\mathcal{G}_j}A_g\ne\varnothing\Big\}.
$$

When $m^*=1$, the system achieves **0-bit autonomy**; otherwise the upper layer must supply at least $\lceil\log_2 m^*\rceil$ bits before the dynamic deadline $t_{\rm dead}$ (which can be strictly less than $\lceil\log_2 B\rceil$, §7.3).

To prevent hiding expensive offline construction or fallback tail spikes behind low-dimensional online averages, we enforce a **five-part full-lifecycle cost ledger**:

$$
\mathrm{Cost}_{\rm life} = \big(\underbrace{T_{\rm construct}}_{\text{interface build}},\;\underbrace{T_{\rm decide}}_{\text{low-dim decision}},\;\underbrace{T_{\rm exec}}_{\text{local realization}},\;\underbrace{T_{\rm cert}}_{\text{residual cert}},\;\underbrace{T_{\rm fallback}}_{\text{full fallback}}\big),\quad\text{reported alongside } N_{\rm full}\text{ and } \mathrm{p99}/\max. \tag{3}
$$

Any method claiming L3 must explicitly verify $N_{\rm full}=0$ during construction and execution and log $O(E)$ local realization time $T_{\rm exec}$ separately. Reported `p99` and `max` timings are empirical single-thread benchmark quantiles on the tested streams, not formal worst-case execution time (WCET) proofs.

---

## 4. Foundational Prototype Theorem: Direct Projection Design in Discrete Scheduling (L3b)

Discrete resource scheduling provides our cleanest **L3b foundational prototype**. Its deeper meaning is not "compressing $4^N$ states to one scalar," but demonstrating that **given an explicit task family, one can first design a 1-D task projection and transition law directly, and then use a purely local Limitator rule to make an $N$-machine physical system strictly task-equivalent to it—without ever enumerating $4^N$ physical states or $(N+1)^2$ unconstrained equivalence classes.**

### 4.1 Directly Designed 1-D Projection vs. Unconstrained Reference

Consider $N$ identical machines of capacity 6 (3 unit slots of size 2; physical states in $\{0,1,2,3\}^N$, size $4^N$). Jobs of sizes $\{2,6\}$ (1 slot or 3 slots) must be placed immediately on a single machine without splitting, migration, or release. The upper layer decides whether arbitrary future request sequences can be accepted.

**Direct 1-D projection design**: Directly from slot conservation, specify the 1-D base space $Y=\{0,1,\dots,3N\}$ (total free slots $S$), dynamics $G_L(S,a)=S-a$ ($a\in\{1,3\}$), and feasibility predicate $\mathcal{P}_Y(S,a)\equiv (a\le S)$. Without lower-level constraints, co-projected states such as $(4,4)$ and $(2,6)$ at $N=2$ share $S=4$ yet diverge on future size-6 jobs, breaking closure (2).

**Proposition 1 (Exact unconstrained equivalence classes, theoretical reference).** Under arbitrary legal placement, reachable physical states partition into exactly $(N+1)^2$ task equivalence classes, uniquely indexed by $(S,F)$ (total free slots $S$ and completely empty machines $F$).

*Proof.* A suffix with $a$ small jobs and $b$ large jobs is feasible iff $b\le F$ and $a+3b\le S$ (necessity is immediate; for sufficiency, assign $b$ empty machines to the large jobs and pack remaining slots with small jobs). Distinct $S$ are separated by repeated small jobs; distinct $F$ by repeated large jobs. For fixed $F=f$, $S$ attains every value in $\{3f,\dots,3f+2(N-f)\}$ via small jobs alone; summing gives $M_0=\sum_{f=0}^N [2(N-f)+1]=(N+1)^2$. $\square$

### 4.2 Prototype Theorem: Local Limitator Establishing Strict L3b Equivalence

Impose the purely local behavioral constraint $L_{\rm fill}$ (**fill-first**): when a small job arrives, place it in a partially occupied machine whenever one exists, opening an empty machine only if none exists; place large jobs on any empty machine.

**Theorem 1 (Discrete SAC Direct Low-Dimensional Projection Prototype, L3b).** Under the local Limitator $L_{\rm fill}$, $\pi(x)=\sum_i x_i=S$ forms an **exact closed task-equivalent projection** between $X_{\rm adm}$ and the directly designed 1-D system $(Y=\{0,\dots,3N\},\,G_L(S,a)=S-a,\,\mathcal{P}_Y\equiv(a\le S))$:
1. **Exact closure and losslessness**: $L_{\rm fill}$ maintains the invariant $F=\lfloor S/3\rfloor$ (at most one partially occupied machine at any time), making $F\ge 1 \iff S\ge 3$ and accepting 100% of all offline-feasible sequences online;
2. **Minimal dimension**: $X_{\rm adm}$ contains exactly $3N+1$ equivalence classes, the theoretical minimum preserving all feasible suffixes;
3. **Strict L3b construction**: the designer and upper layer maintain only scalar $S$, never enumerating $4^N$ physical states or $(N+1)^2$ unconstrained classes.

*Proof.* By induction on arrivals, $L_{\rm fill}$ keeps at most one machine with remainder $r\in\{1,2\}$, so $S=3F+r$ and $F=\lfloor S/3\rfloor$ holds identically. Thus $S\ge 3\iff F\ge 1$ and $S\ge 1\iff$ a non-full machine exists, closing $\pi(F(x,D_L(x,a)))=S-a=G_L(\pi(x),a)$ without losing any capacity-feasible suffix. Finally, $3N$ consecutive small jobs traverse $3N+1$ states separated by maximum remaining small jobs, proving minimality. $\square$

| Machines $N$ | Physical States $4^N$ | Unconstrained Classes $(N+1)^2$ | Direct 1-D Projection Classes $3N+1$ | Min Fixed-Length Bits |
|---:|---:|---:|---:|---:|
| 2 | 16 | 9 | 7 | $4\to 3$ |
| 6 | 4,096 | 49 | 19 | $6\to 5$ |
| 10 | $1.05\times 10^6$ | 121 | 31 | $7\to 5$ |
| 100 | $1.61\times 10^{60}$ | 10,201 | 301 | $14\to 9$ |

Independent enumeration (recursively computing feasible suffix pair sets without assuming $(S,F)$, [patch_stage1_2.py](../experiments/audit_patches/patch_stage1_2.py) · [stage1_scheduling.csv](../experiments/audit_patches/stage1_scheduling.csv)) confirms unconstrained class counts `4, 9, 16, 25, 36, 49, 64, 81` and constrained 1-D counts `4, 7, 10, 13, 16, 19, 22, 25` for $N=1\dots 8$. At $N=6$, across all **1,871** feasible ordered non-empty sequences of total load $\le 36$, $L_{\rm fill}$ accepts **1,871/1,871**, whereas a load-balancing (emptiest-machine-first) baseline fails **1,361/1,871**.

### 4.3 Irreducible Online Counterexample and Equivalence-Breaking Boundary

**Proposition 2 (Minimal task-family expansion breaks lossless equivalence).** On $N=2$ machines of capacity 6, expanding request sizes to $\{2,4,6\}$ makes lossless zero-spare online equivalence impossible; every randomized online strategy has worst-case success probability at most $1/2$.

*Proof.* Two offline-feasible sequences sharing prefix $(2,2)$—namely $(2,2,4,4)$ and $(2,2,6)$—require the prefix to end in $(4,4)$ and $(2,6)$, respectively. Even full state observability cannot resolve this online; placing together with probability $p$ caps success at $\min(p, 1-p)\le 1/2$. $\square$

Resolving this obstruction requires one of three structural upgrades—**1-bit lookahead**, **delayed commitment**, or **bounded migration cost**—all three of which reappear quantitatively in the continuous high-DOF arms of §§5–7.

---

## 5. Continuous Nonlinear Theory and Mathematical Refinements

In continuous high-dimensional nonlinear systems, the central question shifts from discrete state enumeration to: **when physical actuators have $n$ strongly coupled nonlinear degrees of freedom (up to $n=1,024$) on non-banded high-treewidth graphs, can we directly construct low-dimensional task projections and certify equivalence without falling back to full nonlinear optimization?**

### 5.1 Full-Nonlinear Graph-Coupled Arm Benchmark, Constant-Nonlinearity Scaling & Zero Edge Pruning

Consider a planar redundant serial manipulator of total length 4 and $n\in\{32,64,128,256,512,1024\}$ joints (redundancy enables internal nullspace motion under fixed end-effector height $^{[11]}$), with normalized joint velocity $x=\dot q/r_n$ ($r_n=0.2\sqrt{32/n}$). Let $y$ be the normalized vertical hand Jacobian row, $a=r_n J_x$ the horizontal velocity row, $N=r_n C$ the outward normal velocity matrix across all $n$ links against $m$ circular obstacles, and $R=[y;a;N]\in\mathbb{R}^{(m+2)\times n}$. The full nonlinear budget retains every coupling edge (zero edge pruning):

$$
F(x) = x^\top K(q)\,x + \frac{\gamma(n)}{4}\sum_{e\in E_q}(x_{u_e}-x_{v_e})^4, \tag{4}
$$

where positive-definite $K(q)$ sums grounding $d_0 x^\top x$ (standard $d_0=1$; §6.2 Exp 2C sweeps $d_0\in[0.005,1]$), neighbor smoothing $\frac{1}{2}\sum_{i=0}^{n-2}(x_i-x_{i+1})^2$, and $n/2$ pose-dependent quadratic cross-couplings $\sum_{e\in E_c}w_e(q)(x_{u_e}-x_{v_e})^2$ ($w_e=0.6+1.4\cos^2(\theta_{u_e}-\theta_{v_e})$), while the quartic term spans $n-1$ edges, ensuring global $2d_0$-strong convexity $\nabla^2 F(x)\succeq 2d_0 I$. Optimal budget and feasible speed interval are $C(v)=\min\{F(x):yx=0,\,ax=v,\,Nx\ge b\}$ and $I=\{v:C(v)\le 1\}$.

**Constant-nonlinearity scaling (eliminating implicit pseudo-linearization)**: Holding $\gamma=200$ constant causes total quartic energy to decay as $O(1/n)$ under $|x_i|=O(n^{-1/2})$ (dropping left-limit quartic share from 37.71% at $n=32$ to 3.71% at $n=1024$, [patch_gamma_scaling.py](../experiments/audit_patches/patch_gamma_scaling.py)). Scaling $\gamma(n)=200\cdot(n/32)$ keeps the quartic share genuinely strong at **23.8%–32.1%** across $n=32\dots 1024$.

**Why edge pruning and local block partitioning fail**: Stages 1–6 audits yield two decisive falsifications: (1) in Stage 2, recovering weak-edge weights via determinant square roots amplifies error 492–10,000×, and deleting mid-edges halves one-hot tensor weight at every $n$ while physical energy difference decays exponentially from 77.9% ($n=4$) to $2.38\times 10^{-12}$ ($n=64$, [stage2_edge_pruning.csv](../experiments/audit_patches/stage2_edge_pruning.csv)); (2) in Stage 5, even pairing long cross-couplings inside 4-joint zero-cross-block units on a 64-DOF paired-ring arm still yields **60.30/64** average boundary scope (never returning to the chain's 32.9, [stage5_partition_comparison.csv](../experiments/audit_patches/stage5_partition_comparison.csv)). Physical couplings must therefore be **retained intact (zero edge pruning)** while decoupling decision dimension via task projections.

### 5.2 Existence Upper Bounds, Linear Rank, and Nonlinear Manifold Dimension Separation

When quartic edges connect the arm and $y\mathbf{1}\ne 0$, raw joint rank is $r_{\rm raw}=n-1$. For tolerance $\varepsilon\ge 0$, define the minimum sufficient fixed linear action subspace rank $r_\varepsilon^{\rm lin}$:

$$
r_\varepsilon^{\rm lin} = \min_{S\subseteq\ker y}\dim S\quad\text{s.t.}\quad \forall v\in I,\;\exists x\in S:\; ax=v,\; Nx\ge b,\; F(x)\le\min(1,\,C(v)+\varepsilon).
$$

**Proposition 3 (Scalar-port reachability rank $\le 2$).** When the feasible action set is nonempty, compact, and convex, the scalar speed interval $I=[v_-,v_+]$ is covered by convex combinations of its two endpoint actions, so $r_1^{\rm lin}\le 2$. $\square$

**Proposition 4 (Dimension-independent existence bound for scalar ports — explicit $d=1$ scope).** For a **1-D scalar speed port ($d=1$)**, continuity and convexity of $C(v)\in[0,1]$ on $I$ allow partitioning outwards from $v_0=\arg\min C$ by cost increments $\varepsilon$ and taking nodal optimal actions, giving

$$
r_\varepsilon^{\rm lin}(d=1) \;\le\; \min\!\Big\{n-1,\; 1 + 2\lceil 1/\varepsilon\rceil\Big\}; \tag{5}
$$

if $\sigma_{\min}(R)\ge\sigma_0>0$ and $\|\nabla^2 F\|\le L$ on the feasible set, this sharpens to $1+\lceil W\sqrt{L}/(2\sigma_0\sqrt{\varepsilon})\rceil$ ($W=v_+-v_-$).

> **Scope & Level Caveat**: Proposition 4 (5) applies **strictly to scalar $d=1$ task ports** (general $d$-dimensional port bounds $k\le f(d,\varepsilon,\kappa)$ remain open due to simplex covering factors in $d$), and proves **L2 existence** via optimal nodal sampling rather than zero-full-solve construction; §§5.4 and 6.2 provide zero-full-solve **L3/L4 constructions**.

**Theorem 2 (Vandermonde Separation: Linear Span Rank vs. Intrinsic Nonlinear Manifold Dimension, L4).** Consider the separable strongly convex quartic model $F(x)=\sum_{i=1}^n (x_i^2+c_i x_i^4)$ ($c_i>0$ distinct) under $\sum_{i=1}^n x_i=v$:
1. **Strict linear subspace lower bounds**: (a) At $\varepsilon=0$, expanding $2x_i+4c_i x_i^3=\lambda$ yields $x_i(\lambda)=\sum_{k\ge 0}d_k c_i^k\lambda^{2k+1}$ ($d_k\ne 0$), whose first $n$ derivative vectors form a nonsingular Vandermonde matrix $[c_i^k]$, forcing **$r_0^{\rm lin}=n$** for any exact fixed linear subspace; (b) for any $\varepsilon>0$ and any rank-$k$ linear subspace $B$, $2$-strong convexity and $\nabla F(x^*)^\top(x-x^*)=\lambda\mathbf{1}^\top(x-x^*)=0$ imply $F(x)-F(x^*)\ge\|x-x^*\|_2^2\ge\|(I-P_B)x^*\|_2^2$, yielding the universal Eckart–Young average relative excess lower bound $\sum_{r>k}\sigma_r^2(X^*)/\sum_j F(x^*(v_j))$.
2. **Native 1-D nonlinear manifold (strict L4 construction)**: Although linear span rank diverges to $n$ as $\varepsilon\to 0$, the exact optimal set forms a **1-D native nonlinear manifold** $\mathcal{M}_1=\{x(\lambda):\lambda\in\mathbb{R}\}$ given coordinate-wise in closed form by Cardano's unique real root:
   $$
   x_i(\lambda) = \sqrt[3]{-\frac{q_i}{2}+\sqrt{\frac{q_i^2}{4}+\frac{p_i^3}{27}}} + \sqrt[3]{-\frac{q_i}{2}-\sqrt{\frac{q_i^2}{4}+\frac{p_i^3}{27}}},\quad p_i=\frac{1}{2c_i},\; q_i=-\frac{\lambda}{4c_i}. \tag{6}
   $$
   Solving for any $v$ requires only 1-D scalar Newton on $\sum_{i=1}^n x_i(\lambda)=v$ (closed-form derivative $\sum_i(2+12c_i x_i^2)^{-1}$)—**zero $n$-dim optimization, zero $n\times n$ matrices, constant decision dimension 1**. $\square$

Theorem 2 resolves a critical conceptual pitfall: the $\varepsilon=0$ Vandermonde obstruction rules out low-rank *linear* subspaces, yet simultaneously proves that nonlinear dual parameterizations can bypass linear span rank altogether and reach **L4**.

### 5.3 Oracle-Free Dual Certification, Interval Bounds, and Exact Recursive Drift Theorem

By global $2d_0$-strong convexity $\nabla^2 F\succeq 2d_0 I$, any candidate $x$ and valid multiplier $\lambda$ (free for equalities, nonnegative for inequalities) satisfy the Hessian-free dual lower bound:

$$
\ell(x,\lambda) = F(x) - \lambda^\top(Rx-t) - \frac{1}{4d_0}\|\nabla F(x)-R^\top\lambda\|_2^2 \;\le\; C(v). \tag{7}
$$

Maximizing $\ell(x,\lambda)$ solves only an $(m+2)$-dim Schur-complement NNLS (zero $n\times n$ factorization), powering our asymmetric three-branch gate: (1) primal feasible, $F(x)\le 1$, and $\mathrm{gap}=F(x)-\ell\le\varepsilon_k$ $\Rightarrow$ accept and execute; (2) $\ell>1$ $\Rightarrow$ full problem is also infeasible, escalate immediately; (3) otherwise $\Rightarrow$ **never silently reject**, immediately trigger basis refresh or fallback. Offline interval error and Eckart–Young necessary rank bounds follow:

$$
F(\tilde x(v)) - C(v) \;\le\; \max_{k\in\{i,j\}}(\tilde f_k-\ell_k)_+ + \frac{v_j-v_i}{4}(s_j-s_i)_+, \tag{8}
$$
$$
\sum_{j>r}\sigma_j(T)^2 \;\le\; \sum_{i=1}^s\Big(\sqrt{\min(\varepsilon,\,1-\ell_i)} + \sqrt{f_i-\ell_i}\Big)^2. \tag{9}
$$

**Proposition 5 (Exact recursive closed-loop drift bound vs. naive online proxy).** Let $\Phi_{\rm full}(q_k)=q_k+\Delta t\,r_n x^*(q_k)$ denote the exact full closed-loop step and $\Phi_{\rm sub}(q_k)=q_k+\Delta t\,r_n x_{\rm sub}(q_k)$ the certified low-dim step, with local directional sensitivity $\rho_k = \|\Phi_{\rm full}(q_k)-\Phi_{\rm full}(q_k^{\rm ref})\|_2 / \|q_k-q_k^{\rm ref}\|_2$. By the triangle inequality and $2d_0$-strong convexity $\|x_{\rm sub}(q_k)-x^*(q_k)\|_2\le\sqrt{\mathrm{gap}_k / d_0}$, true cumulative pose drift obeys the exact **recursive upper bound**:

$$
\|q_{k+1}-q_{k+1}^{\rm ref}\|_2 \;\le\; \bar D_{k+1},\qquad \bar D_{k+1} = \rho_k \bar D_k + \Delta t\,r_n\sqrt{\mathrm{gap}_k / d_0},\quad \bar D_0=0. \tag{10}
$$

Only when trajectories remain globally non-expansive ($\rho_k\le 1$) does the reference-free cumulative sum

$$
D_{\rm naive,k} = \sum_{j<k}\Delta t\,r_n\sqrt{\mathrm{gap}_j / d_0} \tag{11}
$$

constitute a strict upper bound; whenever active obstacle contact switches induce $\rho_k>1$ (measured peak `1.2616` in §7.2), **$D_{\rm naive}$ must be stated strictly as a contraction-regime online budget proxy**, whereas rigorous bounds rest on (10). $\square$

### 5.4 Direct Low-Dimensional Construction (L3) and Lightweight Subspace Newton Inner Solver

To break Stage 7/9's L2 dependence on full optimal sampling and full fallbacks, Stage 10 ([model10.py](../experiments/direct_construct/model10.py)) implements two strictly **zero-full-nonlinear-solve ($N_{\rm full}=0$)** direct construction families (Methods C and D) paired with Stage 9's lightweight subspace Newton inner solver (Gram orthogonalization + nullspace elimination + Lawson–Hanson LDP$\to$NNLS + `bincount` Hessian-free gradients, [model9.py](../experiments/solver_opt/model9.py)):

1. **Method C (Direct linear subspace construction, L3-linear, $N_{\rm full}=0$)**:
   * `C_multiscale_lin` ($k=10$, L3a): constructs a 10-D linear basis directly from a single linear resolvent $H(0)^{-1}M^\top$ on the origin quadratic Hessian $H(0)$ and task-constraint rows $M\in\mathbb{R}^{6\times n}$ plus multiscale nonlinear truncated responses;
   * `C_krylov_mf` ($k=25$, **strict L3b**, zero factorization): avoids factoring $H(0)$ entirely via QR on diagonally preconditioned matrix-free Krylov powers $\{D_0^{-1}M^\top,(D_0^{-1}H_0)D_0^{-1}M^\top,\dots\}$.
2. **Method D (Direct nonlinear dual/local unrolling manifold, L3-nonlinear, $N_{\rm full}=0$)**:
   * **`D_dual_unroll` (6-D native dual unrolling operator, `0.0 ms` build, strict L3b, zero $n\times n$ factorization)**: using pure local $O(E)$ `bincount` diagonal metric $D(x)=\mathrm{diag}(\nabla^2 F(x))$, solves only a dense **$6\times 6$ Schur-complement + Lawson–Hanson NNLS QP** in the 6-D task-constraint dual space:
     $$
     \min_{\Delta x}\;\nabla F(x)^\top\Delta x+\tfrac{1}{2}\Delta x^\top D(x)\Delta x\quad\text{s.t.}\; M(x+\Delta x)\;\square\; t \iff \Delta x = -D(x)^{-1}\big(\nabla F(x)-M^\top\lambda\big), \tag{12}
     $$
     with Armijo backtracking and periodic $2d_0 I$-dual certification (7). Decision search stays strictly 6-D ($T_{\rm decide}$), while local $O(E)$ node/edge updates are accounted explicitly in $T_{\rm exec}$ (honestly graded **L3b**).
   * **`D_hybrid_nl` (L3a)**: adds 4 local dual-unrolling refinement steps on top of `C_multiscale_lin`.
   * **`D_l3_online` (Full-lifecycle zero-full-solve online architecture, strict L3b)**: executes Stage 9's 4-D rolling cached subspace Newton whenever certified; at cold start or whenever the 1% dual certificate triggers a basis refresh, invokes `D_dual_unroll` to supply a newly certified direction—reserving the backup full solver strictly for cases where `D_dual_unroll` itself fails certification.

---

## 6. Continuous High-DOF Validation I: From L2 Decoupling (Stages 7/9) to L3/L4 Direct Construction (Stage 10)

All timings below use single-threaded BLAS; read-only verification logs are archived in [Stage 9 check.log](../experiments/solver_opt/check.log) and [Stage 10 check.log](../experiments/direct_construct/check.log).

### 6.1 Transitional L2 Validation: Constant-Nonlinearity Scaling & Treewidth–Action-Rank Decoupling (Stages 7/9)

![Figure 1: Stage 7 fixed-pose low-rank action interface, speed profiles, tolerance scaling, and online behavior](../docs/figures/stage7_active_overview.png)

**(1) 1,024-DOF fixed-pose low-rank synthesis under constant-nonlinearity scaling** ([gamma_control_stage7.csv](../experiments/audit_patches/gamma_control_stage7.csv), 4-obstacle `paired_ring`, $\gamma(n)=200\cdot(n/32)$):

| Joints $n$ | $\gamma(n)$ | Raw Rank $r_{\rm raw}$ | Left Quartic Share | Median Speed Width | 1%-Tol Rank $k$ | 0.1%-Tol Rank $k$ |
|---:|---:|---:|---:|---:|---|---|
| 32 | 200 | 31 | 32.1% | 0.2910 | `[4, 4, 4, 4]` | `[6, 6, 6, 6]` |
| 64 | 400 | 63 | 27.4% | 0.2998 | `[4, 4, 5, 4]` | `[6, 5, 6, 6]` |
| 256 | 1,600 | 255 | 24.3% | 0.3055 | `[4, 4, 5, 3]` | `[6, 5, 6, 6]` |
| 512 | 3,200 | 511 | 24.0% | 0.3062 | `[4, 4, 5, 3]` | `[6, 6, 6, 6]` |
| 1,024 | 6,400 | 1,023 | 23.8% | 0.3065 | `[4, 4, 5, 3]` | `[6, 6, 6, 6]` |

Even at $n=1,024$ with 23.8% quartic budget share, 1%-certified rank remains **3–5**; pure quadratic task bases violate 48/48 nonlinear limits, while certified low-rank interfaces agree 96/96 on 0.999/1.001 boundary challenges. Checking (9) across 36 interfaces rules out rank 2 on 17 cases and pins rank identically to 3 on 3 cases. Stage 6 audits also confirm rank-adaptive port planning (41/41 zero Cholesky failures, max error $2.75\times 10^{-12}$) and dual early-stop certification ($m=8$ infeasible median rounds cut $91\to 26$).

![Figure 2: Stages 1–6 audit and patch quantitative controls](../docs/figures/stage1_6_audit_summary.png)

**(2) Spatial treewidth fill-in vs. low action rank decoupling (Stage 9, L2)** ([nonbanded_rank.csv](../experiments/solver_opt/nonbanded_rank.csv) · [topology_trajectories.csv](../experiments/solver_opt/topology_trajectories.csv)): holding edge count $E\approx 2n$ and $\gamma(n)=200\cdot(n/32)$ fixed from `chain` ($w=1$) through `paired_ring` ($w=2$) and `grid_2d` ($w=\sqrt{n}$) to 3-regular `expander_d3` ($w=\Theta(n)$):

| $n$ | Coupling Topology | Treewidth $w$ | SuperLU Fill Ratio | Peak Quartic Share | 1%-Tol Rank $k$ (4 seeds) | $n=1024$ 400-Step Mean / p99 (Best L2 FB) | Speedup vs. SPLU / PCG |
|---:|---|---:|---:|---:|---|---|---|
| 512 | `chain` | 1 | 1.4× | 0.0% | `[3, 4, 4, 4]` | `0.382 / 0.82 ms` (`band` `0.283 ms` faster) | 1.6× / 13.2× |
| 512 | `paired_ring` | 2 | 1.6× | 27.4% | `[4, 4, 5, 3]` | `0.483 / 2.95 ms` (`splu` fb) | 3.9× / 33.4× |
| 512 | `grid_2d` | 16 | 8.6× | 15.9% | `[3, 3, 4, 3]` | `0.464 / 3.12 ms` (`splu` fb) | 7.9× / 27.5× |
| **512/1024** | **`expander_d3`** | **85 / ~170** | **35.3× / 79.1×** | **23.6%** | **`[4, 5, 5, 4]`** | **`1.079 / 23.10 ms`** (`pcg` fb, 96.8% reuse) | **103.8× / 16.0×** |

All 48/48 non-banded syntheses pass, decisively separating spatial graph treewidth $w$ (driving sparse elimination fill-in) from task-constraint port dimension (driving action rank 4–5). Yet three honest **L2 limitations** remain: (i) offline build on `n=1024 expander_d3` takes 35 full solves (`895.6 ms`); (ii) 13 online fallbacks dominate total runtime and pin p99 at `19.6–23.1 ms`; and (iii) 98% random switching with `cap=8` still hits `40.7 ms` worst-case latency. Stage 10 directly attacks these three bottlenecks via **L3 direct construction**.

![Figure 3: Stage 9 non-banded coupling-graph scaling, treewidth decoupling, mean vs. p99 tail latency, and Stage 8 closed-loop speedup](../docs/figures/stage9_solver_overview.png)

### 6.2 Four-Way Direct Low-Dimensional Construction, Zero-Full-Solve L3 Breakthrough & Weak-Grounding Boundary (Stage 10)

Enforcing the strict **zero-full-nonlinear-solve construction ban** ($N_{\rm full}^{\rm construct}=0$ for Methods C and D), we distinguish **L3a** (`C_multiscale_lin` / `D_hybrid_nl`, calling sparse linear LU twice except on `n>=1024 expander_d3`) from **strict L3b** (`C_krylov_mf` / `D_dual_unroll` / `D_l3_online`, zero full nonlinear solves and zero $n\times n$ factorizations), accounting every step under the five-part ledger (3) ([Stage 10 check.log](../experiments/direct_construct/check.log)). Reference benchmark-calibration calls (231 static envelope points contracted to 99.5% envelope width in Exp 1; 192 switching requests across 4 configs in Exp 2B) are strictly separated from online Method C/D calls.

![Figure 4: Stage 10 direct low-dimensional construction (L3/L4) static envelope, 400-step lifecycle, 98% switching, weak-grounding boundary, Vandermonde L4, and rho_k audit](../docs/figures/stage10_direct_overview.png)

**(1) Exp 1: Static-envelope A/B/C/D zero-fallback comparison** ([direct_fixed_envelope.csv](../experiments/direct_construct/direct_fixed_envelope.csv), $n\in\{64,256,512,1024\}\times 3$ topologies, 126 rows; all 84 C/D rows satisfy `construct_full_calls == 0` and `query_full_calls == 0`; $n=1024$ shown below):

| Topology ($n=1024$) | Method (Level) | Build Full Solves | Build Time (ms) | Per-Step Total (ms)<br>(Decide / Exec / Cert) | Feasible / 1%-Cert<br>(11 pts) | Max True Excess<br>`max_extra` | Max Cert Gap<br>`max_cert_gap` |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `paired_ring` | `A_full_splu` (A) | 0 (11 eval) | 0.0 | 2.18 | 11 / 11 | 0.00000 | 0.00000 |
| `paired_ring` | `B_sampled` $k=4$ (L2) | **35** | 92.9 | 0.28 (0.21/0.00/0.07) | 11 / 10 | 0.00351 | 0.01330 |
| `paired_ring` | `C_krylov_mf` $k=25$ (L3b-lin) | **0** | 1.0 | 0.50 (0.43/0.00/0.07) | **11 / 11** | **0.00022** | **0.00261** |
| `paired_ring` | **`D_dual_unroll`** $d=6$ (**L3b-nl**) | **0** | **0.0** | 0.94 (0.22/0.58/0.14) | **11 / 11** | 0.00522 | 0.00671 |
| `grid_2d` | `B_sampled` $k=3$ (L2) | **35** | 151.2 | 0.23 (0.16/0.00/0.07) | 11 / 10 | 0.00673 | 0.01062 |
| `grid_2d` | `C_multiscale_lin` $k=10$ (L3a-lin) | **0** | 2.1 | 0.36 (0.28/0.00/0.07) | 11 / 10 | 0.00826 | 0.07302 |
| `grid_2d` | **`D_dual_unroll`** $d=6$ (**L3b-nl**) | **0** | **0.0** | 0.80 (0.19/0.48/0.13) | **11 / 11** | **0.00116** | **0.00935** |
| `expander_d3` | `A_full_pcg` (SPLU ~162 ms) | 0 (11 eval) | 0.0 | 24.66 | 11 / 11 | 0.00000 | 0.00000 |
| `expander_d3` | `B_sampled` $k=4$ (L2) | **35** | **895.6** | 0.33 (0.26/0.00/0.07) | 11 / 10 | 0.00458 | 0.01439 |
| `expander_d3` | `C_multiscale_lin` $k=10$ (L3a-lin) | **0** | 6.6 | 0.42 (0.34/0.00/0.07) | 9 / 2 | 0.10934 | 2.13182 |
| `expander_d3` | `C_krylov_mf` $k=25$ (L3b-lin) | **0** | 1.0 | 0.51 (0.44/0.00/0.07) | 9 / 2 | 0.28019 | 5.30036 |
| `expander_d3` | `D_hybrid_nl` $k=10+4$ (L3a-nl) | **0** | 6.6 | 0.88 (0.46/0.35/0.07) | 11 / 6 | 0.00666 | 0.12001 |
| `expander_d3` | **`D_dual_unroll`** $d=6$ (**L3b-nl**) | **0** | **0.0** | **0.95 (0.22/0.58/0.15)** | **11 / 11** | **0.00120** | **0.00801** |

This cleanly separates linear vs. nonlinear L3 construction: factorization-free Krylov linear subspaces suffice on regular graphs (`paired_ring`, `grid_2d`), yet degrade to `0.11–0.28` excess on non-uniform strongly nonlinear `expander_d3`; meanwhile factorization-free 6-D dual unrolling `D_dual_unroll` (strict L3b) certifies **231/231** sampled points across all 21 configs within $\le 1\%$, achieving **3.8×** tighter worst-case excess than 35-solve L2 sampling (`0.00120` vs. `0.00458`) at **`0.0 ms` build cost**.

**(2) Exp 2A: 400-step online lifecycle five-part ledger & independent intercepted replay** ([direct_online_lifecycle.csv](../experiments/direct_construct/direct_online_lifecycle.csv) · [Independent Status Audit](../experiments/independent_audit/STATUS_AUDIT_EN.md)): across all 9 `(n, topo)` trajectories (3,600 steps), `D_l3_online` performs **0 / 3,600 full nonlinear solves**. An independent fresh-process monkey-patched replay forcing `GraphArm.optimum`, `model9.splu`, and `model10.splu` to raise exceptions confirmed **3,470 reuses + 130 dual unrolls + 0 full solves** (max cert gap `0.009984`, min clearance `0.000188`), while noting honestly that the code retains a backup fallback branch for unseen edge cases ($n=1024$ shown below):

| Topology ($n=1024$) | Method | Full Solves | L3 Unrolls | 4D Reuse | Build/SVD | Decide | Exec | Cert | Fallback | Total (ms) | Mean (ms) | **p99 (ms)** | Max (ms) | Drift (rad) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `paired_ring` | `B_online_sampled` (L2) | 14 | 0 | 96.5% | 41.0 | 61.8 | 0.6 | 29.6 | 27.6 | 174.6 | 0.436 | 2.60 | 3.07 | 0.0009 |
| `paired_ring` | **`D_l3_online` (L3b)** | **0** | 18 | 95.5% | 41.5 | 67.0 | 8.7 | 31.9 | **0.0** | **163.3** | **0.408** | **1.49** | **2.12** | 0.0019 |
| `grid_2d` | `C_direct_lin_online` | **0** | 0 | 99.8% | 51.8 | 79.4 | 0.9 | 29.5 | **0.0** | 180.3 | 0.451 | **0.53** | 2.64 | 0.0002 |
| `grid_2d` | **`D_l3_online` (L3b)** | **0** | 6 | 98.5% | 41.8 | 57.1 | 2.7 | 29.6 | **0.0** | **145.7** | **0.364** | 0.67 | **1.03** | 0.0011 |
| `expander_d3` | `A_full_splu` | 400 | 0 | 0.0% | 0.0 | 42,281.3 | 0.0 | 0.0 | 0.0 | 42,281.4 | 105.704 | 138.05 | 138.75 | 0.0000 |
| `expander_d3` | `A_full_pcg` | 400 | 0 | 0.0% | 0.0 | 6,058.4 | 0.0 | 0.0 | 0.0 | 6,058.5 | 15.146 | 24.91 | 26.05 | 0.0000 |
| `expander_d3` | `B_online_sampled` (L2) | 13 | 0 | 96.8% | 42.6 | 71.9 | 0.6 | 30.4 | 219.3 | 379.1 | 0.948 | 19.61 | 23.46 | 0.0010 |
| `expander_d3` | `C_direct_lin_online` | 141 | 0 | 64.5% | 1,013.8 | 149.0 | 1.1 | 41.3 | 2,982.7 | 4,208.0 | 10.520 | 33.16 | 35.16 | 0.0004 |
| **`expander_d3`** | **`D_l3_online` (L3b)** | **0** | **18** | **95.5%** | **41.9** | **70.7** | **7.0** | **31.6** | **0.0** | **165.5** | **0.414** | **1.05** | **1.55** | **0.0009** |

On `n=1024 expander_d3`, `D_l3_online` eliminates all 13 L2 fallbacks (57.8% of L2 runtime), lowering total runtime to **`165.5 ms`** (**255×** faster than SPLU, **36.6×** faster than PCG, **2.3×** faster than L2) and slashing **p99 latency 18.7× (`19.61 → 1.05 ms`, 131.3× vs. SPLU)** with only `7.0 ms` (4.2%) spent in local unrolling execution.

**(3) Exp 2B: 98%-load 5-D random switching — zero-cache L3 breakthrough** ([direct_switching_l3.csv](../experiments/direct_construct/direct_switching_l3.csv)):

| 98%-Load 5-D Switching (48 steps) | `A_full_splu` Mean / Max | `A_full_pcg` Mean / Max | `B_online_cap8` (L2) Mean / Max [Full] | **`D_dual_unroll_L3` (0 Cache / 0 Full)** Mean / Max [Full, Cert, max_extra] |
| :--- | :---: | :---: | :---: | :---: |
| `n=64 paired_ring` | 0.73 / 0.78 ms | 6.78 / 7.30 ms | 0.39 / 1.06 ms [7] | 1.02 / 1.32 ms [**0**, 100%, 0.00523] (low-DOF banded `splu` faster) |
| `n=512 expander_d3` | 16.86 / 17.19 ms | 20.42 / 21.11 ms | 5.69 / 17.41 ms [15] | **1.22 / 1.29 ms** [**0**, 100%, 0.00057] |
| **`n=1024 expander_d3`** | **157.21 / 159.59 ms** | **36.09 / 38.31 ms** | **13.93 / 40.65 ms [18]** | **1.58 / 1.66 ms** [**0**, **100%**, **0.00115**] (99.8× SPLU / 22.9× PCG / 24.5× L2 max) |

**(4) Exp 3A: Vandermonde L4 1-D Cardano manifold vs. linear span rank** ([vandermonde_l4.csv](../experiments/direct_construct/vandermonde_l4.csv), $c_i\in[1,200]$, $v\in[0,0.35n]$):

| Dimension $n$ | L4 1-D Cardano Manifold<br>Dim / Iters / KKT / Time | Universal Linear LB Rank (EY)<br>($\varepsilon=10^{-2}/10^{-4}/10^{-6}/10^{-10}$) | SVD Projection Rank<br>($10^{-2}/10^{-4}/10^{-6}/10^{-10}$) | Numerical Rank ($10^{-12}$) | Exact $\varepsilon=0$ Linear Rank |
| :---: | :---: | :---: | :---: | :---: | :---: |
| 16 | **1** / 6 / $6.93\times 10^{-14}$ / 0.050 ms | 1 / 2 / 3 / 6 | 3 / 5 / 7 / 10 | 16 | **16** |
| 64 | **1** / 6 / $8.53\times 10^{-14}$ / 0.048 ms | 1 / 2 / 3 / 6 | 3 / 5 / 6 / 10 | 18 | **64** |
| 256 | **1** / 6 / $3.55\times 10^{-13}$ / 0.059 ms | 1 / 2 / 3 / 6 | 3 / 5 / 6 / 10 | 18 | **256** |
| **1024** | **1** / 6 / **$1.48\times 10^{-12}$** / **0.100 ms** | **1 / 2 / 3 / 6** | **3 / 5 / 6 / 10** | **18** | **1024** |

**(5) Exp 2C: Honest failure boundary — weak-grounding conditioning sweep** ([direct_conditioning_boundary.csv](../experiments/direct_construct/direct_conditioning_boundary.csv), $n=256$, $F^*=0.85$, $d_0: 1.0\to 0.005$):

| Topology ($n=256$) | Grounding $d_0$ | $\kappa(D^{-1}H)$ | `D(20)` Excess | `D(20)` $2d_0 I$ Gap | `D` Passes 1% | `C_ms(10D)` Excess | `C_ms` Gap |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `paired_ring` | 1.000 / 0.300 / 0.100 | 25.2 / 77.0 / 193.5 | 0.00148 / 0.0739 / 0.5456 | 0.00184 / 0.1481 / 1.729 | **Yes** / No / No | 0.00186 / 0.00252 / 0.00401 | 0.020 / 0.113 / 0.399 |
| `paired_ring` | 0.020 / **0.005** | 1,161.9 / **4,604.5** | 2.385 / **3.337** | 34.42 / **205.19** | No / No | 0.0285 / **0.0390** | 11.41 / 78.82 |
| `expander_d3` | 1.000 / 0.300 / 0.100 | 17.3 / 57.2 / 173.5 | 0.00002 / 0.00075 / 0.00230 | 0.00008 / 0.00748 / 0.062 | **Yes / Yes** / No | 0.100 / 0.144 / 0.162 | 1.86 / 8.12 / 26.51 |
| `expander_d3` | 0.020 / **0.005** | 873.9 / **3,501.2** | 0.00371 / **0.00407** | 0.472 / **2.044** | No / No | 0.171 / 0.172 | 137.7 / 554.7 |

This exposes two distinct failure modes of pure diagonal L3 unrolling: (i) on `paired_ring`, weak grounding causes long-wave primal diffusion stall (`D_extra = 3.34` at $\kappa=4,604$, while global-resolvent `C_ms` stays at `0.039`); (ii) on `expander_d3`, spectral expansion keeps primal excess tiny (`0.00407` at $d_0=0.005$), yet the $1/(4d_0)$ term in (7) loosens the dual certificate gap to `2.044`. Certified diagonal L3 unrolling therefore requires both **well-conditioned local preconditioning ($\kappa(D^{-1}H)\lesssim 60$)** and **bounded grounding modulus $2d_0$**.

---

## 7. Continuous High-DOF Validation II: Multi-Step Bifurcation, $\rho_k$ Drift Audit & Lightweight Neural Prototypes

### 7.1 Full-Link Two-Phase Bifurcation Model, Four-Regime Phase Diagram & Dynamic Deadline

Starting from a neutral cosine pose $\theta_0(t)=\frac{\pi}{2}+A\cos(2\pi t)$ (nominal $A=0.65$), a 3-circle barrier (central radius 0.45, upper/lower radii 0.20) lies along $x=0$. In **Phase 1** ($t\in[0,14.0]$), the barrier has not yet risen; the hand holds $(0,y_H)$ while the arm repositions. At $t=14.0$, the barrier locks the workspace, requiring **all $n$ links** to clear all three circles and irreversibly splitting configuration space into left/right homotopy classes. In **Phase 2** ($t\in[14.0,17.0]$), branch $s\in\{-1,+1\}$ is revealed and the hand moves at constant height to $x=sP$ under full-link clearance and $F(x)\le 1$ ([model8.py](../experiments/bifurcation/model8.py)).

![Figure 5: Stage 8 64-DOF four-regime phase diagram, dynamic deadline, critical drift comparison, and cross-dimension scaling](../docs/figures/stage8_bifurcation_overview.png)

On 64-DOF full-nonlinear arms ($\gamma=400$, [thresholds_64.csv](../experiments/bifurcation/thresholds_64.csv)): minimal clearance (`x_target=0.58`, 0-bit) reaches $P_0^{\rm nl}=0.4053$; active wide preparation (`x_target=0.72`, 0-bit) boosts autonomy **+36.4%** to **$P_1^{\rm nl}=0.5529$**; early 1-bit side choice extends reach **2.53×** to **$P_2^{\rm nl}=1.3994$** (left $1.4026$). At $P=0.90\in(P_1^{\rm nl},P_2^{\rm nl}]$ ([deadline.csv](../experiments/bifurcation/deadline.csv)), **$t_{\rm ask}\le 4.5\text{ s}$ passes 10/10 while $t_{\rm ask}\ge 5.0\text{ s}$ fails 11/11** (irreversible failure 9 seconds before barrier closure), matching Stage 3's closed-form 4-link deadline $t_{\rm dead}=\frac{a}{v_{\rm obs}}-R\sqrt{v_{\rm obs}^{-2}+v_e^{-2}}-\tau$ (27/27 verified, [stage3_dynamic_deadline.csv](../experiments/audit_patches/stage3_dynamic_deadline.csv)).

### 7.2 Critical Drift Counterexample, Causal Adaptive Tolerance & Stage 10 A-Posteriori $\rho_k$ Audit

Across 5 initial poses ($A\in\{0.64..0.72\}$) $\times$ 6 tightness levels (including knife-edge $F_{2,{\rm full}}=0.985$, 30 runs total, [drift_sweep.csv](../experiments/bifurcation/drift_sweep.csv)), using the causal (oracle-free) adaptive tolerance rule

$$
\varepsilon_k = \operatorname{clip}\!\Big(\varepsilon_{\max}\cdot \min(m_{\rm gap},m_{\rm bud})^2\cdot\max\!\big(0,1-D_{{\rm naive},k}/D_{\rm cap}\big),\;\varepsilon_{\min},\;\varepsilon_{\max}\Big), \tag{13}
$$

`fixed_0.05` passes every single step in Phase 1 yet accumulates `0.020–0.021 rad` drift causing Phase 2 budget failure at $A=0.64, 0.72$ ($F_2=1.0220 / 1.1710$, 28/30). By contrast, `adaptive`, `fixed_0.01`, and `fixed_0.0005` all pass **30/30**, with `adaptive` trading modest reuse (`92.00%` vs. `95.67%` / `93.33%`) for substantially lower Phase 1 drift (`0.001184 rad` vs. `0.008046` / `0.001218 rad`) and minimal proxy drift budget (`0.01040 rad`). Twelve C-arch stress runs ([drift_carch_stress.csv](../experiments/bifurcation/drift_carch_stress.csv)) confirm drift signs are bidirectional (a greedy single-step reference is not multi-step globally optimal), forbidding any reliance on lucky drift direction.

**Stage 10 a-posteriori reference-trajectory $\rho_k$ audit** ([drift_rho_audit.csv](../experiments/direct_construct/drift_rho_audit.csv)): measuring $\rho_k=\|\Phi_{\rm full}(q_k)-\Phi_{\rm full}(q_k^{\rm ref})\|/\|q_k-q_k^{\rm ref}\|$ (recording `1.0` where denominator $<10^{-10}$) along knife-edge runs $A\in\{0.64,0.68,0.72\}$ compares the exact recursive bound $\bar D_{\rm rec}$ (10) against naive proxy $D_{\rm naive}$ (11):

| `amp` | Controller | Closed-Loop Pass | Phase 1 $\max\rho_k$ ($>1$ share) | Phase 2 $\bar\rho_k$ / **$\max\rho_k$** ($>1$ share) | End / Abort True Drift | Recursive Bound $\bar D_{\rm rec}$ | Naive Proxy $D_{\rm naive}$ | $\bar D_{\rm rec}$ Covers Drift |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 0.64 | `fixed_0.05` / `adaptive` | No / Yes | 1.0000 (0%) / 1.0000 (0%) | 0.9996 / 1.0000 · 0.9998 / 1.0000 | 0.02120 / 0.00184 | 0.10449 / 0.01184 | 0.15480 / 0.01400 | **Yes / Yes** |
| 0.68 | `fixed_0.05` / `adaptive` | Yes / Yes | 1.0000 (0%) / 1.0000 (0%) | 0.9991 / 1.0000 · 0.9992 / 1.0000 | 0.02855 / 0.00164 | 0.12365 / 0.01070 | 0.18343 / 0.01362 | **Yes / Yes** |
| **0.72** | `fixed_0.05` | No (step 103) | 1.0000 (0.0%) | 0.9990 / **1.0067** (1.9%) | 0.02057 | 0.10310 | 0.15730 | **Yes** |
| **0.72** | `fixed_0.01` | Yes | 1.0000 (0.0%) | 0.9991 / **1.0344** (2.5%) | 0.01044 | 0.06004 | 0.08254 | **Yes** |
| **0.72** | **`adaptive`** | Yes | 1.0000 (0.0%) | **1.0008** / **1.2616** (0.8%) | 0.00194 | 0.01257 | 0.01335 | **Yes** |

Three strict qualifications apply: (i) Phase 2 contact switching genuinely produces $\rho_k>1$ (peak **`1.2616`**, mean **`1.0008`** at `amp=0.72 adaptive`), proving $D_{\rm naive}$ cannot be claimed as a general upper bound; (ii) "9/9 covered" refers specifically to $\bar D_{\rm rec}\ge\|q-q^{\rm ref}\|$ through completion or abort (closed-loop task success is **7/9**); (iii) Phase 1's `1.0000` maximum reflects the tiny-denominator fallback `1.0` rather than a strict contraction proof, and reference-free causal bounds on $\rho_k$ remain open work.

### 7.3 Cross-Dimension Scaling, 3-Branch 1-Bit Covering & Non-Banded Closed-Loop Speedup

* **Cross-dimension invariance** ([scaling_n.csv](../experiments/bifurcation/scaling_n.csv)): across $n=32,64,128,256$ ($\gamma=200\dots 1600$), thresholds ($P_1\approx 0.55$, $P_2\approx 1.38..1.42$) and `adaptive` reuse (91.2%–94.5%) decouple from $n$ (12/12 pass).
* **3-branch 1-bit covering** ([three_branch_64.csv](../experiments/bifurcation/three_branch_64.csv)): `left_far`, `center_mild`, and `right_far` have empty triple intersection, yet $m^*=2$ preparation strategies (1 bit $< \lceil\log_2 3\rceil$) pass 100% at 93.8%–94.8% reuse.
* **Non-banded `expander_d3` closed-loop speedup** ([stage8_fast_compare.csv](../experiments/solver_opt/stage8_fast_compare.csv), 18/18 pass including 5/5 knife-edge): at `n=512 expander_d3`, lightweight subspace Newton + `pcg` fallback compresses full 400-step two-phase runs from `5,200–5,555 ms` (`splu`) / `3,944–4,335 ms` (`pcg`) down to **`320.2–735.6 ms`** (**7.6×–16.2× SPLU / 5.9×–12.3× PCG**).

### 7.4 Tiny Neural World Models, Closed-Loop Policies & Non-Convex Training Transfer (Honestly Graded L1 / L2)

To isolate our four principles without large-model capacity confounding, we run three lightweight neural pilots on the 64-DOF arm and a 2,980-parameter MLP ([expA_minijepa_and_policy.py](../experiments/small_model_pilot/expA_minijepa_and_policy.py) · [expB_certified_subspace_train.py](../experiments/small_model_pilot/expB_certified_subspace_train.py) · [check.log](../experiments/small_model_pilot/check.log)).

![Figure 6: Lightweight neural pilot — passive mini-JEPA ambiguity wall vs. native 2-D port, 64-DOF tiny policy 4-way loop, 2,980-param MLP dynamic low-rank training & noisy SGD boundary](../docs/figures/small_model_pilot_overview.png)

**(1) Passive latent encoding vs. native low-dim port prediction (L1, [expA1_minijepa_worldmodel.csv](../experiments/small_model_pilot/expA1_minijepa_worldmodel.csv))** over $P\sim U[0.35,1.65]$ (passive feasibility 45.0%, active 81.2%, 3 seeds):

| Samples $N$ | World Model & Input Dim (Params) | Balanced Accuracy (3 seeds) | False-Safe Rate | Peak Budget MAE ($F_2$) |
|---:|---|---:|---:|---:|
| 30 | `Passive-HandOnly-JEPA` (1D, 1,122 params) | 64.0% ± 1.3% | 44.6% | 0.4339 |
| 30 | `Passive-Full64-JEPA` (65D, 3,170 params) | 77.0% ± 4.3% | 22.6% | 0.3072 |
| **30** | **`Active-Limitator-JEPA` (2D native port, 1,154 params, L1)** | **86.2% ± 0.5%** | 25.0% | **0.0941 (3.3×–4.6× lower)** |
| 160 | `Passive-HandOnly-JEPA` (1D) | **64.1% ± 0.5% (wall)** | 31.6% | 0.4201 |
| 160 | `Passive-Full64-JEPA` (65D) | 97.2% ± 1.2% | 1.8% | 0.1094 |
| **160** | **`Active-Limitator-JEPA` (2D native port, L1)** | **95.9% ± 2.0%** | 6.9% | **0.0395 (2.8×–10.6× lower)** |

**(2) 64-DOF tiny policy predicting canonical nullspace coordinates (L2, [expA2_tiny_policy.csv](../experiments/small_model_pilot/expA2_tiny_policy.csv))** (8 demonstrations, hidden width 32, 3 seeds $\times$ 6 unseen trajectories = 18/method, sign-canonical Householder nullspace $x=B(w_p(v)+Nu)$):

| Policy Interface (Params) | Unseen Pass | Track Err | Min Clear | Peak $F$ | Budget Viol / Coll | Pure-ML / Fallback | Mean / p99 |
|---|---:|---:|---:|---:|---:|---:|---:|
| `Direct-64` (5,568 params) | **0 / 18** | 0.8681 | -0.0550 | 103.84 | 75.1% / 49.1% | 100% / 0% | 0.018 / 0.040 ms |
| `Filter-64` (5,568 params, post-hoc filter) | **0 / 18** | 0.0005 | +0.0002 | **152.92** | **75.1%** / 0.0% | 100% / 0% | 0.056 / 0.101 ms |
| `Static-Quad-4` (1,507 params) | 4 / 18 | 0.0002 | -0.0234 | 0.327 | 0.0% / 34.2% | 100% / 0% | 0.115 / 0.193 ms |
| `Limitator-Pure-ML` (0 solver) | 10 / 18 | 0.0002 | -0.0162 | **0.286** | **0.0%** / 18.5% | 100% / 0% | **0.054 / 0.088 ms** |
| **`Limitator-Cert`** (+70 µs cert) | **18 / 18** | 0.0002 | +0.0005 | **0.398** | **0.0% / 0.0%** | 27.9% / **0.5%** | 0.275 / 0.474 ms |
| **`Limitator-Cert-CE`** (+1 CE round) | **18 / 18** | 0.0002 | +0.0005 | **0.398** | **0.0% / 0.0%** | **33.8% (+21%)** / **0.5%** | **0.263 / 0.475 ms** |

Post-hoc linear filtering (`Filter-64`) removes collisions yet blows up quartic budget to **152.92** (75.1% violation), falsifying "post-hoc filtering substitutes for proactive low-dim interfaces"; `Limitator-Cert-CE` achieves 18/18 at 0.5% full fallback (**L2**, because basis $B$ and full-gradient certification still read 64-D state).

**(3) Dynamic 12-D certified updates on a 2,980-parameter MLP (L2, [expB1_subspace_train_summary.csv](../experiments/small_model_pilot/expB1_subspace_train_summary.csv) · [expB2_noisy_sgd_boundary.csv](../experiments/small_model_pilot/expB2_noisy_sgd_boundary.csv))**: under a Step-150 task distribution shift, certifying a 12-D dynamic subspace (248× reduction) via orthogonal gradient energy $\eta_t=\|(I-BB^\top)g_t\|_2^2/\|g_t\|_2^2\le 0.12$ avoids static low-rank's **34×** (`0.308`) and blind low-rank's **21×** (`0.192`) collapse, matching `Full-Adam` (`0.00862` vs. `0.00912` at 41.0% reuse). Honestly graded **L2**: full gradients $g_t$ are still computed, 12 directional forward passes cost more wall-clock time at 3k parameters (`385.7` vs. `129.2 ms`), and noisy mini-batch SGD lifts $\eta_t$ to 29%–49%, collapsing reuse `40.0% → 3.3% → 0.8% → 0.0%`.

---

## 8. Adversarial Falsification, Six Honest Negative Boundaries & Full-Lifecycle Ledger

### 8.1 Six Explicit Negative Boundaries and Counterexamples

1. **Minimal discrete task expansion breaks lossless equivalence (§4.3)**: adding size-4 jobs makes lossless zero-spare online scheduling impossible even on $N=2$ machines (randomized worst-case $\le 1/2$).
2. **Sharp boundaries of fixed linear subspaces (§5.2, §6.2)**: Vandermonde exact linear span rank is $n$; frozen quadratic bases violate 48/48 nonlinear limits; fixed linear L3 construction (`C_multiscale_lin` / `C_krylov_mf`) degrades to `0.11–0.28` on `expander_d3`; Stage 6 uniform 63-term tail $\ell_4\le\ell_2$ aggregation is 9.08× loose ([stage6_tail_aggregate.csv](../experiments/audit_patches/stage6_tail_aggregate.csv)).
3. **Dual-mechanism weak-grounding failure of pure diagonal L3 unrolling (§6.2 Exp 2C)**: for $d_0\le 0.1$ ($\kappa(D^{-1}H)\ge 170$), `paired_ring` stalls in primal diffusion (`3.34`) while `expander_d3` stays primal-accurate (`0.00407`) yet loses certification (`2.04`) due to $1/d_0$ certificate scaling.
4. **Trivial banded graphs and small problems need neither caching nor dual unrolling**: on tridiagonal `chain` ($w=1,n=1024$), `full_band` (`0.283 ms`) beats online caching (`0.382 ms`); on `n=64 paired_ring` 98% switching, `full_splu` (`0.73 ms`) beats `D_dual_unroll` (`1.02 ms`).
5. **Isotropic high-entropy excitation breaks L2 caches**: L2 caching (`cap=4`) drops to 14%–22% reuse on 98% random switching ([switching_timing.csv](../experiments/solver_opt/switching_timing.csv)) and 0%–3.3% under noisy mini-batch SGD (§7.4); while cacheless L3 `D_dual_unroll` overcomes control switching on well-conditioned convex graphs, variance reduction for stochastic non-convex gradients remains open.
6. **Uncrossed physical, learning, and hardware boundaries**: all continuous experiments are deterministic first-order kinematics with known fixed topology; second-order inertial dynamics, model-uncertainty robust certification, time-varying contact rewiring, C++/SIMD/GPU deployment, online RL exploration, and large-scale deep learning benchmarks remain future work.

### 8.2 Full-Lifecycle Summary Ledger ($n=1,024$) & Strict Three-Layer Separation of "Energy"

| Metric ($n=1,024$) | `chain` ($w=1$) | `paired_ring` ($w=2$) | `grid_2d` ($w=32$) | `expander_d3` ($w\approx 170$) | Dominant Factor |
| :--- | :---: | :---: | :---: | :---: | :--- |
| SuperLU fill-in ratio | 1.4× | 1.6× | 9.5× | **79.1×** | Spatial treewidth $w$ |
| 1%-tol rank $k$ / dual port dim $d$ | 3–4 / 6 | 3–5 / 6 | 3–4 / 6 | **4–5 / 6** | Task-constraint port dim $m+2$ |
| Multi-step bifurcation lookahead bits | — | 0 / 1 bit (3-branch: 1 bit) | — | 0 / 1 bit | Min prep cover number $m^*$ |
| **L2** 400-step mean / p99 [full] | 0.382* / 0.82 [6] | 0.436 / 2.60 [14] | 0.411 / 3.05 [6] | 0.948 / 19.61 [13] | Offline sampling + fallback tail latency |
| **L3b `D_l3_online`** 400-step mean / p99 [full] | — | **0.408 / 1.49 [0]** | **0.364 / 0.67 [0]** | **0.414 / 1.05 [0]** | 0 full solves; p99 down 18.7× vs. L2 |
| **L3b `D_dual_unroll`** 98% switch mean / max [full] | — | 1.44 / 1.83† [0] | — | **1.58 / 1.66 [0]** | Zero cache; 99.8× faster than SPLU at `n=1024` |

*Table notes*: *On tridiagonal `chain` ($n=1024$), specialized `full_band` (`0.283 ms`) is faster than online caching. †Measured at `n=512` for `paired_ring`.

**Three-layer separation of "energy"**: (i) **Physical mechanical energy** obeys conservation/dissipation laws and defines the hard safety floor; (ii) **Interface optimization/duality energy** ($F(x)$ and $2d_0 I$-dual gap) carries rigorous convex lower bounds governing action error and recursive drift (10); (iii) **Upper-level JEPA compatibility energy** ($E_{\rm JEPA}^*$) is an empirical representation residual with no physical conservation law—usable solely for asymmetric epistemic early warning and ambiguity detection, never replacing hard physical certificates.

---

## 9. Compositional Theorems, Exact Bull-Graph Bound & Physical Realization Invariance (Stage 11 & Long-Term Agenda)

> **Proofs and checks**  
> Sections 9.1–9.2 give four results for monotone same-index scheduling without releases. The [module replacement paper](module_replacement/limitator_module_replacement.tex) proves Theorems 3–5 of this monograph. Its [audit](module_replacement/PROOF_AUDIT_EN.md) describes finite tests of continuation feasibility, crossing obstructions and module replacement. The [bull graph paper](bull_token_coloring/bull_token_coloring.tex) proves Theorem 6.
>
> **For the bull graph alone**, the C++17 game solver checked the winning-state criterion on 58,977,232 in-scope states. Both cvc5 and Z3 checked the same 39 integer obligations. See the [audit summary](../experiments/composition/bull_review_20261228/AUDIT_SUMMARY_EN.md). The mathematical proofs establish the general results.
>
> Sections 9.3–9.4 discuss open questions about task release and reclamation, multiple crossings with a shared center, interfaces for requests targeting individual leaves, continuous composition and dynamic error propagation.

### 9.1 From Single Systems to Multi-System Composition: Same-Index Synchronous Model

While assume–guarantee contracts $^{[15]}$ and compositional supervisory synthesis $^{[17]}$ avoid global product automata via abstract interfaces, **local task equivalence does not automatically compose**: shared resource contention, synchronous cross-subsystem coupling, and hidden fiber states can invalidate locally sound projections upon composition.

Extending §4's 3-slot machines to $m$ clusters of labeled machines $1,\dots,N$, Stage 11 ([limitator_module_replacement.tex](module_replacement/limitator_module_replacement.tex) · [composition/check.log](../experiments/composition/check.log)) allows local 1-slot jobs $u_i$ and **same-index synchronous whole-machine jobs** $v_A$ ($A\in\mathcal H$, containing all singletons), requiring every cluster in $A$ to simultaneously consume the **same empty machine label** (monotone, no release/migration). Without the same-index constraint, clusters decouple trivially.

### 9.2 Four Discrete Compositional Theorems (Stage 11)

Let $S_i$ be remaining slots in cluster $i$, $F_i$ its empty machine labels, $I_C=\bigcap_{i\in C}F_i$, and $h_C=|I_C|$.

**Theorem 3 (Arbitrary-State Exact Suffix Quotient for Laminar Families).** For any laminar family $\mathcal H$ (every two sets are disjoint or nested) and any arbitrarily fragmented state $x$, $\pi(x)=((S_i)_i,(h_C)_{C\in\mathcal H})$ is the exact Myhill–Nerode suffix quotient ($\pi(x)=\pi(x')\iff R(x)=R(x')$), and offline feasibility, the cut inequalities below, and execution by an explicit *least-sharing* online rule are equivalent:

$$
r_i + 3\sum_{A\ni i} k_A \le S_i\quad(\forall i),\qquad \sum_{A\supseteq C} k_A \le h_C\quad(\forall C\in\mathcal H). \tag{14}
$$

Exhaustive offline-language verification across all 8 three-cluster laminar families ($N=2$) plus $m=2, N=3$ confirms **36,864 starting states, 225,536 transitions, and 51,932 cut checks** with 100% agreement ([residuals.csv](../experiments/composition/residuals.csv)).

**Theorem 4 (Lossless Zero-Spare Composition $\iff$ Laminarity, and Initialization Communication Lower Bound).** From empty clusters ($N\ge 2$), a zero-spare lossless online Limitator exists **iff $\mathcal H$ is laminar**:
1. *Sufficiency (active prefix alignment)*: maintaining ascending free lists and broadcasting the last label of the shortest list in $A$ enforces the exact invariant $h_C=\min_{i\in C}\lfloor S_i/3\rfloor$, eliminating all interaction counters and leaving exactly $(3N+1)^m$ equivalence classes.
2. *Necessity (crossing obstruction & communication separation)*: any crossing pair $A,B$ embeds $x\in A\setminus B, y\in A\cap B, z\in B\setminus A$; after $x^{N-1}z^{N-1}y^{N-2}$, the three offline-feasible suffixes $(v_A,v_B)$, $(y,v_A)$, $(y,v_B)$ cap any randomized online strategy at worst-case success $\le 2/3$ (228 crossing pairs verified, [crossings.csv](../experiments/composition/crossings.csv); for empty whole-machine starts, this aligns with Milans & Wigal's $^{[18]}$ Theorem 4 bull obstruction). Moreover, deciding a single joint request between two unaligned $k$-free clusters ($1\le k\le N/2$) requires at least **$\lceil\log_2\binom Nk\rceil$ one-way bits**, separating low state dimension from initialization communication cost.

**Theorem 5 (Module Replacement Theorem — Physical Realization Invariance & Replaceability).** Under *any* fixed upper-level crossing hypergraph, replacing each virtual node $D$ with an arbitrary-size laminar sub-module (whole-module participation in cross-module tasks) via single-scalar upload

$$
K_D = \max_{i\in D}\Big(\ell_i+\lceil r_i/3\rceil\Big),\qquad M_D = e_D + K_D, \tag{15}
$$

(escalating a virtual singleton request only when $K_D$ increments) and **deferred injective binding** from local root-prefix labels to actual upper-level labels **exactly preserves offline feasibility and lossless online realizability for every $s\ge 0$, leaving the minimum uniform spare capacity $s_{\min}$ strictly invariant**.

*Verification, realization invariance & sharp boundary*: Exhaustive breadth-first auditing at $N=2$ (online $P=3$, sizes $2+1+1$) matches offline label-set oracles across **93,829 joint states and 1,032,119 request checks** (486,776 accepted, 0 discrepancies); at $N=64$ on 64 clusters in 3 modules (16/16/32), only **1,072 / 13,333 accepted requests (8.04%)** escalate upward (91.96% absorbed locally, [blocks.csv](../experiments/composition/blocks.csv)). Inside any nested laminar realization, local load aggregates via $K_C = \ell_C^{\rm node} + \max_{C'\prec C} K_{C'}$ so arbitrarily complex laminar execution pools can be swapped underneath the same fixed task projection $Y$ without redesigning $Y$ or introducing extra intermediate decision layers (while Theorem 5 requires empty initial states, and leaf-level storage, local label binding, and cross-module label broadcast still scale with $|D|$ and $O(\log(N+s))$ bit-width, so leaf-independent upper-level state dimension does not imply leaf-independent total system storage or broadcast cost). Allowing external cross-module requests to target a single leaf breaks the scalar interface immediately (two-leaf states $(1,0)$ and $(0,1)$ share $M_D=1$ yet diverge at $N=1$). Full standalone paper: [limitator_module_replacement.tex](module_replacement/limitator_module_replacement.tex) · [Line-by-Line Proof Audit](module_replacement/PROOF_AUDIT_EN.md).

**Theorem 6 (Exact Three-Module Crossing Spare Bound & Online Token Coloring of the Bull Graph).** For two crossing tasks $A=\{L,C\}, B=\{C,R\}$ on three modules (Milans & Wigal's $^{[18]}$ online token coloring of the bull graph $B$, equivalently known-degree online multigraph edge coloring on a 5-edge tree), with width promise $w=N$ and palette $P=w+s$:
1. **Exact integer formula**: for every $w\ge 1$, $s_{\min}(w)=\lceil\lfloor w/2\rfloor/3\rceil=\lfloor(w+4)/6\rfloor$, i.e.,
   $$
   f(w, B) = w + \left\lfloor\frac{w+4}{6}\right\rfloor \qquad(\text{exact limiting ratio } 7/6), \tag{16}
   $$
   closing Milans & Wigal's $^{[18]}$ Corollary 9 bounds $\frac73\lfloor w/2\rfloor\le f(w,B)\le 3\lceil w/2\rceil$ (e.g., $w=64$: $f(64,B)=75$, $s_{\min}=11$; $w=65$: $f(65,B)=76$).
2. **Exact winning-state characterization & counter irreducibility**: for $s\ge 1, w\le 6s+1$, a partial coloring is winning **iff** $(i\ge p, j\ge q, u\ge h, t\ge g)$ (sharp: $w=8, s=1$ empty state is a false positive without the width bound; each of $i, j, t$ is irreplaceable in the 6-counter family). Combined with Theorem 5, arbitrary laminar sub-modules inherit the exact same $s_{\min}(w)$.
3. **Independent computational verification** ([Bull Audit Summary](../experiments/composition/bull_review_20261228/AUDIT_SUMMARY_EN.md)): a raw 5-vertex C++17 game solver ([game.cpp](../experiments/composition/bull_review_20261228/game.cpp)) audited 47 configs (`136,366,307` total states; **22 in-scope configs, `58,977,232` states, 0 false positives / 0 false negatives**), `cvc5 1.5.0` and `Z3 5.5.0` verified **39 unbounded-integer arithmetic obligations**, and direct implicit-interval / 8-bucket execution ran 120,000 steps up to $N=10^{12}$ at `4.8–7.0 µs/step` ([scale.csv](../experiments/composition/scale.csv)). Full standalone paper: [bull_token_coloring.tex](bull_token_coloring/bull_token_coloring.tex).

### 9.3 Progress Across the Eight Core Problems of Compositional Limitator Theory

| Theoretical Problem | Stage 11 Status (Monotone Same-Index Discrete Model) | Remaining Open Problems |
| :--- | :--- | :--- |
| **1. Local equivalence** | **Solved** (single-cluster 1-D Theorem 1; continuous L3b/L4 §§5–6) | Noisy / second-order robust equivalence |
| **2. Interface sufficiency** | **Solved** (laminar $h_C$ & bull-graph $i,j,t$ irreducibility) | Information-theoretic min-bit lower bounds over arbitrary encodings |
| **3. Compositional closure** | **Solved** (empty zero-spare closure $\iff$ laminarity, Theorem 4) | Non-monotone / departure closure criteria |
| **4. Compositional repair** | **Solved** (3-module 2-crossing exact $s_{\min}=\lfloor(w+4)/6\rfloor$, Theorem 6) | Multi-crossing shared centers & general hypergraphs |
| **5. Error propagation law** | Exact zero error in discrete; single-system a-posteriori $\rho_k$ bound (§5.3, §7.2) | **Strict small-gain / causal propagation bounds under spatial fiber leakage and temporal perturbations** |
| **6. Minimum necessary info** | **Partially solved** (unaligned initialization $\lceil\log_2\binom Nk\rceil$ bits) | General crossing online advice complexity $^{[20]}$ |
| **7. Non-composability counterexamples** | **Solved** (bull 3-suffix $2/3$ obstruction; leaf-targeting breakdown) | Explicit non-composability families for strongly coupled continuous bodies |
| **8. Complexity scaling laws** | Upper state size decoupled from sub-module size (Theorem 5) | Full-lifecycle multi-level broadcast, storage & full-load latency scaling |

### 9.4 Physical Realization Invariance, Spatiotemporal Direct Design & Updated Five-Stage Roadmap

In alignment with Limitator's direct-design philosophy—constructing the task-equivalent projection $Y$ directly from task laws rather than climbing bottom-up through multi-layer abstraction towers—Theorem 5 establishes **physical realization invariance (replaceability)**: different underlying physical realizations map directly onto the **same** invariant task-equivalent projection $Y$ via local behavioral constraints without introducing multi-layer intermediate decision hierarchies:

$$
X_{\rm adm}^{(1)},\; X_{\rm adm}^{(2)},\; \dots \;\xrightarrow{\;\text{direct local constraints } L_i\text{ (realization invariance)}\;}\; Y \quad (\text{invariant task projection, } s_{\min}\text{ preserved}). \tag{17}
$$

| Stage | Research Theme | Core Objectives & Entry Points | Current Status |
| :--- | :--- | :--- | :--- |
| **Stage I** | **Single-system direct low-dim projections** | Formal framework, L1–L4, SAC prototype, non-banded continuous L2/L3b/L4 & negative boundaries | **Completed (Stages 1–10)** |
| **Stage II** | **Multi-system discrete composition & realization invariance** | Laminarity iff, initialization bits, Module Replacement Theorem, exact bull graph bound and its game and SMT checks | **Monotone prototype completed (Stage 11)**; release & multi-crossing open |
| **Stage III** | **Spatial active fiber neutralization (Local $\to$ Global)** | Directly suppress cross-subsystem fiber leakage $\mathcal{L}_{ji}(y_i,h_i)$ so local equivalence lifts directly to global equivalence across continuous and general networks, with reference-free causal small-gain certificates | Planned (v2.0 Pillar 1) |
| **Stage IV** | **Temporal active fiber repair & dynamic reversibility** | Non-monotone scheduling with task release/reclamation (minimal local migration/repair laws), continuous disturbance recovery time, noisy second-order dynamics & variance-reduced training | Planned (v2.0 Pillar 2) |
| **Stage V** | **Large-scale systems & physical deployment** | Verify global-model non-necessity in standard physics engines (vs. CBF-QP/MPC), C++/hardware backends & physical multi-agent/robotic deployment | Long-term engineering goal |

---

## 10. Conclusion

Returning to our guiding principle: **high-dimensional physical realization with low-dimensional native decision-making—minimize the dimensions and commitments you must process now, while preserving the task options you must retain for the future.**

By elevating the research focus from "compressibility of given high-dimensional spaces" to "constraint-based direct design of task-equivalent low-dimensional projections," this monograph establishes a constrained quotient/fiber projection formalism, the **L1–L4 (L3a/L3b) hierarchy**, a cross-domain **unified quantifier table**, and **four basic principles** validated across five progressive domains: the discrete SAC single-system theorem establishes an **L3b** 1-D exact projection; the Vandermonde separation theorem splits linear span rank from intrinsic nonlinear manifold dimension via a 1-D Cardano **L4** construction (`n=1024`, $10^{-12}$ KKT, `0.10 ms`); on `n=1024 expander_d3` (79.1× fill-in), factorization-free 6-D dual unrolling (strict **L3b**) achieves 231/231 static certification, 48/48 98%-switching certification (`1.58 ms`, 99.8× faster than SPLU), and **0 / 3,600 full solves** online (`p99` cut from `19.61 ms` to **`1.05 ms`**, independently confirmed via solver interception); and Stage 11 delivers the first rigorous compositional theorems—laminarity iff, the **Module Replacement Theorem** preserving exact $s_{\min}$, and the exact bull-graph bound $f(w,B)=w+\lfloor(w+4)/6\rfloor$ (limiting ratio $7/6$, verified over 58.98M states and 39 SMT checks). Together with six explicit negative boundaries—weak-grounding failure, Phase 2 $\rho_k=1.2616$, mini-batch SGD noise collapse, and open non-monotone / continuous-composition problems—these results define a sharp, falsifiable, and reproducible foundation for Limitator theory.

---

## References

[1] Jessy W. Grizzle and Christine Chevallereau, "Virtual Constraints and Hybrid Zero Dynamics for Realizing Underactuated Bipedal Locomotion," *arXiv:1706.01127* (2017).

[2] Antoine Girard and George J. Pappas, "Hierarchical Control System Design Using Approximate Simulation," *Automatica* 45 (2009): 566–571.

[3] Alexander L. Stolyar, "MaxWeight Scheduling in a Generalized Switch: State Space Collapse and Workload Minimization in Heavy Traffic," *Annals of Applied Probability* 14, no. 1 (2004): 1–53.

[4] Alper Ahmetoglu et al., "Skill-Driven Neurosymbolic State Abstractions," *Advances in Neural Information Processing Systems (NeurIPS)* 38 (2025).

[5] Jan Achterhold, Markus Krimmel, and Joerg Stueckler, "Learning Temporally Extended Skills in Continuous Domains as Symbolic Actions for Planning," *Proceedings of Machine Learning Research* 205 (2023): 225–236.

[6] P. J. Ramadge and W. M. Wonham, "Supervisory Control of a Class of Discrete Event Processes," *SIAM Journal on Control and Optimization* 25, no. 1 (1987): 206–230.

[7] Denis Kuperberg and Anirban Majumdar, "Width of Non-deterministic Automata," *35th Symposium on Theoretical Aspects of Computer Science (STACS)* (2018): 48:1–48:14.

[8] OpenAI, "Arithmetic Tensor Geometry," preprint, December 11, 2026; [GitHub preprint](https://github.com/openai/math/blob/main/preprints/Arithmetic-tensor-geometry-December-11-2026/paper.pdf) (conceptual motivation note).

[9] OpenAI, "Synthetic Arithmetic Cohomology I. Construction and Riemann–Roch," preprint, December 25, 2026; [GitHub preprint](https://github.com/openai/math/blob/main/preprints/Synthetic-arithmetic-cohomology-I-Construction-and-Riemann-Roch-December-25-2026/paper.pdf) (conceptual motivation note).

[10] Luca Trevisan, "Notes on the Myhill–Nerode Theorem," CS103, Stanford University, May 12, 2014.

[11] Kevin M. Lynch and Frank C. Park, *Modern Robotics: Mechanics, Planning, and Control* (Cambridge University Press, 2017), Sec. 5.3.

[12] Jesus Tordesillas et al., "RAYEN: Imposition of Hard Convex Constraints on Neural Networks," *arXiv:2307.08336* (v3, 2026).

[13] Shuo Yang et al., "Differentiable Safe Controller Design through Control Barrier Functions," *arXiv:2209.00034* (v2, 2023).

[14] Paulo Tabuada, *Verification and Control of Hybrid Systems: A Symbolic Approach* (Springer, 2009).

[15] Albert Benveniste et al., "Contracts for System Design," *Foundations and Trends in Electronic Design Automation* 12, no. 2–3 (2018): 124–400.

[16] Yann LeCun, "A Path Towards Autonomous Machine Intelligence," *OpenReview* preprint, version 0.9.2 (2022).

[17] Sahar Mohajerani, Robi Malik, and Martin Fabian, "A Framework for Compositional Synthesis of Modular Nonblocking Supervisors," *IEEE Transactions on Automatic Control* 59, no. 1 (2014): 150–162.

[18] Kevin G. Milans and Michael C. Wigal, "Online Coloring a Token Graph," *Graphs and Combinatorics* 36, no. 1 (2020): 153–165; DOI `10.1007/s00373-019-02125-z`, preprint `arXiv:1712.08699`.

[19] Marek Chrobak, Łukasz Jeż, and Jiří Sgall, "Better Bounds for Incremental Frequency Allocation in Bipartite Graphs," *Theoretical Computer Science* 514 (2013): 75–83; `arXiv:1102.3393`.

[20] Marie G. Christ, Lene M. Favrholdt, and Kim S. Larsen, "Online Multi-Coloring with Advice," *Theoretical Computer Science* 596 (2015): 79–91; `arXiv:1409.1722`.

---

## Appendix: Reproducible Code, Read-Only Audit Logs & Standalone Manuscripts

Run all 11 read-only verification suites in one command via `python3 -B run_all_checks.py` from the repository root (zero modification of archived datasets):

* **Stages 1–6 Audit & Patches**: [audit_patches/check.log](../experiments/audit_patches/check.log) (15 CSVs verified) · [Experiments Index](../experiments/README.md) · Early notes: [Stage 2](../experiments/stage2_kinematic_limitator_en.md), [Stage 3](../experiments/stage3_elbow_autonomy_en.md), [Stage 4](../experiments/stage4_lowdim_measurement_en.md)
* **Stage 7 Active Low-Rank Interfaces (L2)**: [active/check.log](../experiments/active/check.log) (36 interfaces & 7,200 trajectory steps verified)
* **Stage 8 Multi-Step Topological Bifurcation**: [bifurcation/check.log](../experiments/bifurcation/check.log) (7 CSVs & 30 drift controls verified)
* **Stage 9 Lightweight Subspace Newton & Non-Banded Graphs (L2)**: [solver_opt/check.log](../experiments/solver_opt/check.log) (5 CSVs, 514 rows verified)
* **Lightweight Neural Pilot (§7.4, L1/L2)**: [expA_minijepa_and_policy.py](../experiments/small_model_pilot/expA_minijepa_and_policy.py) · [expB_certified_subspace_train.py](../experiments/small_model_pilot/expB_certified_subspace_train.py) · [small_model_pilot/check.log](../experiments/small_model_pilot/check.log)
* **Stage 10 Direct Low-Dimensional Construction (L3a/L3b/L4) & Math Audits**: [direct_construct/check.log](../experiments/direct_construct/check.log) (6 CSVs, 210 rows verified)
* **Independent Status Audit & Intercepted Zero-Full-Solve Replay**: [STATUS_AUDIT_EN.md](../experiments/independent_audit/STATUS_AUDIT_EN.md) · Executed automatically in [run_all_checks.py](../run_all_checks.py)
* **Stage 11 Compositional Theorems & Standalone LaTeX Papers**: [composition/check.log](../experiments/composition/check.log) · [Bull Audit Summary](../experiments/composition/bull_review_20261228/AUDIT_SUMMARY_EN.md) · [Module Replacement LaTeX Paper](module_replacement/limitator_module_replacement.tex) · [Bull Graph LaTeX Paper](bull_token_coloring/bull_token_coloring.tex)
