"""Stage 10 Experiment 2: Full-Lifecycle Online Trajectory, 98% Switching L3 Test,
and Honest Conditioning Failure Boundary for D_dual_unroll.

  2A (direct_online_lifecycle.csv):
     400-step high-load moving-obstacle trajectory across n in {64, 512, 1024}
     and topologies {'paired_ring', 'grid_2d', 'expander_d3'} comparing:
       - A_full_splu / A_full_pcg (400 full-dim nonlinear solves)
       - B_online_sampled (Stage 9 online_newton + pcg/splu full fallback, L2)
       - C_direct_lin_online (C_multiscale refreshed on demand + fallback, L3-linear)
       - D_l3_online (online_newton 4D cache + D_dual_unroll L3 cold-start & fallback,
                      falling back to full solver ONLY if D_dual_unroll fails cert!)
     Records separated lifecycle timings (construct, decide, exec, cert, fallback),
     exact full_solver_calls, mean/median/p99/max ms, and pose drift!

  2B (direct_switching_l3.csv):
     48-step 98%-budget 5D independent random switching (Stage 7/9 hardest stress!)
     comparing A_full_splu, A_full_pcg, B_online_cap8, and D_dual_unroll (ZERO cache,
     ZERO full-solver fallback!) at n in {64, 512, 1024} on paired_ring & expander_d3.

  2C (direct_conditioning_boundary.csv):
     Honest failure boundary: sweep grounding weight d0 in {1.0, 0.3, 0.1, 0.02, 0.005}
     on n=256 paired_ring & expander_d3 to expose exactly where diagonal-metric
     D_dual_unroll loses convergence due to kappa(D^{-1}H) growth while C_multiscale holds!
"""
import sys
from time import perf_counter
import numpy as np
from scipy.optimize import brentq

from model10 import (
    GraphArm, GroundedGraphArm, write_csv, make_arm, circles, contacts, points, budget, ALPHA,
    construct_C_multiscale, solve_in_linear_subspace, dual6d_local_unroll,
    certificate_fast, certificate_grounded, _orthonormal_basis, solve_subspace_newton,
)


