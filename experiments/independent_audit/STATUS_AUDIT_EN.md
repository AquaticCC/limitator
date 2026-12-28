# Independent Status Audit & Monkey-Patched Zero-Full-Solve Replay

*English edition of [现状核对.md](现状核对.md) · Replay script: [复跑.py](复跑.py) · Replay log: [复跑.log](复跑.log)*

**Audit date**: December 28, 2026.

## Summary of Independent Verification

This independent audit re-executed the read-only `check.py` suites across `audit_patches/`, `bifurcation/`, `solver_opt/`, `small_model_pilot/`, and `direct_construct/`, verified all historical SHA-256 snapshot archives, and ran a fresh-process monkey-patched replay of Stage 10's `D_l3_online`.

### Monkey-Patched 3,600-Step Zero-Full-Solve Interception Replay

In a clean Python process with **no reference trajectory supplied**, we replaced `model9.GraphArm.optimum`, `model9.splu`, and `model10.splu` with exception-raising stubs and re-executed `D_l3_online` across all 9 `(n, topo)` configurations ($n \in \{64, 512, 1024\} \times \{\text{paired\_ring}, \text{grid\_2d}, \text{expander\_d3}\}$, 400 steps each):

* **Total steps verified**: **3,600** (3,470 4-D cached subspace reuses + 130 6-D dual unrolls + **0 full solver or `splu` calls**).
* **Exact parity**: Step counts, full-solver counts, unroll counts, reuse percentages, peak costs, maximum certificate gap (`0.009984`), and minimum obstacle clearance (`0.000188`) matched `direct_online_lifecycle.csv` within recorded precision.
* **Scope caveat**: This confirms zero fallback along the benchmarked tasks and seeds; the implementation retains a backup full-solve fallback branch and does not prove that arbitrary unseen inputs can never trigger it. Because no reference trajectory was passed to the intercepted replay, pose drift relative to the full optimum is not re-measured in that specific run (it is audited separately in `direct_online_lifecycle.csv` and `drift_rho_audit.csv`).

## Three Precision Caveats Incorporated into v1.0.0

1. **L3a vs. strict L3b distinction**: In `model10.py`, `construct_C_multiscale` uses PCG only on `n >= 1024 expander_d3` and calls sparse linear LU twice on smaller or non-expander configs (inherited by `D_hybrid_nl`). Monograph v1.0.0 therefore strictly separates **L3a** (zero full nonlinear optimal samples) from **strict L3b** (also zero $n \times n$ matrix factorizations, satisfied by `C_krylov_mf`, `D_dual_unroll`, `D_l3_online`, and all Stage 1 / Stage 11 discrete controllers).
2. **Stage 8 adaptive tolerance precision**: In `drift_sweep.csv` (30 knife-edge runs), `fixed_0.05` passes 28/30 while `adaptive`, `fixed_0.01`, and `fixed_0.0005` all pass 30/30. `adaptive` achieves the lowest mean Phase 1 pose drift (`0.001184 rad` vs. `0.008046 rad` for `fixed_0.01` and `0.001218 rad` for `fixed_0.0005`) at slightly lower reuse (`92.00%` vs. `95.67%` / `93.33%`). This supports reliability improvement over loose fixed tolerances and tighter drift control, without claiming simultaneous minimum compute and maximum reliability against every fixed threshold.
3. **Stage 10 $\rho_k$ audit precision**: `exp3_vandermonde_l4_and_drift_rho.py` measures $\rho_k$ a-posteriori using the full reference trajectory (peak `1.26161` during Phase 2 contact switching; Phase 1 values capped at `1.0` where denominator $< 10^{-10}$, which does not prove strict contraction). The `9/9` coverage in `drift_rho_audit.csv` refers to the recursive inequality $\bar D_{\rm rec} \ge \|q - q^{\rm ref}\|$ through completion or abort; actual closed-loop task success is `7/9`. Reference-free online causal amplification bounds and disturbance recovery-time proofs remain open work.
