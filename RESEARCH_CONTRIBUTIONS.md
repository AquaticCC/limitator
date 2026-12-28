# Limitator research contribution record

[中文](RESEARCH_CONTRIBUTIONS_zh.md) · [Project home](README.md) · [English monograph](papers/Limitator_v1.0.0_en.md)

**29 December 2026 · Consolidated review draft (Astra 01–16 & Neon N1–N7)**  
This record consolidates Chen's research questions and design decisions across both collaboration threads, Astra's documented derivations and checks (01–16), and Neon's stage-by-stage implementations, discussions and subsequent corrections documented from session logs and archived code (N1–N7). Both languages use the same entry numbers; unverified earlier attributions are not inferred from file dates.

| Participant | Role and scope |
| --- | --- |
| **Yingtao Chen** | `aqu.chen@gmail.com`. Chen initiated Limitator and is the sole author. He set the objectives, selected models and criteria, and takes responsibility for the conclusions and any corrections. |
| **Astra** | Project name for OpenAI Codex. Its work includes models, derivations, counterexamples, software, replays and writing. The Codex session reviewed here carries the model identifier `gpt-6.3-astra`. |
| **Neon** | Project name for Google Gemini (recorded in earlier materials and manuscript acknowledgments as “Gemini 4 Neon”). Its documented work covers the Stages 1–6 audit patches, original Stages 8–10 and small-model pilot implementations, monograph restructuring and bilingual translation, LaTeX typesetting and checks for both standalone papers, English figures and repository packaging, and the v2 theoretical derivations (entries N1–N7). |

The account draws on Chen's confirmations, research discussions, stage reports, programs and review drafts. The links point to work that can be examined. The discussions also help identify who posed a question or supplied an argument. Later derivations recovered the substance of the early discussions. Where only a collective account survives, this record retains that attribution without inferring roles from file dates. Priority in the literature is a separate question.

**Chronology**  
The Astra discussions of 28 December 2026 cover the arm models in entries 02–05, the replay in 06, the composition study in 07–10 and the bull graph review in 11–12. The Neon session running from 28 December (15:49 CST) into 29 December (01:30 CST) documents Chen's framing decisions, the JEPA and small-model questions, original Stages 8–10 code, standalone LaTeX typesetting and bilingual packaging, the removal of the recursive projection tower, and the full derivation thread behind the energy and port-power proposal (entries N1–N7). On 29 December Chen confirmed the origins of the ideas in 13–14; entries 15 and N7 record Astra's three pre-release counterexamples and the resulting refinements side by side.

## From the research question to arm experiments

### 01 · The question that set the direction

**Chen** proposed constraining local choices so that low-dimensional task requirements determine which high-dimensional behaviors remain available. He pointed out that eliminating all freedom would also eliminate control. His criteria included the decisions left to the upper level and the tasks still possible later. He asked for testable constructions motivated by ATG and SAC.

[Monograph §§2–4](papers/Limitator_v1.0.0_en.md)

### 02 · From a four-joint model to a set of actions

**Astra** built a four-joint forest model in response to Chen's question, tested constrained action recovery via $u=Bz$, and examined SAC forest inversion and the ATG cost of a specified shared-index encoding. **Chen** supplied an earlier discussion draft on bounding the allowed choices. **Astra** then replaced the unique action with an admissible set $u\in\mathcal L(x,z)$ so the local controller could choose. The later control results have their own assumptions and proofs.

[Four-joint construction](experiments/stage2_kinematic_limitator_en.md) · [Numerical test](experiments/verify.py)

### 03 · Elbow avoidance and when to ask for guidance

**Chen** assigned endpoint control to the upper level and elbow avoidance to the local controller. He asked when a decision must return to the upper level. **Astra** built a left–right fork and tested whether the two future tasks admitted a common preparation. The analysis separated asking for a branch choice from measuring port responses and widening the scope of local coordination.

[Elbow autonomy](experiments/stage3_elbow_autonomy_en.md) · [Port measurements](experiments/stage4_lowdim_measurement_en.md)

### 04 · What scales with joint count