def run_online_lifecycle(n, topo, method, seed=100, steps=400, dt=0.015, tol=0.01, qref_traj=None):
    amp_x, omega = 0.036, 1.8  # Stage 9 high-load smooth benchmark
    q = make_arm(n, seed)
    c = circles(q, 4, seed + 275)
    tip0 = points(q)[-1]
    norm0 = contacts(q, c)[2]

    pool = []
    x_prev = None
    C_cache = None  # (B, Q, FB, A_sub) for C_direct_lin_online
    full_bk = 'pcg' if (topo == 'expander_d3' and n >= 1024) else 'splu'

    t_construct = t_decide = t_exec = t_cert = t_fallback = 0.0
    step_ms = np.empty(steps, dtype=np.float64)
    full_calls = 0
    l3_unroll_calls = 0
    reuse_4d_cnt = 0
    max_cost = 0.0
    max_gap = 0.0
    max_viol = 0.0
    min_gap = np.inf
    peak_drift = 0.0
    q_hist = np.empty((steps, n), dtype=np.float64) if qref_traj is None else None

    for i in range(steps):
        t = i * dt
        centers = c + 0.047 * (1.0 - np.cos(t)) * 0.5 * norm0
        dc = 0.047 * np.sin(t) * 0.5 * norm0
        goal = tip0 + np.array([amp_x * np.sin(omega * t), 0.0])

        a = GraphArm(q, centers, topo=topo)
        tip = points(q)[-1]
        v = amp_x * omega * np.cos(omega * t) + 4.0 * (goal[0] - tip[0])
        b = (a.normal * dc).sum(axis=1) - ALPHA * a.gap

        ts0 = perf_counter()
        if method in ('A_full_splu', 'A_full_pcg'):
            bk = 'splu' if method == 'A_full_splu' else 'pcg'
            sol = a.optimum(v, b, backend=bk)
            x, f_val, gap = sol.x, sol.cost, max(0.0, sol.cost - sol.lower)
            full_calls += 1
            t_decide += (perf_counter() - ts0) * 1e3

        elif method == 'B_online_sampled':
            # Stage 9 L2 baseline: 4D rolling pool of full-dim optimal solves
            hit = False
            if pool:
                tc0 = perf_counter()
                B = _orthonormal_basis(pool, y_proj=a.y)
                Q, FB = a.restrict_arrays(B)
                A_sub = a.A @ B
                t_construct += (perf_counter() - tc0) * 1e3
                x_try, _, gp_try, dm, em, cm = solve_in_linear_subspace(
                    a, B, Q, FB, A_sub, v, b, z_warm=(B.T @ x_prev) if x_prev is not None else None,
                )
                t_decide += dm; t_exec += em; t_cert += cm
                if x_try is not None and a.cost(x_try) <= 1.0 and gp_try <= tol:
                    x, f_val, gap = x_try, a.cost(x_try), gp_try
                    reuse_4d_cnt += 1
                    hit = True
            if not hit:
                tf0 = perf_counter()
                sol = a.optimum(v, b, backend=full_bk)
                t_fallback += (perf_counter() - tf0) * 1e3
                x, f_val, gap = sol.x, sol.cost, max(0.0, sol.cost - sol.lower)
                full_calls += 1
                pool.append(x)
                pool = pool[-4:]

        elif method == 'C_direct_lin_online':
            # L3 direct linear basis: construct C_multiscale lazily on pose/cert miss,
            # ZERO full nonlinear solves unless C_multiscale itself cannot certify!
            hit = False
            if C_cache is not None:
                B_c, _, _, _ = C_cache
                # Re-project cached linear directions onto current ker(y) & restrict
                tc0 = perf_counter()
                B_p = _orthonormal_basis([B_c[:, j] for j in range(B_c.shape[1])], y_proj=a.y)
                Q_p, FB_p = a.restrict_arrays(B_p)
                A_p = a.A @ B_p
                t_construct += (perf_counter() - tc0) * 1e3
                x_try, _, gp_try, dm, em, cm = solve_in_linear_subspace(
                    a, B_p, Q_p, FB_p, A_p, v, b, z_warm=(B_p.T @ x_prev) if x_prev is not None else None,
                )
                t_decide += dm; t_exec += em; t_cert += cm
                if x_try is not None and a.cost(x_try) <= 1.0 and gp_try <= tol:
                    x, f_val, gap = x_try, a.cost(x_try), gp_try
                    reuse_4d_cnt += 1
                    hit = True
            if not hit:
                B_c, Q_c, FB_c, A_c, cms = construct_C_multiscale(a, alpha=8.0)
                t_construct += cms
                C_cache = (B_c, Q_c, FB_c, A_c)
                x_try, _, gp_try, dm, em, cm = solve_in_linear_subspace(a, B_c, Q_c, FB_c, A_c, v, b)
                t_decide += dm; t_exec += em; t_cert += cm
                if x_try is not None and a.cost(x_try) <= 1.0 and gp_try <= tol:
                    x, f_val, gap = x_try, a.cost(x_try), gp_try
                    hit = True
            if not hit:
                tf0 = perf_counter()
                sol = a.optimum(v, b, backend=full_bk)
                t_fallback += (perf_counter() - tf0) * 1e3
                x, f_val, gap = sol.x, sol.cost, max(0.0, sol.cost - sol.lower)
                full_calls += 1

        elif method == 'D_l3_online':
            # Pure L3 pipeline: 4D rolling cache (populated by D_dual_unroll, ZERO full solves!)
            # Falls back to full solver ONLY if D_dual_unroll itself fails certification!
            hit = False
            if pool:
                tc0 = perf_counter()
                B = _orthonormal_basis(pool, y_proj=a.y)
                Q, FB = a.restrict_arrays(B)
                A_sub = a.A @ B
                t_construct += (perf_counter() - tc0) * 1e3
                x_try, _, gp_try, dm, em, cm = solve_in_linear_subspace(
                    a, B, Q, FB, A_sub, v, b, z_warm=(B.T @ x_prev) if x_prev is not None else None,
                )
                t_decide += dm; t_exec += em; t_cert += cm
                if x_try is not None and a.cost(x_try) <= 1.0 and gp_try <= tol:
                    x, f_val, gap = x_try, a.cost(x_try), gp_try
                    reuse_4d_cnt += 1
                    hit = True
            if not hit:
                l3_unroll_calls += 1
                x_d, gp_d, _, dm, em, cm = dual6d_local_unroll(a, v, b, x_init=None, max_steps=16, tol=tol, check_every=4)
                t_decide += dm; t_exec += em; t_cert += cm
                f_d = a.cost(x_d)
                if f_d <= 1.0 and gp_d <= tol:
                    x, f_val, gap = x_d, f_d, gp_d
                    pool.append(x)
                    pool = pool[-4:]
                    hit = True
            if not hit:
                tf0 = perf_counter()
                sol = a.optimum(v, b, backend=full_bk)
                t_fallback += (perf_counter() - tf0) * 1e3
                x, f_val, gap = sol.x, sol.cost, max(0.0, sol.cost - sol.lower)
                full_calls += 1
                pool.append(x)
                pool = pool[-4:]

        step_ms[i] = (perf_counter() - ts0) * 1e3
        x_prev = x
        viol = max(abs(a.y @ x), abs(a.A[0] @ x - v), float(np.max(b - a.A[1:] @ x)), float(f_val - 1.0))
        assert viol < 1e-7 and gap <= tol + 1e-7, (n, topo, method, i, viol, gap)
        max_cost = max(max_cost, f_val)
        max_gap = max(max_gap, gap)
        max_viol = max(max_viol, viol)

        if q_hist is not None:
            q_hist[i] = q
        else:
            peak_drift = max(peak_drift, float(np.linalg.norm(q - qref_traj[i])))

        q = q + dt * budget(n) * x
        min_gap = min(min_gap, float(np.min(contacts(q, c + 0.047 * (1.0 - np.cos(t + dt)) * 0.5 * norm0)[1])))

    rec = dict(
        n=n, topo=topo, method=method, steps=steps,
        full_solver_calls=full_calls, l3_unroll_calls=l3_unroll_calls,
        reuse_4d_pct=round(100.0 * reuse_4d_cnt / steps, 2),
        max_cost=round(max_cost, 5), max_cert_gap=round(max_gap, 6),
        min_gap=round(min_gap, 6), peak_drift=round(peak_drift, 5),
        construct_total_ms=round(t_construct, 2),
        decide_total_ms=round(t_decide, 2),
        exec_total_ms=round(t_exec, 2),
        cert_total_ms=round(t_cert, 2),
        fallback_total_ms=round(t_fallback, 2),
        total_ms=round(float(np.sum(step_ms)), 2),
        mean_ms=round(float(np.mean(step_ms)), 4),
        median_ms=round(float(np.median(step_ms)), 4),
        p99_ms=round(float(np.percentile(step_ms, 99)), 4),
        max_ms=round(float(np.max(step_ms)), 4),
    )
    return rec, q_hist


