"""Stage 9 Experiment 3: Plug lightweight online_newton into Stage 8's exact
two-phase topological bifurcation loop (adaptive_eps) on both:
  - paired_ring (exact parity check vs Stage 8 banded/SLSQP, n=64, 256)
  - expander_d3 (non-banded coupling where Stage 8 banded solver cannot run, n=64, 256)

Outputs:
  - stage8_fast_compare.csv
"""
from time import perf_counter
import sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'bifurcation'))

from model8 import Scene8, pt_jac_x, active_indep_contacts
from model9 import GraphArm, write_csv, points, budget, contacts, reuse_step


def run_two_phase_stage9(sc: Scene8, topo: str, P: float, branch_sign: float,
                         side: float = +1.0, x_target: float = 0.72,
                         mode: str = 'online_newton', fallback: str = 'splu',
                         eps: float = 0.05, cap: int = 4, d_cap: float = 0.008,
                         eps_min: float = 1e-4):
    """Exact Stage 8 two-phase closed-loop bifurcation controller using GraphArm."""
    q = sc.q0.copy()
    yH = sc.yH
    k_mid = sc.n // 2 - 1
    steps1 = int(round(sc.T1 / sc.dt1))
    steps2 = int(round(sc.T2 / sc.dt2))
    centers, radii = sc.barrier

    pool = []
    x_prev = None
    max_c1, max_c2 = 0.0, 0.0
    min_g2 = np.inf
    reuse1, reuse2 = 0, 0
    drift_bound = 0.0
    prev_cost = 0.0
    times1 = np.empty(steps1, dtype=np.float64)
    times2 = np.empty(steps2, dtype=np.float64)
    failed = False

    # ---------------- Phase 1: pre-closure steering ----------------
    for i in range(steps1):
        t = i * sc.dt1
        u = np.clip(t / sc.T1, 0.0, 1.0)
        s = 3.0 * u * u - 2.0 * u * u * u
        ds = (6.0 * u - 6.0 * u * u) / sc.T1
        x_end = side * x_target
        eg = s * x_end
        veg = ds * x_end

        p = points(q)
        tip = p[-1]
        vx = 4.0 * (0.0 - tip[0])
        vy = 4.0 * (yH - tip[1])
        C_rows = np.array([side * pt_jac_x(q, k_mid)])
        a = GraphArm(q, topo=topo, gamma=sc.gamma, C_rows=C_rows)
        b = np.array([side * (veg + 3.0 * (eg - p[k_mid, 0]))])

        m_bud = max(0.0, 1.0 - prev_cost)
        drift_factor = max(0.0, 1.0 - drift_bound / d_cap)
        eps_now = float(np.clip(eps * (m_bud ** 2) * drift_factor, eps_min, eps))

        t0 = perf_counter()
        if mode.startswith('full_'):
            bk = mode.split('_', 1)[1]
            sol = a.optimum(vx, b, vy=vy, backend=bk)
            x, f_val, gap = sol.x, sol.cost, max(0.0, sol.cost - sol.lower)
        else:
            sub_solver = 'newton' if mode == 'online_newton' else 'slsqp'
            trial, _, _ = reuse_step(
                a, pool, vx, b, eps_now, solver=sub_solver, vy=vy,
                x_prev=x_prev if sub_solver == 'newton' else None,
            )
            if trial is not None:
                x, f_val, gap = trial
                reuse1 += 1
                drift_bound += sc.dt1 * budget(sc.n) * np.sqrt(gap)
            else:
                sol = a.optimum(vx, b, vy=vy, backend=fallback)
                x, f_val, gap = sol.x, sol.cost, max(0.0, sol.cost - sol.lower)
                pool.append(x)
                pool = pool[-cap:]
        times1[i] = (perf_counter() - t0) * 1e3
        x_prev = x
        prev_cost = f_val
        max_c1 = max(max_c1, f_val)
        if f_val > 1.0 + 1e-8:
            failed = True
            times1 = times1[:i + 1]
            break
        q = q + sc.dt1 * budget(sc.n) * x

    _, g_raw, _, _ = contacts(q, centers)
    min_g1 = float(np.min(g_raw + 0.055 - radii))
    if min_g1 < 0.0:
        failed = True

    # ---------------- Phase 2: post-closure branch execution ----------------
    pool = []
    x_prev = None
    prev_cost = 0.0
    n_done2 = 0
    if not failed:
        for i in range(steps2):
            u = i / steps2
            x_g = branch_sign * P * (3.0 * u * u - 2.0 * u * u * u)
            vx_ff = branch_sign * P * (6.0 * u - 6.0 * u * u) / sc.T2

            C_act, g_act, g_all, _ = active_indep_contacts(q, centers, radii)
            g_now = float(np.min(g_all))
            min_g2 = min(min_g2, g_now)
            if g_now < -1e-6:
                failed = True
                break
            a = GraphArm(q, topo=topo, gamma=sc.gamma, C_rows=C_act)
            tip = points(q)[-1]
            vx = vx_ff + 4.0 * (x_g - tip[0])
            vy = 4.0 * (yH - tip[1])
            b = -2.5 * g_act

            m_gap = np.clip(g_now / 0.15, 0.0, 1.0)
            m_bud = np.clip(1.0 - prev_cost, 0.0, 1.0)
            m_live = min(m_gap, m_bud)
            drift_factor = max(0.0, 1.0 - drift_bound / d_cap)
            eps_now = float(np.clip(eps * (m_live ** 2) * drift_factor, eps_min, eps))

            t0 = perf_counter()
            if mode.startswith('full_'):
                bk = mode.split('_', 1)[1]
                sol = a.optimum(vx, b, vy=vy, backend=bk)
                x, f_val, gap = sol.x, sol.cost, max(0.0, sol.cost - sol.lower)
            else:
                sub_solver = 'newton' if mode == 'online_newton' else 'slsqp'
                trial, _, _ = reuse_step(
                    a, pool, vx, b, eps_now, solver=sub_solver, vy=vy,
                    x_prev=x_prev if sub_solver == 'newton' else None,
                )
                if trial is not None:
                    x, f_val, gap = trial
                    reuse2 += 1
                    drift_bound += sc.dt2 * budget(sc.n) * np.sqrt(gap)
                else:
                    sol = a.optimum(vx, b, vy=vy, backend=fallback)
                    x, f_val, gap = sol.x, sol.cost, max(0.0, sol.cost - sol.lower)
                    pool.append(x)
                    pool = pool[-cap:]
            times2[i] = (perf_counter() - t0) * 1e3
            n_done2 = i + 1
            x_prev = x
            prev_cost = f_val
            max_c2 = max(max_c2, f_val)
            if f_val > 1.0 + 1e-8:
                failed = True
                break
            q = q + sc.dt2 * budget(sc.n) * x

    _, g_raw, _, _ = contacts(q, centers)
    min_g2 = min(min_g2, float(np.min(g_raw + 0.055 - radii)))
    tip_end = points(q)[-1]
    err_x = float(abs(tip_end[0] - branch_sign * P))
    err_y = float(abs(tip_end[1] - yH))
    if min_g2 < -1e-5 or err_x > 0.02 or err_y > 0.01:
        failed = True

    all_times = np.concatenate((times1, times2[:n_done2]))
    total_steps = len(all_times)
    total_reuse = reuse1 + reuse2
    return dict(
        ok=not failed,
        steps=total_steps,
        reuse_cnt=total_reuse,
        reuse_pct=round(100.0 * total_reuse / max(total_steps, 1), 2),
        max_cost1=round(max_c1, 6),
        max_cost2=round(max_c2, 6),
        min_gap2=round(min_g2, 6),
        err_x=round(err_x, 6),
        err_y=round(err_y, 6),
        drift_bound=round(drift_bound, 6),
        mean_ms=round(float(np.mean(all_times)), 4),
        median_ms=round(float(np.median(all_times)), 4),
        p99_ms=round(float(np.percentile(all_times, 99)), 4),
        max_ms=round(float(np.max(all_times)), 4),
        total_ms=round(float(np.sum(all_times)), 2),
    )


