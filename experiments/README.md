# Experiments & Independent Audits Index

Every subdirectory below contains self-contained Python/C++17 scripts, archived CSV datasets, original Chinese experiment reports (preserved verbatim for [Limitator_v1.0.0_zh.md](../papers/Limitator_v1.0.0_zh.md)), and read-only invariant check scripts executed by `python3 -B run_all_checks.py`.

## Directory Overview

| Path | Stage / Scope | Verification Command | Key English Documentation |
| :--- | :--- | :--- | :--- |
| `verify.py`, `autonomy.py`, `lowdim.py` | Stages 2–4: 4-link kinematics, elbow autonomy, low-dim measurement | Checked via `audit_patches/check.py` | [stage2_kinematic_limitator_en.md](stage2_kinematic_limitator_en.md) · [stage3_elbow_autonomy_en.md](stage3_elbow_autonomy_en.md) · [stage4_lowdim_measurement_en.md](stage4_lowdim_measurement_en.md) |
| `audit_patches/` | Stages 1–6 audit, constant-nonlinearity $\gamma(n)=200n/32$ control, dual early-stop, full-link audit | `python3 -B check.py` | [Monograph §4–6.1](../papers/Limitator_v1.0.0_en.md) · [English Figure](../docs/figures/stage1_6_audit_summary.png) |
| `coupled/` | Stage 5: 64-DOF paired-coupling arm & hierarchical scope | Covered in `audit_patches/check.py` | [Monograph §5.1](../papers/Limitator_v1.0.0_en.md) |
| `nonlinear/` | Stage 6: multi-obstacle nonlinear autonomy boundaries | `python3 -B check.py` | [Monograph §5–6.1](../papers/Limitator_v1.0.0_en.md) |
| `active/` | Stage 7: 32–1,024 DOF active low-rank interfaces (L2) | `python3 -B check.py` | [Monograph §6.1](../papers/Limitator_v1.0.0_en.md) · [English Figure](../docs/figures/stage7_active_overview.png) |
| `bifurcation/` | Stage 8: 3+7 closure, full-link 4-regime phase diagram, dynamic deadline & drift | `python3 -B check.py` | [Monograph §7.1–7.3](../papers/Limitator_v1.0.0_en.md) · [English Figure](../docs/figures/stage8_bifurcation_overview.png) |
| `solver_opt/` | Stage 9: lightweight subspace Newton & non-banded coupling graphs (`expander_d3` 79.1× fill) | `python3 -B check.py` | [Monograph §6.1](../papers/Limitator_v1.0.0_en.md) · [English Figure](../docs/figures/stage9_solver_overview.png) |
| `small_model_pilot/` | Lightweight neural pilot: passive mini-JEPA vs. 2-D port (L1), 64-D tiny policy & 2,980p MLP (L2) | `python3 -B check.py` | [Monograph §7.4](../papers/Limitator_v1.0.0_en.md) · [English Figure](../docs/figures/small_model_pilot_overview.png) |
| `direct_construct/` | Stage 10: zero-full-solve L3a/L3b/L4 construction, weak-grounding boundary, Vandermonde L4 & $\rho_k$ audit | `python3 -B check.py` | [Monograph §6.2 & §7.2](../papers/Limitator_v1.0.0_en.md) · [English Figure](../docs/figures/stage10_direct_overview.png) |
| `independent_audit/` | Fresh-process monkey-patched 3,600-step zero-full-solve replay & precision caveats | Executed in `run_all_checks.py` | [STATUS_AUDIT_EN.md](independent_audit/STATUS_AUDIT_EN.md) |
| `composition/` | Stage 11: laminar iff, exact suffix quotient, **Module Replacement Theorem**, & exact bull-graph bound | `python3 -B check.py` | [Module Replacement LaTeX](../papers/module_replacement/limitator_module_replacement.tex) · [Bull Graph LaTeX](../papers/bull_token_coloring/bull_token_coloring.tex) |
| `composition/bull_review_20261228/` | Independent raw 5-vertex C++17 solver (136.37M states) & 39 unbounded-integer `cvc5`/`Z3` SMT checks | `python3 -B check_records.py` | [AUDIT_SUMMARY_EN.md](composition/bull_review_20261228/AUDIT_SUMMARY_EN.md) |