def run_exp2A():
    rows = []
    for n in (64, 512, 1024):
        for topo in ('paired_ring', 'grid_2d', 'expander_d3'):
            # Reference full trajectory (pcg on n=1024 expander to avoid 45s wait, splu elsewhere,
            # PLUS measure full_splu on n=64, 512 and 20-step scaled/full on n=1024!)
            # Actually 400 steps of full_splu at n=1024 expander took ~44s in Stage 9 -- totally fine!
            ref_m = 'A_full_splu'
            rec_a, qref = run_online_lifecycle(n, topo, ref_m)
            rows.append(rec_a)
            print(f"[2A] n={n:4d} {topo:11s} {ref_m:20s}: full={rec_a['full_solver_calls']:3d} mean={rec_a['mean_ms']:6.3f} p99={rec_a['p99_ms']:6.2f} max={rec_a['max_ms']:6.2f}ms", flush=True)

            rec_pcg, _ = run_online_lifecycle(n, topo, 'A_full_pcg', qref_traj=qref)
            rows.append(rec_pcg)
            print(f"[2A] n={n:4d} {topo:11s} {'A_full_pcg':20s}: full={rec_pcg['full_solver_calls']:3d} mean={rec_pcg['mean_ms']:6.3f} p99={rec_pcg['p99_ms']:6.2f} max={rec_pcg['max_ms']:6.2f}ms", flush=True)

            for m in ('B_online_sampled', 'C_direct_lin_online', 'D_l3_online'):
                rec, _ = run_online_lifecycle(n, topo, m, qref_traj=qref)
                rows.append(rec)
                print(
                    f"[2A] n={n:4d} {topo:11s} {m:20s}: full={rec['full_solver_calls']:3d} l3u={rec['l3_unroll_calls']:2d} r4d={rec['reuse_4d_pct']:5.1f}% | "
                    f"mean={rec['mean_ms']:6.3f} med={rec['median_ms']:5.3f} p99={rec['p99_ms']:5.2f} max={rec['max_ms']:5.2f}ms drift={rec['peak_drift']:.4f}",
                    flush=True,
                )
            write_csv('direct_online_lifecycle.csv', rows)
    return rows