def calibrate_P_edge(sc: Scene8, topo: str, target_F=0.985):
    """Calibrate exact knife-edge P where full Phase 2 peak cost hits target_F (~0.985)."""
    # First run full Phase 1 once
    q = sc.q0.copy()
    yH = sc.yH
    k_mid = sc.n // 2 - 1
    steps1 = int(round(sc.T1 / sc.dt1))
    for i in range(steps1):
        t = i * sc.dt1
        u = np.clip(t / sc.T1, 0.0, 1.0)
        s = 3.0 * u * u - 2.0 * u * u * u
        ds = (6.0 * u - 6.0 * u * u) / sc.T1
        eg, veg = s * 0.72, ds * 0.72
        p = points(q)
        tip = p[-1]
        a = GraphArm(q, topo=topo, gamma=sc.gamma, C_rows=np.array([pt_jac_x(q, k_mid)]))
        sol = a.optimum(4.0 * (0.0 - tip[0]), np.array([veg + 3.0 * (eg - p[k_mid, 0])]),
                        vy=4.0 * (yH - tip[1]), backend='splu')
        q = q + sc.dt1 * budget(sc.n) * sol.x
    q_prep = q
    centers, radii = sc.barrier
    steps2 = int(round(sc.T2 / sc.dt2))

    def eval_p2(P_try):
        q2 = q_prep.copy()
        mc = 0.0
        for i in range(steps2):
            u = i / steps2
            x_g = -P_try * (3.0 * u * u - 2.0 * u * u * u)
            vx_ff = -P_try * (6.0 * u - 6.0 * u * u) / sc.T2
            C_act, g_act, g_all, _ = active_indep_contacts(q2, centers, radii)
            if float(np.min(g_all)) < -1e-6:
                return False, np.inf
            a = GraphArm(q2, topo=topo, gamma=sc.gamma, C_rows=C_act)
            tip = points(q2)[-1]
            sol = a.optimum(vx_ff + 4.0 * (x_g - tip[0]), -2.5 * g_act,
                            vy=4.0 * (yH - tip[1]), backend='splu')
            mc = max(mc, sol.cost)
            if sol.cost > 1.0 + 1e-8:
                return False, mc
            q2 = q2 + sc.dt2 * budget(sc.n) * sol.x
        return True, mc

    lo, hi = 0.40, 0.72
    for _ in range(16):
        mid = 0.5 * (lo + hi)
        ok, mc = eval_p2(mid)
        if ok and mc < target_F:
            lo = mid
        else:
            hi = mid
    return lo


