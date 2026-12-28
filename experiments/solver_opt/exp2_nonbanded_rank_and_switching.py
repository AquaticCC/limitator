"""Stage 9 Experiment 2:
  2A. Fixed-pose certified 1%-tolerance low-rank action synthesis across all 4
      coupling topologies (chain, paired_ring, grid_2d, expander_d3) at
      n in {64, 256, 512}, testing whether action rank stays O(1) even as
      spatial separator width grows from 1 -> 2 -> sqrt(n) -> Theta(n).
  2B. High-load (98% budget) and light-load (15% budget) 5D random switching
      timing & worst-case tail latency stress test on paired_ring vs expander_d3.

Outputs:
  - nonbanded_rank.csv
  - switching_timing.csv
"""
from time import perf_counter
import numpy as np
from scipy.optimize import brentq

from model9 import (
    GraphArm, write_csv, make_arm, circles, solve_subspace_newton, reuse_step,
)


def chord_bound(l, r):
    """Exact Stage 7 certified convex-interpolation gap bound on [v_l, v_r]."""
    v, x = l
    w, z = r
    return max(0.0, x.cost - x.lower, z.cost - z.lower) + max(0.0, z.slope - x.slope) * (w - v) / 4.0


def build_atlas(arm: GraphArm, b, ends, tol=0.004, backend='splu'):
    nodes = {v: arm.optimum(v, b, backend=backend) for v, _ in ends}
    leaves = []

    def split(v, w):
        gap = chord_bound((v, nodes[v]), (w, nodes[w]))
        if gap <= tol:
            leaves.append(gap)
            return
        mid = 0.5 * (v + w)
        assert v < mid < w
        nodes[mid] = arm.optimum(mid, b, backend=backend)
        split(v, mid)
        split(mid, w)

    split(ends[0][0], ends[1][0])
    return sorted(nodes.items()), max(leaves)


def compress_newton(arm: GraphArm, b, table, tol=0.01):
    """Stage 7 certified greedy anchor subspace compression using solve_subspace_newton."""
    speeds = np.array([v for v, _ in table])
    ref = np.stack([sol.x for _, sol in table], axis=1)
    chosen = [0, len(table) - 1]
    extra = np.array([chord_bound(l, r) for l, r in zip(table, table[1:])])
    local = np.maximum(np.r_[extra, 0.0], np.r_[0.0, extra])
    history = []

    while True:
        B, R = np.linalg.qr(ref[:, chosen], mode='reduced')
        if float(np.min(np.abs(np.diag(R)))) < 1e-10:
            raise RuntimeError('dependent anchor')
        Q, FB = arm.restrict_arrays(B)
        A_sub = arm.A @ B
        M_eq, M_in = A_sub[:1], A_sub[1:]
        commands = []
        errors = []
        for i, (v, refsol) in enumerate(table):
            alpha = (v - speeds[0]) / (speeds[-1] - speeds[0])
            z = (1.0 - alpha) * R[:, 0] + alpha * R[:, 1]
            if i in chosen:
                z = R[:, chosen.index(i)]
            elif len(chosen) > 2:
                z_sol, st, _ = solve_subspace_newton(
                    Q, FB, arm.gamma, M_eq, np.array([v]), M_in, b, z_warm=z, maxiter=40,
                )
                if z_sol is not None:
                    x_try = B @ z_sol
                    if (
                        abs(float(M_eq[0] @ z_sol) - v) < 1e-9
                        and float(np.min(M_in @ z_sol - b)) > -1e-9
                        and arm.cost(x_try) < arm.cost(B @ z)
                    ):
                        z = z_sol
            x = B @ z
            viol = max(
                float(abs(arm.y @ x)),
                float(abs(arm.A[0] @ x - v)),
                float(np.max(b - arm.A[1:] @ x)),
            )
            assert viol < 1e-8, (arm.topo, arm.n, i, viol)
            errors.append(max(0.0, arm.cost(x) - refsol.cost))
            commands.append(z)
        total = np.array(errors) + local
        history.append((len(chosen), float(np.max(total))))
        if float(np.max(total)) <= tol:
            break
        new_idx = int(np.argmax(total))
        assert new_idx not in chosen
        chosen.append(new_idx)
    return B, np.array(commands), chosen, history


def quartic_share(arm: GraphArm, x):
    f = arm.cost(x)
    if f <= 1e-15:
        return 0.0
    qu, qv = arm.topo_info['qu'], arm.topo_info['qv']
    dq = x[qu] - x[qv]
    return (0.25 * arm.gamma * float(np.sum((dq * dq) ** 2))) / f