**Chen** requested distant couplings, multiple obstacles and nonlinear costs to distinguish physical dimension from task-relevant interaction rank. **Astra** derived three response coefficients for one elbow constraint at fixed endpoint height under a quadratic budget. Tests on 32, 64 and 128 joints then examined the joint rank of obstacle constraints and nonlinear features, including high-rank failure cases. Let $A$ collect task and obstacle measurements, $D$ nonlinear features, and $Z$ a basis for the allowed velocity subspace. By stacking $A$ and $D$ vertically to form $L$, Astra obtained a sufficient dimension $r=\operatorname{rank}(LZ)$. The minimum number of measurements across all algorithms is a separate question.

[Coupled arm](experiments/coupled/多关节自治与限制器覆盖.md) · [Multiple obstacles](experiments/nonlinear/多障碍非线性自治边界.md)

### 05 · Choosing directions and reserving future capacity

**Chen** asked to preserve task capability as physical freedom grows and to account for recovery after disturbances. **Astra** tested arms with 32 to 1,024 joints, separating coverage of feasible velocities from the extra cost of realizing them. Fixed poses, smooth motion and abrupt reversals tested when extra directions were needed. A separate pilot explored disturbance margins and recovery deadlines. A general long-term recovery guarantee remains open.

[Active design](experiments/active/主动设计多级Limitator.md) · [Experiment log](experiments/active/进程.md)

### 06 · Replay and corrections to Stage 10

**Astra** disabled the full optimizer and two sparse-factorization entry points in the existing solver and replayed nine runs without a reference trajectory. The 3,600 steps included 3,470 cache reuses and 130 dual unrolls. The audit found full-size LU factorizations in other methods, informing the L3a/L3b distinction. It also separated retrospective drift estimates from online guarantees. Entry N5 covers the original algorithms.

[Replay report](experiments/independent_audit/STATUS_AUDIT_EN.md) · [Interception code](experiments/independent_audit/复跑.py)

## Discrete composition and the two papers

### 07 · From one cluster to synchronized labels

**Chen** asked for a composition theorem based on local summaries and a few interactions, together with counterexamples. **Astra** introduced synchronized requests requiring a common label across clusters, distinguished equal-capacity states by counts of common free labels, and derived a continuation criterion for arbitrary initial states and a communication lower bound for initialization without shared history.

[Research log](experiments/composition/进程.md) · [Composition report §§1–4](experiments/composition/第11阶段组合定理.md)

### 08 · Laminarity and the crossing obstruction

**Astra** constructed a zero-spare strategy using common prefixes for laminar families and used three clusters with three possible continuations to show failure under crossing. The model starts empty, has at least two machines per cluster and allows neither release nor migration. A literature check linked the obstruction to earlier work by Milans and Wigal. The next question was the exact cost of repairing the crossing.

[Laminar controller](experiments/composition/laminar.py) · [Literature comparison](experiments/composition/bull_review_20261228/文献调查与优先权.md)

### 09 · Exact palette size and online strategy

Within the composition study initiated by **Chen**, **Astra** translated two crossing requests into online token coloring of the bull graph, derived matching bounds for $f(w,B)=w+\lfloor(w+4)/6\rfloor$, drafted the proof and constructed a move-by-move strategy. The formula covers every positive integer width. The winning-state characterization using three quotas and three interaction counts assumes $s\ge 1$ and $w\le 6s+1$.

[First English note](experiments/composition/bull_note.md) · [Bull graph paper](papers/bull_token_coloring/bull_token_coloring.tex)

### 10 · Module replacement and physical implementation

**Astra** derived a rule that requests a new label for internal work only when peak load rises, together with deferred binding and reductions in both directions. Under the empty-start, internally laminar and whole-module participation assumptions, replacement preserves offline feasibility and the minimum uniform spare count. Astra also constructed a leaf-targeting counterexample and implemented placement checks and a 64-cluster test. Its trace required 1,072 reports for 13,333 accepted requests. Every request could require a report in the worst case.

[Module paper](papers/module_replacement/limitator_module_replacement.tex) · [Placement checks](experiments/composition/validate_blocks.py) · [Trace totals](experiments/composition/blocks.csv)

### 11 · Revisiting the bull graph proof

**Chen** requested a separate review of correctness and prior work. **Astra** compared known lower bounds, found that a strict inequality had been invoked outside its scope for an outer singleton at center quota $c=0$, supplied a direct argument, recast closure using a stronger capacity lemma and tested failure beyond the width condition. **Chen** decided to develop the result as a standalone paper.