def main():
    rows = []
    # Match Stage 8 adaptive_eps parameters verbatim: eps=0.01, d_cap=0.0035, eps_min=1e-4
    # Test n=64, 256 (paired_ring + expander_d3) across all 4 regimes, plus n=512 expander_d3!
    configs = [
        (64, 'paired_ring'),
        (64, 'expander_d3'),
        (256, 'paired_ring'),
        (256, 'expander_d3'),
        (512, 'expander_d3'),
    ]

    for n, topo in configs:
        # Calibrate true knife-edge P_edge(F_full ~ 0.985) at amp=0.64 (matches Stage 8 drift_sweep.csv)
        sc_edge = Scene8(n=n, amp=0.64)
        P_edge = calibrate_P_edge(sc_edge, topo, target_F=0.985)
        if n == 512:
            scenarios = [
                ('R2_edge_0985',  0.64, P_edge, -1.0, +1.0),
                ('R3_branch_1bit', 0.65, 0.90,   +1.0, +1.0),
            ]
        else:
            scenarios = [
                ('R1_ample_0bit',  0.65, 0.35,   -1.0, +1.0),
                ('R2_tight_0bit',  0.65, 0.54,   -1.0, +1.0),
                ('R2_edge_0985',   0.64, P_edge, -1.0, +1.0),
                ('R3_branch_1bit', 0.65, 0.90,   +1.0, +1.0),
            ]

        for label, amp, P, br_sign, side in scenarios:
            sc = Scene8(n=n, amp=amp)
            modes = [
                ('full_splu', 'splu'),
                ('full_pcg', 'pcg'),
            ]
            if topo == 'paired_ring':
                modes.append(('full_band', 'band'))
            modes.extend([
                ('online_slsqp', 'splu'),
                ('online_newton', 'splu'),
                ('online_newton', 'pcg'),
            ])

            ref_full = None
            for mode, fb in modes:
                res = run_two_phase_stage9(
                    sc, topo, P=P, branch_sign=br_sign, side=side,
                    mode=mode, fallback=fb, eps=0.01, cap=4, d_cap=0.0035, eps_min=1e-4,
                )
                if mode == 'full_splu':
                    ref_full = res
                cost2_diff = round(res['max_cost2'] - ref_full['max_cost2'], 6)
                speedup_vs_splu = round(ref_full['total_ms'] / res['total_ms'], 2)
                rec = dict(
                    n=n, topo=topo, scenario=label, amp=amp, P=round(float(P), 6),
                    branch_sign=br_sign, mode=mode, fallback=fb,
                    **res,
                    cost2_diff_vs_full=cost2_diff,
                    speedup_vs_full_splu=speedup_vs_splu,
                )
                rows.append(rec)
            by_m = {(r['mode'], r['fallback']): r for r in rows[-len(modes):]}
            s_splu = by_m[('full_splu', 'splu')]
            s_pcg = by_m[('full_pcg', 'pcg')]
            s_slsqp = by_m[('online_slsqp', 'splu')]
            s_newt = by_m[('online_newton', 'splu')]
            s_npcg = by_m[('online_newton', 'pcg')]
            band_str = f"band={by_m[('full_band', 'band')]['total_ms']:6.1f} " if topo == 'paired_ring' else ''
            print(
                f"[stage8] n={n:3d} {topo:11s} {label:14s} (P={P:.4f}): ok={s_newt['ok']} "
                f"F2={s_splu['max_cost2']:.4f}/{s_newt['max_cost2']:.4f} | "
                f"splu={s_splu['total_ms']:6.1f} pcg={s_pcg['total_ms']:6.1f} {band_str}"
                f"slsqp={s_slsqp['total_ms']:5.1f} newt/s={s_newt['total_ms']:5.1f} newt/p={s_npcg['total_ms']:5.1f}ms "
                f"(reuse={s_newt['reuse_pct']:4.1f}%, {s_splu['total_ms']/s_newt['total_ms']:.1f}x splu)",
                flush=True,
            )
            write_csv('stage8_fast_compare.csv', rows)
    print('\n[DONE] Exp 3 complete.', flush=True)


if __name__ == '__main__':
    main()