def run_nonbanded_rank():
    rows = []
    topos = ('chain', 'paired_ring', 'grid_2d', 'expander_d3')
    sizes = (64, 256, 512)
    seeds = (20, 21, 22, 23)

    for n in sizes:
        for topo in topos:
            for seed in seeds:
                t0 = perf_counter()
                q = make_arm(n, seed)
                c = circles(q, 4, seed + 200)
                arm = GraphArm(q, c, topo=topo)
                b = np.full(4, 0.008)
                bk = 'splu'
                ends, env_calls = arm.envelope(b, backend=bk)
                raw = np.array([v for v, _ in ends])
                vs = raw + (raw.mean() - raw) * 1e-8
                table, _ = build_atlas(arm, b, [(float(z), None) for z in vs], tol=0.004, backend=bk)
                B, W, chosen, history = compress_newton(arm, b, table, tol=0.01)
                build_ms = (perf_counter() - t0) * 1e3

                speeds = np.array([v for v, _ in table])
                upper = history[-1][1]
                rank = int(B.shape[1])
                lu_nnz = int(table[0][1].lin_work)
                h_nnz = arm.topo_info['csc']['nnz']

                # Independent 21-point audit across full feasible velocity interval
                worst_sample = 0.0
                max_viol = 0.0
                qshare_peak = 0.0
                for v in np.linspace(vs[0], vs[1], 21):
                    j = int(np.clip(np.searchsorted(speeds, v) - 1, 0, len(speeds) - 2))
                    alpha = (v - speeds[j]) / (speeds[j + 1] - speeds[j])
                    z = W[j] * (1.0 - alpha) + W[j + 1] * alpha
                    x = B @ z
                    best = arm.optimum(float(v), b, backend=bk)
                    f_x = arm.cost(x)
                    extra = max(0.0, f_x - best.cost)
                    viol = max(
                        float(abs(arm.y @ x)),
                        float(abs(arm.A[0] @ x - v)),
                        float(np.max(b - arm.A[1:] @ x)),
                        float(f_x - 1.0),
                    )
                    assert viol < 1e-8 and (f_x - best.lower) <= upper + 1e-7, (
                        n, topo, seed, viol, f_x - best.lower, upper
                    )
                    worst_sample = max(worst_sample, extra)
                    max_viol = max(max_viol, viol)
                    qshare_peak = max(qshare_peak, quartic_share(arm, best.x))

                rec = dict(
                    n=n, topo=topo, seed=seed, gamma=arm.gamma,
                    separator_w=arm.topo_info['separator_width_est'],
                    h_nnz=h_nnz, lu_nnz=lu_nnz, fill_ratio=round(lu_nnz / h_nnz, 3),
                    v_low=round(float(vs[0]), 6), v_high=round(float(vs[1]), 6),
                    anchors=len(table), rank=rank,
                    budget_bound=round(upper, 6),
                    worst_sample_extra=round(worst_sample, 6),
                    max_viol=max_viol,
                    quartic_share_peak=round(qshare_peak, 4),
                    build_ms=round(build_ms, 2),
                )
                rows.append(rec)
                print(
                    f"[rank] n={n:3d} {topo:12s} s={seed}: sep_w={rec['separator_w']:2d} fill={rec['fill_ratio']:5.1f}x | "
                    f"rank={rank} anchors={len(table):2d} bound={upper:.5f} worst={worst_sample:.5f} qshare={qshare_peak*100:4.1f}% ({build_ms:.0f}ms)",
                    flush=True,
                )
            write_csv('nonbanded_rank.csv', rows)
    return rows