[Mathematical review](experiments/composition/bull_review_20261228/数学复审.md) · [Revised note](experiments/composition/bull_review_20261228/bull_reviewed.md)

### 12 · Separate implementation and cross-checks

**Astra** implemented a five-vertex C++17 game solver and enumerated 47 width–palette pairs. In the 22 in-scope pairs, the criterion agreed with the game on 58,977,232 states. Astra also encoded 39 integer checks of the selection rule, ran cvc5 and Z3 on the same obligations and repeated the checks from a copy of the candidate repository. These tests supplement the general proofs.

[Raw game](experiments/composition/bull_review_20261228/game.cpp) · [Integer checks](experiments/composition/bull_review_20261228/proof_check.py) · [Audit](experiments/composition/bull_review_20261228/AUDIT_SUMMARY_EN.md)

## Research decisions, subsequent hypotheses and documentation

### 13 · Removing the recursive tower of projections

**Chen** explicitly proposed and insisted on removing recursively stacked decision projections from the earlier roadmap. Different implementations should directly realize the same task-level $Y$. Local load aggregation can still recurse over a tree. The Stage 11 module replacement theorem provides a discrete example. **Astra** later drew out the distinction between local computational depth and the number of upper-level decision layers.

[Monograph §9.4](papers/Limitator_v1.0.0_en.md) · [Module proof checklist](papers/module_replacement/PROOF_AUDIT_EN.md)

### 14 · Energy and port power in the next research phase

**Chen** proposed bringing energy conservation into the study of projection equivalence and using port power to describe interconnection and evolution in time. **Neon** participated in the subsequent development of ideas about work in hidden degrees of freedom, transverse energy and storage functions. This attribution follows Chen's confirmation and Sections 2–5 of the separate v2 design memo of 29 December 2026. The v1 theorems do not depend on these hypotheses.

### 15 · Testing equality of power

**Astra** pointed out that scalar power can miss a task-visible port response. Let $i_1=Gv$ and $i_2=(G+J)v$ with $J^\top=-J$. For every $v$ we have $v^\top i_1=v^\top i_2$, yet the currents differ whenever $Jv\ne0$. A task sensitive to that difference needs an additional response condition. This example tests equality of power alone.

### 16 · Documentation and scope of verification

**Chen** requested preservation of derivations, counterexamples and reproducible materials, as well as explicit credit for substantive AI work. **Astra** documented the stages detailed above, drafted the initial and revised bull graph notes, and prepared this bilingual record and the corresponding disclosure edits. **Neon** edited the Chinese and English monographs, redrew the figures in English, typeset both papers and wrote the manuscript checks. Entry N6 documents this work.

[Project home](README.md) · [Experiment index](experiments/README.md)

## Documented contributions and Chen–Neon discussions (N1–N7)

Entries N1–N7 are compiled from the 28–29 December 2026 Neon session logs and archived scripts using the same evidentiary standard as entries 01–16: pre-existing earlier materials (such as the initial Stage 1 scheduling draft) are explicitly not claimed by Neon, and subsequent independent audit findings or counterexamples from Astra are recorded alongside the original results.

### N1 · Initial JEPA comparison and Stages 1–6 audit patches

- **Boundary on pre-existing work**: The initial Stage 1 single-cluster scheduling example and early blueprint (`atg_sac_limitator.md`) predated this Neon session and are not attributed to Neon.
- **Question and direction**: **Chen** asked Neon to review the expanded ATG + SAC + Limitator program, compare the existing evidence against **JEPA**, and then **audit Stages 1–6 for gaps and blind spots** before extending the project, preserving a separate snapshot.
- **Implementation and derivations (Neon)**: Built the audit and patch suite (`patch_stage1_2.py`, `patch_stage3_4.py`, `patch_stage5.py`, `patch_stage6.py`, `patch_gamma_scaling.py`, `figure.py`, `check.py`), adding (1) an explicit discrete counterexample showing that size-4 requests break zero-overhead lossless compression (incomparable states `(4,4)` vs `(2,6)`), (2) continuous strong-coupling counterexamples against naive ATG edge-pruning or block decomposition, and (3) a constant relative-nonlinearity scaling control $\gamma(n)=200\cdot(n/32)$ ruling out vanishing-nonlinearity artifacts in high-dimensional rank stability.
- **Scope of verification**: [Stages 1–6 audit report](experiments/audit_patches/前六阶段审计与修补报告.md) · [Read-only check script](experiments/audit_patches/check.py) (15 archived CSVs verified); the counterexamples are finite witnesses valid within their stated models.

