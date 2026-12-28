"""Stage 9 Experiment 1: Matched-load single-pose & 400-step trajectory benchmarks
across four coupling topologies (chain, paired_ring, grid_2d, expander_d3)
and DOF scales n in {64, 256, 512, 1024} under constant-nonlinearity gamma(n).

Outputs:
  - topology_single_solve.csv
  - topology_trajectories.csv
"""
from time import perf_counter
import numpy as np
from scipy.optimize import brentq

from model9 import (
    GraphArm, write_csv, make_arm, circles, contacts, points, budget, ALPHA,
    reuse_step,
)


def quartic_share(arm: GraphArm, x):
    f = arm.cost(x)
    if f <= 1e-15:
        return 0.0
    qu, qv = arm.topo_info['qu'], arm.topo_info['qv']
    dq = x[qu] - x[qv]
    q_term = 0.25 * arm.gamma * float(np.sum((dq * dq) ** 2))
    return q_term / f


def matched_load_request(arm: GraphArm, target_cost=0.85, backend='splu'):
    """Scale a fixed direction (v0, b0) by brentq so exact full optimum hits target_cost."""
    v0 = 0.08
    b0 = np.full(4, 0.005)
    c1 = arm.optimum(v0, b0, backend=backend).cost
    hi = np.sqrt(target_cost / max(c1, 1e-9))
    while arm.optimum(hi * v0, hi * b0, backend=backend).cost < target_cost:
        hi *= 1.5
    s = brentq(lambda sc: arm.optimum(sc * v0, sc * b0, backend=backend).cost - target_cost,
               0.0, hi, xtol=1e-10)
    return float(s * v0), s * b0


def run_single_solve_bench():
    rows = []
    topos = ('chain', 'paired_ring', 'grid_2d', 'expander_d3')
    sizes = (64, 256, 512, 1024)
    seeds = (100, 101, 102)

    for n in sizes:
        for topo in topos:
            for seed in seeds:
                q = make_arm(n, seed)
                c = circles(q, 4, seed + 275)
                arm = GraphArm(q, c, topo=topo)
                cal_bk = 'pcg' if (topo == 'expander_d3' and n >= 1024) else 'splu'
                v_req, b_req = matched_load_request(arm, target_cost=0.85, backend=cal_bk)

                # Warmup and timed repeats
                n_rep = 3 if (topo == 'expander_d3' and n == 1024) else 5

                # 1. SPLU
                _ = arm.optimum(v_req, b_req, backend='splu')
                t0 = perf_counter()
                for _ in range(n_rep):
                    res_splu = arm.optimum(v_req, b_req, backend='splu')
                splu_ms = (perf_counter() - t0) / n_rep * 1e3

                # 2. Block Jacobi-PCG
                _ = arm.optimum(v_req, b_req, backend='pcg')
                t0 = perf_counter()
                for _ in range(n_rep):
                    res_pcg = arm.optimum(v_req, b_req, backend='pcg')
                pcg_ms = (perf_counter() - t0) / n_rep * 1e3
                pcg_diff_x = float(np.linalg.norm(res_splu.x - res_pcg.x))
                pcg_diff_cost = abs(res_splu.cost - res_pcg.cost)
                assert pcg_diff_x < 1e-8 and pcg_diff_cost < 1e-9, (n, topo, seed, pcg_diff_x)

                # 3. Banded (only where physically supported: chain & paired_ring)
                band_ms = ''
                if topo in ('chain', 'paired_ring'):
                    _ = arm.optimum(v_req, b_req, backend='band')
                    t0 = perf_counter()
                    for _ in range(n_rep):
                        res_band = arm.optimum(v_req, b_req, backend='band')
                    band_ms = round((perf_counter() - t0) / n_rep * 1e3, 4)
                    assert np.linalg.norm(res_splu.x - res_band.x) < 1e-9

                # 4. 4D action subspace reuse step: SLSQP vs Newton (with warm start & realistic nearby pool)
                pool = [
                    arm.optimum(v_req * s, b_req * abs(s), backend=cal_bk).x
                    for s in (-0.95, 0.40, 0.75, 1.02)
                ]
                x_prev = pool[2]
                sub_rep = 25
                trial_s, why_s, rk_s = reuse_step(arm, pool, v_req, b_req, 0.05, solver='slsqp')
                trial_n, why_n, rk_n = reuse_step(arm, pool, v_req, b_req, 0.05, solver='newton', x_prev=x_prev)
                assert why_s == 'reuse' and why_n == 'reuse', (n, topo, seed, why_s, why_n)
                assert abs(trial_n[1] - trial_s[1]) < 1e-8

                t0 = perf_counter()
                for _ in range(sub_rep):
                    reuse_step(arm, pool, v_req, b_req, 0.05, solver='slsqp')
                slsqp_ms = (perf_counter() - t0) / sub_rep * 1e3

                t0 = perf_counter()
                for _ in range(sub_rep):
                    reuse_step(arm, pool, v_req, b_req, 0.05, solver='newton', x_prev=x_prev)
                newton_ms = (perf_counter() - t0) / sub_rep * 1e3

                h_nnz = arm.topo_info['csc']['nnz']
                lu_nnz = res_splu.lin_work
                fill_ratio = lu_nnz / h_nnz
                q_share = quartic_share(arm, res_splu.x)

                rec = dict(
                    n=n, topo=topo, seed=seed, gamma=arm.gamma,
                    n_unique_edges=arm.topo_info['n_unique_edges'],
                    separator_w=arm.topo_info['separator_width_est'],
                    h_nnz=h_nnz, lu_nnz=lu_nnz, fill_ratio=round(fill_ratio, 3),
                    cost=round(res_splu.cost, 6), quartic_share=round(q_share, 4),
                    newton_iters=res_splu.iterations, pcg_iters=res_pcg.lin_work,
                    pcg_diff_x=pcg_diff_x,
                    splu_ms=round(splu_ms, 4),
                    pcg_ms=round(pcg_ms, 4),
                    band_ms=band_ms,
                    slsqp_reuse_ms=round(slsqp_ms, 4),
                    newton_reuse_ms=round(newton_ms, 4),
                    newton_cost_diff=trial_n[1] - trial_s[1],
                    speedup_vs_slsqp=round(slsqp_ms / newton_ms, 2),
                    speedup_vs_pcg=round(pcg_ms / newton_ms, 2),
                    speedup_vs_splu=round(splu_ms / newton_ms, 2),
                )
                rows.append(rec)
                print(
                    f"[single] n={n:4d} {topo:12s} s={seed}: fill={fill_ratio:5.1f}x | "
                    f"splu={splu_ms:6.2f} pcg={pcg_ms:5.2f} band={str(band_ms):>6s} | "
                    f"slsqp={slsqp_ms:.3f} newt={newton_ms:.3f}ms ({slsqp_ms/newton_ms:.1f}x slsqp, {splu_ms/newton_ms:.1f}x splu)",
                    flush=True,
                )
    write_csv('topology_single_solve.csv', rows)
    return rows


