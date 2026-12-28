"""Stage 10 Experiment 1: Reviewer Section VIII Four-Way Fixed-Pose Capability Benchmark
(A Full vs B Full-Sampled L2 vs C Direct Linear L3 vs D Direct Nonlinear L3).

Evaluates ZERO-FALLBACK capability across 11 evenly spaced velocities spanning 99.5%
of the exact feasible velocity interval [v_lo, v_hi] for:
  - n in {64, 256, 512, 1024}
  - topologies in {'paired_ring', 'grid_2d', 'expander_d3'}
  - constant-nonlinearity gamma(n) = 200 * (n / 32)
  - seeds in {20, 21}

Strictly records:
  - construct_full_calls (MUST be 0 for C and D!)
  - feasible_pts / 11, cert_1pct_pts / 11, max_extra, med_extra, max_cert_gap
  - full 5-part lifecycle timings: construct_ms, decide_ms, exec_ms, cert_ms, total_step_ms

Output:
  - direct_fixed_envelope.csv
"""
from time import perf_counter
import numpy as np

from model10 import (
    GraphArm, write_csv, make_arm, circles,
    construct_B_sampled, construct_C_multiscale, construct_C_krylov_mf,
    solve_in_linear_subspace, dual6d_local_unroll,
)


def eval_envelope_case(n, topo, seed):
    q = make_arm(n, seed)
    c = circles(q, 4, seed + 200)
    arm = GraphArm(q, c, topo=topo)
    b = np.full(4, 0.008)
    bk_full = 'pcg' if (topo == 'expander_d3' and n >= 1024) else 'splu'

    # Exact reference envelope & 11-point grid (ground truth A)
    ends, _ = arm.envelope(b, backend=bk_full)
    raw = np.array([v for v, _ in ends])
    vs_in = raw + (raw.mean() - raw) * 5e-3  # 99.5% of exact envelope width
    v_grid = np.linspace(vs_in[0], vs_in[1], 11)

    # ---- A: Full-dimensional nonlinear exact solver ----
    refs = []
    t_a = []
    for v in v_grid:
        t0 = perf_counter()
        sol = arm.optimum(float(v), b, backend=bk_full)
        t_a.append((perf_counter() - t0) * 1e3)
        refs.append(sol)
    rows = [dict(
        n=n, topo=topo, seed=seed, level_tag='A_full', method=f'A_full_{bk_full}',
        rank_dim=n, construct_full_calls=0, query_full_calls=len(v_grid),
        construct_ms=0.0, decide_ms=round(float(np.mean(t_a)), 4),
        exec_ms=0.0, cert_ms=0.0, step_total_ms=round(float(np.mean(t_a)), 4),
        feasible_pts=len(v_grid), cert_1pct_pts=len(v_grid), total_pts=len(v_grid),
        max_extra=0.0, med_extra=0.0, max_cert_gap=0.0,
    )]

    # ---- B: Full-dim optimal-sampled L2 subspace (Stage 7 baseline) ----
    B_s, Q_s, FB_s, A_s, c_ms_b, b_full_calls = construct_B_sampled(arm, b, v_ends=raw + (raw.mean() - raw) * 1e-8)
    rows.append(_eval_linear_method(
        arm, n, topo, seed, 'B_sampled_L2', 'B_sampled_subspace',
        B_s, Q_s, FB_s, A_s, c_ms_b, b_full_calls, v_grid, b, refs,
    ))

    # ---- C1: Direct MultiScale Linear Subspace (L3, ZERO full nonlinear solves!) ----
    B_c1, Q_c1, FB_c1, A_c1, c_ms_c1 = construct_C_multiscale(arm, alpha=8.0)
    rows.append(_eval_linear_method(
        arm, n, topo, seed, 'C_direct_L3', 'C_multiscale_lin',
        B_c1, Q_c1, FB_c1, A_c1, c_ms_c1, 0, v_grid, b, refs,
    ))

    # ---- C2: 100% Matrix-Free Krylov Linear Subspace (L3, ZERO factorizations!) ----
    B_c2, Q_c2, FB_c2, A_c2, c_ms_c2 = construct_C_krylov_mf(arm, depth=3)
    rows.append(_eval_linear_method(
        arm, n, topo, seed, 'C_direct_L3', 'C_krylov_mf',
        B_c2, Q_c2, FB_c2, A_c2, c_ms_c2, 0, v_grid, b, refs,
    ))

    # ---- D1: Hybrid Direct Nonlinear Manifold (C_multiscale + 4 local O(E) bends, ZERO full solves!) ----
    feas = cert_ok = 0
    extras, gaps = [], []
    d_ms_l, e_ms_l, r_ms_l = [], [], []
    for v, ref in zip(v_grid, refs):
        x0, _, _, dm1, em1, _ = solve_in_linear_subspace(arm, B_c1, Q_c1, FB_c1, A_c1, float(v), b)
        x, gap, _, dm2, em2, cm2 = dual6d_local_unroll(arm, float(v), b, x_init=x0, max_steps=4, tol=0.01, check_every=0)
        fx = arm.cost(x)
        viol = max(abs(arm.y @ x), abs(arm.A[0] @ x - v), float(np.max(b - arm.A[1:] @ x)))
        is_f = (fx <= 1.0 + 1e-6 and viol < 1e-7)
        feas += int(is_f)
        cert_ok += int(is_f and gap <= 0.01 + 1e-7)
        extras.append(max(0.0, fx - ref.cost))
        gaps.append(gap)
        d_ms_l.append(dm1 + dm2)
        e_ms_l.append(em1 + em2)
        r_ms_l.append(cm2)
    rows.append(dict(
        n=n, topo=topo, seed=seed, level_tag='D_nonlin_L3', method='D_hybrid_nl',
        rank_dim=B_c1.shape[1], construct_full_calls=0, query_full_calls=0,
        construct_ms=round(c_ms_c1, 4),
        decide_ms=round(float(np.mean(d_ms_l)), 4),
        exec_ms=round(float(np.mean(e_ms_l)), 4),
        cert_ms=round(float(np.mean(r_ms_l)), 4),
        step_total_ms=round(float(np.mean(d_ms_l) + np.mean(e_ms_l) + np.mean(r_ms_l)), 4),
        feasible_pts=feas, cert_1pct_pts=cert_ok, total_pts=len(v_grid),
        max_extra=round(float(max(extras)), 6),
        med_extra=round(float(np.median(extras)), 6),
        max_cert_gap=round(float(max(gaps)), 6),
    ))

    # ---- D2: Zero-Factorization 6D-Dual Unrolled Nonlinear Operator (construct_ms=0, ZERO LU!) ----
    feas = cert_ok = 0
    extras, gaps = [], []
    d_ms_l, e_ms_l, r_ms_l = [], [], []
    for v, ref in zip(v_grid, refs):
        x, gap, _, dm, em, cm = dual6d_local_unroll(arm, float(v), b, x_init=None, max_steps=16, tol=0.01, check_every=4)
        fx = arm.cost(x)
        viol = max(abs(arm.y @ x), abs(arm.A[0] @ x - v), float(np.max(b - arm.A[1:] @ x)))
        is_f = (fx <= 1.0 + 1e-6 and viol < 1e-7)
        feas += int(is_f)
        cert_ok += int(is_f and gap <= 0.01 + 1e-7)
        extras.append(max(0.0, fx - ref.cost))
        gaps.append(gap)
        d_ms_l.append(dm)
        e_ms_l.append(em)
        r_ms_l.append(cm)
    rows.append(dict(
        n=n, topo=topo, seed=seed, level_tag='D_nonlin_L3', method='D_dual_unroll',
        rank_dim=6, construct_full_calls=0, query_full_calls=0,
        construct_ms=0.0,
        decide_ms=round(float(np.mean(d_ms_l)), 4),
        exec_ms=round(float(np.mean(e_ms_l)), 4),
        cert_ms=round(float(np.mean(r_ms_l)), 4),
        step_total_ms=round(float(np.mean(d_ms_l) + np.mean(e_ms_l) + np.mean(r_ms_l)), 4),
        feasible_pts=feas, cert_1pct_pts=cert_ok, total_pts=len(v_grid),
        max_extra=round(float(max(extras)), 6),
        med_extra=round(float(np.median(extras)), 6),
        max_cert_gap=round(float(max(gaps)), 6),
    ))
    return rows