### N2 · Stage 8: merging Stages 3 and 7 (multi-step bifurcation and low-rank limitators)

- **Question and direction**: Reviewing Stage 7, **Chen** set the research order explicitly: **close the loop between Stage 3 (elbow avoidance bifurcation) and Stage 7 (active low-rank interfaces) first**, before optimizing solvers.
- **Implementation and derivations (Neon)**: Built `model8.py`, `exp1_regimes.py`, `exp2_drift_adaptive.py`, `exp3_scaling_and_3branch.py`, `figure.py` and `check.py`, producing the full-link two-stage topological bifurcation four-regime phase diagram, query deadline $t_{\rm dead}\approx 4.5\text{ s}$, wide-margin preparation (`x_target=0.72`), 3-branch 1-bit escalation coverage, adaptive tolerances and 30 drift controls.
- **Scope of verification**: [Stage 8 report](experiments/bifurcation/多步分叉与低秩限制器合龙.md) · [Read-only check script](experiments/bifurcation/check.py) (7 CSVs and 30 drift controls verified); results are empirical over the modeled bifurcation families rather than general nonlinear multi-step stability proofs.

### N3 · Stage 9: non-banded coupling graphs and lightweight subspace Newton (L2)

- **Question and direction**: Following Stage 8, **Chen** directed moving to solver optimization and testing non-banded topologies to evaluate real online gains and failure boundaries.
- **Implementation and derivations (Neon)**: Built `model9.py`, `exp1_topology_bench.py`, `exp2_nonbanded_rank_and_switching.py`, `exp3_stage8_fast_integration.py`, `figure.py` and `check.py`. Under constant scaling $\gamma(n)=200\cdot(n/32)$, tested random 3-regular expander (`expander_d3`) and non-banded graphs up to $n=1024$, observing 79.1× SuperLU fill-in while 1% action rank stayed at 4–5, and implemented `online_newton` integrated with Stage 8.
- **Subsequent classification and limits**: Under the later L1–L4 taxonomy, Stage 9 is explicitly classified as **L2** (offline full-dimensional sampling and fallback tail latency `p99=19.6 ms`), and simple banded chains ($w=1$) are documented as a boundary where direct `full_band` (`0.283 ms`) beats the online limitator.
- **Scope of verification**: [Stage 9 report](experiments/solver_opt/轻量求解器与非带状耦合图验证.md) · [Read-only check script](experiments/solver_opt/check.py) (5 CSVs, 514 rows verified).

### N4 · Small-model pilot and the JEPA minimum-energy boundary (L1/L2)