def run_trajectory(n, topo, seed, method, fallback='splu', load_mode='nominal',
                   steps=400, dt=0.015, tol=0.01, cap=4, qref_traj=None):
    """Run one 400-step moving-obstacle trajectory and measure exact wall-clock latency distribution."""
    amp_x, omega = (0.025, 1.0) if load_mode == 'nominal' else (0.036, 1.8)
    q = make_arm(n, seed)
    c = circles(q, 4, seed + 275)
    tip0 = points(q)[-1]
    norm0 = contacts(q, c)[2]

    pool = []
    x_prev = None
    times = np.empty(steps, dtype=np.float64)
    reuse_cnt = 0
    max_cost = 0.0
    max_cert_gap = 0.0
    max_viol = 0.0
    min_gap = np.inf
    peak_track = 0.0
    peak_drift = 0.0
    worst_extra = 0.0
    q_hist = np.empty((steps, n), dtype=np.float64) if qref_traj is None else None

    audit_stride = 20 if n >= 512 else 10
    audit_bk = 'pcg' if (topo == 'expander_d3' and n >= 1024) else 'splu'
    max_gap_state = None
    h_nnz = None
    lu_nnz_last = 0

    for i in range(steps):
        t = i * dt
        centers = c + 0.047 * (1.0 - np.cos(t)) * 0.5 * norm0
        dc = 0.047 * np.sin(t) * 0.5 * norm0
        goal = tip0 + np.array([amp_x * np.sin(omega * t), 0.0])

        a = GraphArm(q, centers, topo=topo)
        if h_nnz is None:
            h_nnz = a.topo_info['csc']['nnz']
        tip = points(q)[-1]
        v = amp_x * omega * np.cos(omega * t) + 4.0 * (goal[0] - tip[0])
        b = (a.normal * dc).sum(axis=1) - ALPHA * a.gap

        t0 = perf_counter()
        if method.startswith('full_'):
            bk = method.split('_', 1)[1]
            sol = a.optimum(v, b, backend=bk)
            x, f_val, gap = sol.x, sol.cost, max(0.0, sol.cost - sol.lower)
            if bk == 'splu':
                lu_nnz_last = sol.lin_work
        else:
            sub_solver = 'newton' if method == 'online_newton' else 'slsqp'
            trial, why, _ = reuse_step(
                a, pool, v, b, tol, solver=sub_solver,
                x_prev=x_prev if sub_solver == 'newton' else None,
            )
            if trial is None:
                sol = a.optimum(v, b, backend=fallback)
                x, f_val, gap = sol.x, sol.cost, max(0.0, sol.cost - sol.lower)
                if fallback == 'splu':
                    lu_nnz_last = sol.lin_work
                pool.append(x)
                pool = pool[-cap:]
            else:
                x, f_val, gap = trial
                reuse_cnt += 1
        times[i] = (perf_counter() - t0) * 1e3
        x_prev = x

        viol = max(
            float(abs(a.y @ x)),
            float(abs(a.A[0] @ x - v)),
            float(np.max(b - a.A[1:] @ x)),
            float(f_val - 1.0),
        )
        assert viol < 1e-7 and gap <= tol + 1e-7, (n, topo, method, i, viol, gap)

        # Outside timed block: shadow exact audit on strided steps + worst-gap step
        if method.startswith('online_'):
            if i % audit_stride == 0:
                aud = a.optimum(v, b, backend=audit_bk)
                extra = f_val - aud.cost
                assert extra <= gap + 1e-7, (extra, gap)
                worst_extra = max(worst_extra, max(0.0, extra))
            if gap > max_cert_gap:
                max_gap_state = (q.copy(), centers.copy(), v, b.copy(), f_val, gap)

        max_cost = max(max_cost, f_val)
        max_cert_gap = max(max_cert_gap, gap)
        max_viol = max(max_viol, viol)

        if q_hist is not None:
            q_hist[i] = q
        else:
            peak_drift = max(peak_drift, float(np.linalg.norm(q - qref_traj[i])))

        q = q + dt * budget(n) * x
        tip_next = points(q)[-1]
        peak_track = max(peak_track, float(np.linalg.norm(tip_next - (tip0 + np.array([amp_x * np.sin(omega * (t + dt)), 0.0])))))
        gap_after = float(np.min(contacts(q, c + 0.047 * (1.0 - np.cos(t + dt)) * 0.5 * norm0)[1]))
        min_gap = min(min_gap, gap_after)

    if max_gap_state is not None:
        qm, cm, vm, bm, fm, gm = max_gap_state
        am = GraphArm(qm, cm, topo=topo)
        aud = am.optimum(vm, bm, backend=audit_bk)
        extra = fm - aud.cost
        assert extra <= gm + 1e-7, (extra, gm)
        worst_extra = max(worst_extra, max(0.0, extra))

    rec = dict(
        n=n, topo=topo, load_mode=load_mode, seed=seed,
        method=method, fallback=fallback if method.startswith('online_') else method.split('_', 1)[1],
        steps=steps, reuse_cnt=reuse_cnt, reuse_pct=round(100.0 * reuse_cnt / steps, 2),
        fallback_cnt=steps - reuse_cnt if method.startswith('online_') else steps,
        max_cost=round(max_cost, 6), worst_extra=round(worst_extra, 8),
        max_cert_gap=round(max_cert_gap, 8), max_viol=max_viol,
        min_gap=round(min_gap, 6), peak_tracking=round(peak_track, 6),
        peak_drift=round(peak_drift, 6),
        mean_ms=round(float(np.mean(times)), 4),
        median_ms=round(float(np.median(times)), 4),
        p95_ms=round(float(np.percentile(times, 95)), 4),
        p99_ms=round(float(np.percentile(times, 99)), 4),
        max_ms=round(float(np.max(times)), 4),
        total_ms=round(float(np.sum(times)), 2),
        separator_w=a.topo_info['separator_width_est'],
        h_nnz=h_nnz, lu_nnz=lu_nnz_last,
    )
    return rec, q_hist