def _eval_linear_method(arm, n, topo, seed, tag, name, B, Q, FB, A_sub, c_ms, full_calls_c, v_grid, b, refs):
    feas = cert_ok = 0
    extras, gaps = [], []
    d_ms_l, e_ms_l, r_ms_l = [], [], []
    for v, ref in zip(v_grid, refs):
        x, _, gap, dm, em, cm = solve_in_linear_subspace(arm, B, Q, FB, A_sub, float(v), b)
        if x is None:
            extras.append(9.99)
            gaps.append(9.99)
            d_ms_l.append(dm); e_ms_l.append(em); r_ms_l.append(cm)
            continue
        fx = arm.cost(x)
        viol = max(abs(arm.y @ x), abs(arm.A[0] @ x - v), float(np.max(b - arm.A[1:] @ x)))
        is_f = (fx <= 1.0 + 1e-6 and viol < 1e-7)
        feas += int(is_f)
        cert_ok += int(is_f and gap <= 0.01 + 1e-7)
        extras.append(max(0.0, fx - ref.cost))
        gaps.append(gap)
        d_ms_l.append(dm); e_ms_l.append(em); r_ms_l.append(cm)
    return dict(
        n=n, topo=topo, seed=seed, level_tag=tag, method=name,
        rank_dim=int(B.shape[1]), construct_full_calls=int(full_calls_c), query_full_calls=0,
        construct_ms=round(c_ms, 4),
        decide_ms=round(float(np.mean(d_ms_l)), 4),
        exec_ms=round(float(np.mean(e_ms_l)), 4),
        cert_ms=round(float(np.mean(r_ms_l)), 4),
        step_total_ms=round(float(np.mean(d_ms_l) + np.mean(e_ms_l) + np.mean(r_ms_l)), 4),
        feasible_pts=feas, cert_1pct_pts=cert_ok, total_pts=len(v_grid),
        max_extra=round(float(max(extras)), 6),
        med_extra=round(float(np.median(extras)), 6),
        max_cert_gap=round(float(max(gaps)), 6),
    )