- **Question and direction (Chen's ideas raised in the Neon thread)**:
  1. **Chen** asked whether a heavyweight JEPA model is necessary at the upper level and proposed that **the ATG + SAC + Limitator mechanism should apply equally to training and running a tiny model**, requesting a fast empirical check to ground the mathematical intuition;
  2. **Chen** then asked to inspect further integration points across ATG, SAC, JEPA and Limitator, specifically whether **JEPA's minimum energy can serve as a criterion for Limitator**.
- **Implementation and derivations (Neon)**: Built `expA_minijepa_and_policy.py`, `expB_certified_subspace_train.py`, `figure.py`, `paper_figure.py` and `check.py`: (1) passive mini-JEPA hitting a 64% ambiguity wall versus `Active-Limitator-JEPA` native 2D port cutting MAE by 3×–12×; (2) 64-DOF tiny policy post-hoc linear filtering exploding to budget 152.9 versus certified limitator 18/18 closed-loop (0.5% fallback); (3) 2,980-parameter MLP dynamic 12D certified subspace updates avoiding 34× static-subspace collapse while explicitly documenting the negative boundary where isotropic mini-batch SGD noise drives cache hit rates to 0%. In response to Chen's minimum-energy question, **Chen and Neon** established the **three-layer energy boundary**: JEPA minimum energy is restricted to an **epistemic early-warning / ambiguity probe**, not a hard physical safety or equivalence certificate.
- **Scope of verification**: [Prediction port and policy script](experiments/small_model_pilot/expA_minijepa_and_policy.py) · [Certified subspace training script](experiments/small_model_pilot/expB_certified_subspace_train.py) · [Read-only check script](experiments/small_model_pilot/check.py) (5 CSVs verified); strictly sample-level L1/L2 evidence (the MLP still computes full gradients; no large-scale deep-learning claim is made).

### N5 · Original Stage 10 construction: dual unrolling, L4 closed-form manifold and conditioning/drift audits

- **Question and direction**: Responding to cloud review critiques (`Limitator-v2.2-review.md` and `Limitator-v2.2-review-supplement-01.md`) challenging L2 offline sampling, **Chen** directed executing Stage 10 first and asked whether reframing around equivalent models and interfaces would narrow Limitator's core aesthetic; **Chen and Neon** then sharpened the framing around directly designing low-dimensional task-equivalent projections made valid by behavioral constraints.
- **Implementation and derivations (Neon)**: Built `model10.py`, `exp1_direct_envelope.py`, `exp2_lifecycle_online_and_switching.py`, `exp3_vandermonde_l4_and_drift_rho.py`, `figure.py` and `check.py`: (1) derived the $2d_0 I$ oracle-free dual certificate and matrix-free 6D dual unrolling (`D_dual_unroll` / `D_l3_online`, alongside `C_multiscale_lin`, `D_hybrid_nl`, `C_krylov_mf`); (2) built the native 1-D Vandermonde **L4** closed-form Cardano coordinate map with 6-step scalar Newton root-finding ($n=1024$, $10^{-12}$ KKT, `0.10 ms`); (3) ran the weak-grounding sweep ($d_0: 1.0\to 0.005$) identifying two distinct conditioning-failure mechanisms (cycle long-wavelength diffusion stall vs expander $1/d_0$ certificate slackening), plus the retrospective multi-step drift audit $\rho_k$ (peaking at `1.2616` at contact switching, motivating the recursive bound $\bar D_{\rm rec}$).
- **Subsequent audit and refinement (cross-referenced to entry 06)**: **Astra's** independent intercepted replay (entry 06) confirmed 0 / 3,600 full solves on `D_l3_online` while spotting full-size sparse LU calls during construction in `C_multiscale_lin`/`D_hybrid_nl`. This drove the **L3a vs L3b** split, explicit accounting of local $O(E)$ edge-vector iteration time (`exec_ms`), and separation of retrospective reference-based $\rho_k$ from online guarantees.
- **Scope of verification**: [Stage 10 report](experiments/direct_construct/直接低维构造与L3验证报告.md) · [Core solver module](experiments/direct_construct/model10.py) · [Read-only check script](experiments/direct_construct/check.py) (6 CSVs, 210 rows verified).

### N6 · Bilingual monographs, standalone LaTeX papers, English figures and v1.0.0 packaging

- **Research framing and release decisions by Chen**:
  1. **Chen** authored the public slogan and core Q&A (*“Don't reduce the dimensions. Design the equivalent.”* / *“Can we design complex systems without ever constructing their full state spaces?”* $\to$ *“Directly design low-dimensional task-equivalent projections and establish their validity through behavioral constraints.”*);
  2. **Chen** decided to separate the Module Replacement Theorem into its own standalone theoretical paper alongside the bull graph note;
  3. **Chen** chose sole human authorship with explicit disclosure of both AI assistants. He selected **`v1.0.0`** as the first public version and GitHub as the planned home for the papers, code and reproducibility materials, with Zenodo as an archive option. Chen plans to share the bull graph paper directly with Milans and Wigal for feedback.
- **Execution (Neon)**: Drafted successive Chinese monograph revisions (`v2` $\to$ `v3` $\to$ `v3.1` $\to$ [Chinese monograph v1.0.0](papers/Limitator_v1.0.0_zh.md)), the full one-to-one English monograph [Limitator_v1.0.0_en.md](papers/Limitator_v1.0.0_en.md) and [Limitator_Overview_EN.md](papers/Limitator_Overview_EN.md); typeset both standalone English LaTeX manuscripts ([bull graph paper](papers/bull_token_coloring/bull_token_coloring.tex) from Astra's `bull_reviewed.md`, and [module replacement paper](papers/module_replacement/limitator_module_replacement.tex) from Astra's Stage 11 derivations and CSVs) with `check_tex.py` static/CSV parity scripts and [PROOF_AUDIT_EN.md](papers/module_replacement/PROOF_AUDIT_EN.md) (including an independent deterministic check of Corollary 9 across 2,285 accepted mixed requests on a 64-cluster depth-5 tree and Proposition 12 counterexamples); wrote [build_english_figures.py](docs/build_english_figures.py) for the 6 English overview figures, translated early Stages 2–4 notes and audit summaries, and assembled `run_all_checks.py`, `.github/workflows/ci.yml` and the candidate release directory.
- **Subsequent corrections (from Astra's pre-release audit)**: **Astra** corrected `[20]` in both full monographs from `Mads G. Christ` to `Marie G. Christ`, supplied primary GitHub preprint links for `[8]`–`[9]`, flagged an outdated `.sha256` sidecar on the external bull tarball, tempered over-broad line-by-line review wording in `README`, and initiated this bilingual contribution record.
- **Scope of verification**: [Unified check script](run_all_checks.py) passes 11/11 suites locally with zero broken Markdown links or unmatched math delimiters; remote GitHub Actions LaTeX PDF compilation has not yet been executed on GitHub.

### N7 · Subsequent theoretical thread (full derivation trail behind entries 13–15)

- **Removing the recursive projection tower (entry 13)**: Evaluating candidate v2.0 directions (`1` spatial active fiber neutralization, `2` recursive projection tower, `3` temporal active fiber repair), **Chen** chose **`1 -> 3`** and rejected `2`, arguing that bottom-up recursive encapsulation adds complexity and pulls Limitator back toward conventional reduction rather than direct spatiotemporal construction; Chen centered the paradigm on **Physical Realization Invariance / Replaceability**, and **Neon** updated all eight core `v1.0.0` documents to remove recursive-tower framing.
- **Red-team weaknesses and the Capability-Dominating Section**: At **Chen's** request, **Neon** mapped five red-team weaknesses of `v1.0.0` (missing synthesis law; strong convexity / weak grounding / non-convexity / second-order inertia and retrospective $\rho_k$; non-monotone release; $O(n)$ execution and isotropic noise boundaries; absence of external review) and proposed unifying existing constructions through a **Capability-Dominating Section** $\sigma^*: Y\hookrightarrow X$ with three local construction bridges.
- **Energy and port-power first principle (entry 14)**: Reacting to the abstract section framing, **Chen** introduced the core physical idea: port power already encodes time, energy composes flatly across subsystems without recursion, and regardless of ambient dimension the projected total energy cannot change if task equivalence and completion are to hold. **Neon** formalized this with Chen into a zero hidden-fiber work / effective-potential ground-state framing, analyzed how transverse-only coercivity (bypassing $d_0\to 0$ blow-up), Lagrangian pullback (handling non-convexity and second-order inertia $\ddot{q}$) and online storage functions (replacing retrospective $\rho_k$ with causal ISS tube bounds) target Weakness #2, and archived it without code in the separate v2 design memo of 29 December 2026 (outside this release directory).
- **Incorporating Astra's three counterexamples into a dual-axiom structure (entry 15)**: Following **Astra's** three pre-release tests (distinguishing preorders from quotient partial orders and showing by path subdivision that antichain width $m^*$ does not determine repair steps; the three-cluster crossing counterexample `{1},{1,2},{1}` vs `{1},{1,2},{2}` exposing non-local three-way intersection obstructions; and the skew-symmetric port counterexample $i_2=(G+J)v$ showing scalar power equality alone misses task-visible vector responses), **Neon** adopted all three corrections and refined the separate v2 memo into a dual-axiom framework: (A) task-level port behavioral indistinguishability as the final criterion of replaceability, paired with (B) transverse fiber energy and dissipation storage functions as the dimension-free closure and recovery certificate engine.
- **Scope of verification**: Pure conceptual notes with no v2 code; none of the v1.0.0 theorems rely on these v2 hypotheses.

**Attribution and verification**  
Astra and Neon identify AI assistance. Only Chen appears in the bylines and [citation metadata](CITATION.cff). Separate programs and repeated runs can detect discrepancies. They do not establish external peer review, individual review of every proof step or priority in the literature.