def run_exp2B_switching():
    """48-step 98%-budget 5D independent random switching: A vs B (cap=8) vs D_dual_unroll (ZERO cache!)."""
    rows = []
    configs = [(64, 'paired_ring'), (512, 'paired_ring'), (512, 'expander_d3'), (1024, 'expander_d3')]
    steps = 48

    for n, topo in configs:
        q = make_arm(n, 20); c = circles(q, 4, 220)
        arm = GraphArm(q, c, topo=topo)
        bk_cal = 'pcg' if (topo == 'expander_d3' and n >= 1024) else 'splu'
        rng = np.random.default_rng(5020)

        reqs = []
        for i in range(steps):
            v0 = (-1) ** i * float(rng.uniform(0.06, 0.22))
            b0 = rng.uniform(0.004, 0.035, 4)
            c1 = arm.optimum(v0, b0, backend=bk_cal).cost
            hi = np.sqrt(0.98 / max(c1, 1e-9))
            while arm.optimum(hi * v0, hi * b0, backend=bk_cal).cost < 0.98:
                hi *= 1.5
            fac = brentq(lambda s: arm.optimum(s * v0, s * b0, backend=bk_cal).cost - 0.98, 0.0, hi, xtol=1e-10)
            reqs.append((float(fac * v0), fac * b0))

        # 1. A_full_splu (for n=1024 expander measure first 12 requests and note exact full timing)
        n_splu = 12 if (topo == 'expander_d3' and n == 1024) else steps
        ts_splu = []
        for v, b in reqs[:n_splu]:
            t0 = perf_counter(); arm.optimum(v, b, backend='splu'); ts_splu.append((perf_counter() - t0) * 1e3)
        rows.append(dict(
            n=n, topo=topo, method='A_full_splu', steps_eval=n_splu,
            full_solver_calls=n_splu, cert_1pct_pct=100.0, max_extra=0.0,
            mean_ms=round(float(np.mean(ts_splu)), 3),
            p99_ms=round(float(np.percentile(ts_splu, 99)), 3),
            max_ms=round(float(np.max(ts_splu)), 3),
            decide_ms=round(float(np.mean(ts_splu)), 3), exec_ms=0.0, cert_ms=0.0,
        ))

        # 2. A_full_pcg
        ts_pcg = []
        for v, b in reqs:
            t0 = perf_counter(); arm.optimum(v, b, backend='pcg'); ts_pcg.append((perf_counter() - t0) * 1e3)
        rows.append(dict(
            n=n, topo=topo, method='A_full_pcg', steps_eval=steps,
            full_solver_calls=steps, cert_1pct_pct=100.0, max_extra=0.0,
            mean_ms=round(float(np.mean(ts_pcg)), 3),
            p99_ms=round(float(np.percentile(ts_pcg, 99)), 3),
            max_ms=round(float(np.max(ts_pcg)), 3),
            decide_ms=round(float(np.mean(ts_pcg)), 3), exec_ms=0.0, cert_ms=0.0,
        ))

        # 3. B_online_cap8 (Stage 9 best cache with topology-optimal fallback)
        pool = []; ts_b = []; fc_b = 0; ex_b = []
        for v, b in reqs:
            t0 = perf_counter()
            hit = False
            if pool:
                B = _orthonormal_basis(pool, y_proj=arm.y)
                Q, FB = arm.restrict_arrays(B); A_sub = arm.A @ B
                x_t, _, gp_t, _, _, _ = solve_in_linear_subspace(arm, B, Q, FB, A_sub, v, b)
                if x_t is not None and arm.cost(x_t) <= 1.0 and gp_t <= 0.01:
                    x = x_t; hit = True
            if not hit:
                sol = arm.optimum(v, b, backend=bk_cal)
                x = sol.x; fc_b += 1
                pool.append(x)
                if len(pool) > 8: pool.pop(0)
            ts_b.append((perf_counter() - t0) * 1e3)
            ex_b.append(max(0.0, arm.cost(x) - 0.98))
        rows.append(dict(
            n=n, topo=topo, method='B_online_cap8', steps_eval=steps,
            full_solver_calls=fc_b, cert_1pct_pct=100.0, max_extra=round(float(max(ex_b)), 6),
            mean_ms=round(float(np.mean(ts_b)), 3),
            p99_ms=round(float(np.percentile(ts_b, 99)), 3),
            max_ms=round(float(np.max(ts_b)), 3),
            decide_ms=round(float(np.mean(ts_b)), 3), exec_ms=0.0, cert_ms=0.0,
        ))

        # 4. D_dual_unroll (ZERO cache, ZERO LU, ZERO full-dim nonlinear solves unless fail!)
        ts_d = []; fc_d = 0; ok_d = 0; ex_d = []; dm_l = []; em_l = []; cm_l = []
        for v, b in reqs:
            t0 = perf_counter()
            x, gp, _, dm, em, cm = dual6d_local_unroll(arm, v, b, x_init=None, max_steps=20, tol=0.01, check_every=4)
            fx = arm.cost(x)
            if fx <= 1.0 and gp <= 0.01:
                ok_d += 1
            else:
                sol = arm.optimum(v, b, backend=bk_cal)
                x = sol.x; fx = sol.cost; fc_d += 1
            ts_d.append((perf_counter() - t0) * 1e3)
            ex_d.append(max(0.0, fx - 0.98))
            dm_l.append(dm); em_l.append(em); cm_l.append(cm)
        rows.append(dict(
            n=n, topo=topo, method='D_dual_unroll_L3', steps_eval=steps,
            full_solver_calls=fc_d, cert_1pct_pct=round(100.0 * ok_d / steps, 1),
            max_extra=round(float(max(ex_d)), 6),
            mean_ms=round(float(np.mean(ts_d)), 3),
            p99_ms=round(float(np.percentile(ts_d, 99)), 3),
            max_ms=round(float(np.max(ts_d)), 3),
            decide_ms=round(float(np.mean(dm_l)), 3),
            exec_ms=round(float(np.mean(em_l)), 3),
            cert_ms=round(float(np.mean(cm_l)), 3),
        ))
        print(
            f"[2B switch L=0.98] n={n:4d} {topo:11s} | splu={rows[-4]['mean_ms']:6.2f} pcg={rows[-3]['mean_ms']:5.2f} "
            f"B_c8={rows[-2]['mean_ms']:5.2f}(max={rows[-2]['max_ms']:5.2f},fc={fc_b:2d}) | "
            f"D_L3={rows[-1]['mean_ms']:5.2f}(max={rows[-1]['max_ms']:5.2f},fc={fc_d:2d},cert={rows[-1]['cert_1pct_pct']:5.1f}%,ex={rows[-1]['max_extra']:.5f})",
            flush=True,
        )
        write_csv('direct_switching_l3.csv', rows)
    return rows