def main():
    all_rows = []
    sizes = (64, 256, 512, 1024)
    topos = ('paired_ring', 'grid_2d', 'expander_d3')

    for n in sizes:
        seeds = (20,) if (n == 1024) else (20, 21)
        for topo in topos:
            for seed in seeds:
                sub = eval_envelope_case(n, topo, seed)
                all_rows.extend(sub)
                print(f'--- n={n:4d} {topo:12s} s={seed} ---', flush=True)
                for r in sub:
                    print(
                        f"  {r['method']:18s} (k={r['rank_dim']:4d}, c_full={r['construct_full_calls']:2d}): "
                        f"feas={r['feasible_pts']:2d}/11 cert1%={r['cert_1pct_pts']:2d}/11 | "
                        f"max_ex={r['max_extra']:.5f} max_gap={r['max_cert_gap']:.5f} | "
                        f"c={r['construct_ms']:6.1f}ms step={r['step_total_ms']:5.2f}ms (dec={r['decide_ms']:.2f} ex={r['exec_ms']:.2f} ct={r['cert_ms']:.2f})",
                        flush=True,
                    )
                write_csv('direct_fixed_envelope.csv', all_rows)
    print('\n[DONE] Exp 1 complete.', flush=True)


if __name__ == '__main__':
    main()