def run_trajectory_bench():
    rows = []
    topos = ('chain', 'paired_ring', 'grid_2d', 'expander_d3')
    sizes = (64, 256, 512, 1024)

    for load_mode in ('nominal', 'highload'):
        for n in sizes:
            for topo in topos:
                seed = 100
                # Reference full trajectory: splu everywhere (for exact timing & q_ref)
                rec_splu, qref = run_trajectory(n, topo, seed, 'full_splu', load_mode=load_mode)
                rows.append(rec_splu)
                print(
                    f"[traj {load_mode:8s}] n={n:4d} {topo:12s} full_splu        : "
                    f"mean={rec_splu['mean_ms']:6.3f} med={rec_splu['median_ms']:6.3f} p99={rec_splu['p99_ms']:6.2f} max={rec_splu['max_ms']:6.2f}ms maxF={rec_splu['max_cost']:.3f}",
                    flush=True,
                )

                # Block Jacobi-PCG baseline
                rec_pcg, _ = run_trajectory(n, topo, seed, 'full_pcg', load_mode=load_mode, qref_traj=qref)
                rows.append(rec_pcg)
                print(
                    f"[traj {load_mode:8s}] n={n:4d} {topo:12s} full_pcg         : "
                    f"mean={rec_pcg['mean_ms']:6.3f} med={rec_pcg['median_ms']:6.3f} p99={rec_pcg['p99_ms']:6.2f} max={rec_pcg['max_ms']:6.2f}ms drift={rec_pcg['peak_drift']:.2e}",
                    flush=True,
                )

                # Banded baseline where supported
                if topo in ('chain', 'paired_ring'):
                    rec_band, _ = run_trajectory(n, topo, seed, 'full_band', load_mode=load_mode, qref_traj=qref)
                    rows.append(rec_band)
                    print(
                        f"[traj {load_mode:8s}] n={n:4d} {topo:12s} full_band        : "
                        f"mean={rec_band['mean_ms']:6.3f} med={rec_band['median_ms']:6.3f} p99={rec_band['p99_ms']:6.2f} max={rec_band['max_ms']:6.2f}ms",
                        flush=True,
                    )

                # Stage 7 online_slsqp (with topology-matched fallback: pcg on n=1024 expander else splu)
                smart_fb = 'pcg' if (topo == 'expander_d3' and n >= 1024) else 'splu'
                rec_slsqp, _ = run_trajectory(
                    n, topo, seed, 'online_slsqp', fallback=smart_fb,
                    load_mode=load_mode, qref_traj=qref,
                )
                rows.append(rec_slsqp)
                print(
                    f"[traj {load_mode:8s}] n={n:4d} {topo:12s} online_slsqp/{smart_fb:4s}: "
                    f"mean={rec_slsqp['mean_ms']:6.3f} med={rec_slsqp['median_ms']:6.3f} p99={rec_slsqp['p99_ms']:6.2f} max={rec_slsqp['max_ms']:6.2f}ms reuse={rec_slsqp['reuse_pct']:5.1f}% drift={rec_slsqp['peak_drift']:.4f}",
                    flush=True,
                )

                # Stage 9 online_newton with splu fallback
                rec_ns, _ = run_trajectory(
                    n, topo, seed, 'online_newton', fallback='splu',
                    load_mode=load_mode, qref_traj=qref,
                )
                rows.append(rec_ns)
                print(
                    f"[traj {load_mode:8s}] n={n:4d} {topo:12s} online_newt/splu : "
                    f"mean={rec_ns['mean_ms']:6.3f} med={rec_ns['median_ms']:6.3f} p99={rec_ns['p99_ms']:6.2f} max={rec_ns['max_ms']:6.2f}ms reuse={rec_ns['reuse_pct']:5.1f}% drift={rec_ns['peak_drift']:.4f}",
                    flush=True,
                )

                # Stage 9 online_newton with pcg fallback (explicit worst-case tail comparison!)
                rec_np, _ = run_trajectory(
                    n, topo, seed, 'online_newton', fallback='pcg',
                    load_mode=load_mode, qref_traj=qref,
                )
                rows.append(rec_np)
                print(
                    f"[traj {load_mode:8s}] n={n:4d} {topo:12s} online_newt/pcg  : "
                    f"mean={rec_np['mean_ms']:6.3f} med={rec_np['median_ms']:6.3f} p99={rec_np['p99_ms']:6.2f} max={rec_np['max_ms']:6.2f}ms reuse={rec_np['reuse_pct']:5.1f}% drift={rec_np['peak_drift']:.4f}",
                    flush=True,
                )

                write_csv('topology_trajectories.csv', rows)
    return rows


if __name__ == '__main__':
    print('=== Running Stage 9 Exp 1A: Matched-Load Single-Pose Benchmark ===', flush=True)
    run_single_solve_bench()
    print('\n=== Running Stage 9 Exp 1B: 400-Step Smooth Trajectory Benchmark ===', flush=True)
    run_trajectory_bench()
    print('\n[DONE] Exp 1 complete.', flush=True)