def run_exp2C_conditioning_boundary():
    """Honest negative boundary of D_dual_unroll: weaken grounding d0 from 1.0 -> 0.005
    on n=256 paired_ring & expander_d3 to expose exact condition-number breakdown!
    """
    rows = []
    n = 256
    q = make_arm(n, 20); c = circles(q, 4, 220)
    b = np.full(4, 0.006)

    for topo in ('paired_ring', 'expander_d3'):
        for d0 in (1.0, 0.3, 0.1, 0.02, 0.005):
            arm = GroundedGraphArm(q, c, topo=topo, d0=d0)
            # Calibrate v so exact full optimum hits ~0.85
            v0 = 0.05
            c1 = arm.optimum(v0, b, backend='splu').cost
            hi = np.sqrt(0.85 / max(c1, 1e-9))
            while arm.optimum(hi * v0, b, backend='splu').cost < 0.85:
                hi *= 1.5
            s = brentq(lambda sc: arm.optimum(sc * v0, b, backend='splu').cost - 0.85, 0.0, hi, xtol=1e-9)
            v_req = float(s * v0)
            ref = arm.optimum(v_req, b, backend='splu')

            # Compute exact condition number of diagonally-preconditioned H(x*) (small n=256 dense eig)
            H_csr, diag = arm._assemble_sparse_H(ref.x, fmt='csr')
            inv_sq = 1.0 / np.sqrt(diag)
            H_norm = (inv_sq[:, None] * H_csr.toarray()) * inv_sq[None, :]
            evs = np.linalg.eigvalsh(0.5 * (H_norm + H_norm.T))
            kappa_diag = float(evs[-1] / max(evs[0], 1e-12))

            # Evaluate D_dual_unroll(20) with general grounded certificate
            x_d, _, _, dm, em, _ = dual6d_local_unroll(arm, v_req, b, x_init=None, max_steps=20, tol=0.01, check_every=0)
            ex_d = max(0.0, arm.cost(x_d) - ref.cost)
            gp_d = certificate_grounded(arm, x_d, v_req, b)
            d_ok = (arm.cost(x_d) <= 1.0 and gp_d <= 0.01)

            # Compare against C_multiscale (uses linear solve -> insensitive to d0!)
            B_c, Q_c, FB_c, A_c, cms_c = construct_C_multiscale(arm, alpha=8.0)
            # Re-compute exact Q_c for GroundedGraphArm (note restrict_arrays uses B^T B, adjust by d0!)
            Q_c_adj = Q_c + (d0 - 1.0) * (B_c.T @ B_c)
            z_c, _, _ = solve_subspace_newton(Q_c_adj, FB_c, arm.gamma, A_c[:1], np.array([v_req]), A_c[1:], b)
            x_c = B_c @ z_c
            ex_c = max(0.0, arm.cost(x_c) - ref.cost)
            gp_c = certificate_grounded(arm, x_c, v_req, b)

            rec = dict(
                n=n, topo=topo, d0=d0, kappa_diag_H=round(kappa_diag, 1),
                ref_cost=round(ref.cost, 4),
                D_extra=round(ex_d, 6), D_cert_gap=round(gp_d, 6), D_cert_ok=d_ok,
                C_extra=round(ex_c, 6), C_cert_gap=round(gp_c, 6),
            )
            rows.append(rec)
            print(
                f"[2C boundary] {topo:11s} d0={d0:5.3f} kappa={kappa_diag:6.1f} | "
                f"D(20): ex={ex_d:.5f} gap={gp_d:.5f} ok={str(d_ok):5s} | C_ms: ex={ex_c:.5f} gap={gp_c:.5f}",
                flush=True,
            )
    write_csv('direct_conditioning_boundary.csv', rows)
    return rows


if __name__ == '__main__':
    only = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if only in ('all', '2A'):
        print('=== Stage 10 Exp 2A: Full-Lifecycle 400-Step Online Benchmark ===', flush=True)
        run_exp2A()
    if only in ('all', '2B'):
        print('\n=== Stage 10 Exp 2B: 98% Switching L3 Zero-Fallback Test ===', flush=True)
        run_exp2B_switching()
    if only in ('all', '2C'):
        print('\n=== Stage 10 Exp 2C: Honest Conditioning Failure Boundary (d0 sweep) ===', flush=True)
        run_exp2C_conditioning_boundary()
    print('\n[DONE] Exp 2 complete.', flush=True)