def run_switching_timing():
    rows = []
    configs = [
        (64, 'paired_ring'),
        (64, 'expander_d3'),
        (512, 'paired_ring'),
        (512, 'expander_d3'),
    ]
    seeds = (20, 21, 22)
    steps = 48

    for level in (0.98, 0.15):
        for n, topo in configs:
            for seed in seeds:
                q = make_arm(n, seed)
                c = circles(q, 4, seed + 200)
                arm = GraphArm(q, c, topo=topo)
                rng = np.random.default_rng(5000 + seed)

                # Pre-generate the exact 48 5D requests at target budget level
                reqs = []
                for i in range(steps):
                    v0 = (-1) ** i * float(rng.uniform(0.06, 0.22))
                    b0 = rng.uniform(0.004, 0.035, 4)

                    def solve_s(sc):
                        return arm.optimum(sc * v0, sc * b0, backend='splu')

                    c1 = solve_s(1.0).cost
                    hi = np.sqrt(level / max(c1, 1e-9))
                    while solve_s(hi).cost < level:
                        hi *= 1.5
                    fac = brentq(lambda sc: solve_s(sc).cost - level, 0.0, hi, xtol=1e-11)
                    reqs.append((float(fac * v0), fac * b0))

                # Evaluate full_splu, full_pcg, and online_newton (cap=4, 8 x fb=splu, pcg)
                test_specs = [
                    ('full_splu', 'splu', 0),
                    ('full_pcg', 'pcg', 0),
                    ('online_newton', 'splu', 4),
                    ('online_newton', 'pcg', 4),
                    ('online_newton', 'splu', 8),
                    ('online_newton', 'pcg', 8),
                ]
                for method, fb, cap in test_specs:
                    pool = []
                    times = np.empty(steps, dtype=np.float64)
                    reuse_cnt = 0
                    worst_extra = 0.0
                    max_gap = 0.0
                    max_viol = 0.0
                    for i, (v, b) in enumerate(reqs):
                        t0 = perf_counter()
                        if method.startswith('full_'):
                            sol = arm.optimum(v, b, backend=fb)
                            x, f_val, gap = sol.x, sol.cost, max(0.0, sol.cost - sol.lower)
                        else:
                            trial, why, _ = reuse_step(arm, pool, v, b, 0.01, solver='newton')
                            if trial is None:
                                sol = arm.optimum(v, b, backend=fb)
                                x, f_val, gap = sol.x, sol.cost, max(0.0, sol.cost - sol.lower)
                                pool.append(x)
                                if len(pool) > cap:
                                    pool.pop(0)
                            else:
                                x, f_val, gap = trial
                                reuse_cnt += 1
                        times[i] = (perf_counter() - t0) * 1e3
                        extra = max(0.0, f_val - level)
                        viol = max(
                            float(abs(arm.y @ x)),
                            float(abs(arm.A[0] @ x - v)),
                            float(np.max(b - arm.A[1:] @ x)),
                            float(f_val - 1.0),
                        )
                        assert extra <= gap + 1e-6 and gap <= 0.01001 and viol < 1e-7, (
                            level, n, topo, method, cap, i, extra, gap, viol
                        )
                        worst_extra = max(worst_extra, extra)
                        max_gap = max(max_gap, gap)
                        max_viol = max(max_viol, viol)

                    rec = dict(
                        level=level, n=n, topo=topo, seed=seed,
                        method=method, fallback=fb, cap=cap, steps=steps,
                        reuse_cnt=reuse_cnt, reuse_pct=round(100.0 * reuse_cnt / steps, 2),
                        worst_extra=round(worst_extra, 8), max_cert_gap=round(max_gap, 8),
                        max_viol=max_viol,
                        mean_ms=round(float(np.mean(times)), 4),
                        median_ms=round(float(np.median(times)), 4),
                        p95_ms=round(float(np.percentile(times, 95)), 4),
                        p99_ms=round(float(np.percentile(times, 99)), 4),
                        max_ms=round(float(np.max(times)), 4),
                    )
                    rows.append(rec)
                # Print compact summary for this (level, n, topo, seed)
                sub = rows[-len(test_specs):]
                print(
                    f"[switch L={level:.2f}] n={n:3d} {topo:12s} s={seed} | "
                    f"splu={sub[0]['mean_ms']:5.2f} pcg={sub[1]['mean_ms']:5.2f} | "
                    f"c4/splu={sub[2]['mean_ms']:5.2f}(r={sub[2]['reuse_pct']:4.1f}%,max={sub[2]['max_ms']:5.2f}) "
                    f"c8/splu={sub[4]['mean_ms']:5.2f}(r={sub[4]['reuse_pct']:4.1f}%,max={sub[4]['max_ms']:5.2f})",
                    flush=True,
                )
            write_csv('switching_timing.csv', rows)
    return rows


if __name__ == '__main__':
    print('=== Running Stage 9 Exp 2A: Non-Banded Fixed-Pose Low-Rank Synthesis ===', flush=True)
    run_nonbanded_rank()
    print('\n=== Running Stage 9 Exp 2B: Switching 98%/15% Tail-Latency Stress ===', flush=True)
    run_switching_timing()
    print('\n[DONE] Exp 2 complete.', flush=True)
