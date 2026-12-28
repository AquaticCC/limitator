"""Experiment 2: Fixed-eps pose drift breakdown vs future-margin-adaptive eps_t
on full two-phase 64-DOF nonlinear bifurcation trajectories (5 posture variants).
Compares: full, fixed_eps(0.01), fixed_eps(0.05), fixed_tight(0.0005), adaptive_eps.
"""
from model8 import *
from exp1_regimes import find_threshold


def run_two_phase_pair(sc, P, branch_sign, side, mode, eps, cap=4, d_cap=0.004, eps_min=1e-4, trace=False):
    p1 = run_phase1(sc, side=side, x_target=0.72, mode=mode, eps=eps, cap=cap,
                    d_cap=d_cap, eps_min=eps_min, record_trace=trace)
    if not p1['ok']:
        return dict(ok=False, fail_phase=1, p1_maxF=p1['max_cost'], p2_maxF=np.inf,
                    min_gap=p1['min_gap_end'], total_reuse=p1['reuse'],
                    total_steps=p1['steps'] + int(round(sc.T2 / sc.dt2)),
                    p2_reuse=0, p2_steps=int(round(sc.T2 / sc.dt2)),
                    drift_bound=p1['drift_bound'], q_p1=p1['q_end'], q_end=p1['q_end'],
                    trace=p1['trace'])
    p2 = run_phase2(sc, p1['q_end'], P, branch_sign, mode=mode, eps=eps, cap=cap,
                    d_cap=d_cap, eps_min=eps_min, init_drift=p1['drift_bound'], record_trace=trace)
    return dict(
        ok=p2['ok'], fail_phase=0 if p2['ok'] else 2,
        p1_maxF=p1['max_cost'], p2_maxF=p2['max_cost'],
        min_gap=min(p1['min_gap_end'], p2['min_gap']),
        total_reuse=p1['reuse'] + p2['reuse'],
        total_steps=p1['steps'] + p2['steps'],
        p2_reuse=p2['reuse'], p2_steps=p2['steps'],
        drift_bound=p2['drift_bound'], q_p1=p1['q_end'], q_end=p2['q_end'],
        trace=p1['trace'] + p2['trace'],
    )


def find_P_for_cost(sc, q_prep, branch_sign, target_F=0.985, p_lo=0.40, p_hi=0.75, iters=18):
    """Bisect P so that full exact Phase 2 peak cost hits target_F (just below 1.0)."""
    lo, hi = p_lo, p_hi
    for _ in range(iters):
        mid = 0.5 * (lo + hi)
        r = run_phase2(sc, q_prep, mid, branch_sign, mode='full')
        if r['ok'] and r['max_cost'] < target_F:
            lo = mid
        else:
            hi = mid
    return lo


def main():
    amps = [0.64, 0.66, 0.68, 0.70, 0.72]
    rel_levels = [0.75, 0.90, 0.96, 0.985, 0.995]
    controllers = [
        ('full', 'full', 0.0, 4, 1.0),
        ('fixed_0.05', 'fixed_eps', 0.05, 4, 1.0),
        ('fixed_0.01', 'fixed_eps', 0.01, 4, 1.0),
        ('fixed_0.0005', 'fixed_eps', 0.0005, 4, 1.0),
        ('adaptive', 'adaptive_eps', 0.01, 4, 0.0035),
    ]

    rows = []
    trace_rows = []
    for amp in amps:
        sc = Scene8(n=64, amp=amp, scale_gamma=True)
        p1_ref = run_phase1(sc, side=+1.0, x_target=0.72, mode='full')
        assert p1_ref['ok']
        P1 = find_threshold(sc, p1_ref['q_end'], -1, p_lo=0.35, p_hi=0.75, iters=15)
        # Also calibrate exact knife-edge P_edge where full exact F2 hits ~0.985
        P_edge = find_P_for_cost(sc, p1_ref['q_end'], -1, target_F=0.985, p_lo=0.98 * P1, p_hi=P1, iters=14)
        print(f"amp={amp:.2f} (yH={sc.yH:.3f}): exact P1_full={P1:.4f}, P_edge(F~0.985)={P_edge:.5f}", flush=True)

        test_points = [(rel, P1 * rel) for rel in rel_levels] + [(0.999, P_edge)]
        for rel, P in test_points:
            save_tr = (abs(amp - 0.64) < 1e-9 and abs(rel - 0.999) < 1e-9)
            ref_res = run_two_phase_pair(sc, P, -1, +1.0, 'full', 0.0, trace=save_tr)
            assert ref_res['ok'], (amp, rel, P, ref_res['p2_maxF'])
            for cname, mode, eps, cap, dcap in controllers:
                if cname == 'full':
                    res = ref_res
                else:
                    res = run_two_phase_pair(sc, P, -1, +1.0, mode, eps, cap=cap,
                                             d_cap=dcap, eps_min=1e-4, trace=save_tr)
                drift_p1 = float(np.linalg.norm(res['q_p1'] - ref_res['q_p1']))
                drift_end = float(np.linalg.norm(res['q_end'] - ref_res['q_end'])) if res['ok'] else np.nan
                rows.append(dict(
                    amp=amp, P1_exact=P1, rel_level=rel, P=P,
                    controller=cname, ok=res['ok'], fail_phase=res['fail_phase'],
                    p1_maxF=res['p1_maxF'], p2_maxF=res['p2_maxF'],
                    min_gap=res['min_gap'],
                    reuse_rate=res['total_reuse'] / res['total_steps'],
                    p2_reuse_rate=res['p2_reuse'] / res['p2_steps'],
                    total_reuse=res['total_reuse'], total_steps=res['total_steps'],
                    drift_p1=drift_p1, drift_end=drift_end,
                    certified_drift_bound=res['drift_bound'],
                ))
                if save_tr:
                    for tr in res['trace']:
                        trace_rows.append(dict(controller=cname, P=P, **tr))
        write_csv('drift_sweep.csv', rows)

    # Also test Phase-2-only wrap-around drift breakdown from clean C-arch (yH=3.0, R=0.75)
    # calibrated to F2_full in {0.95, 0.98, 0.995} (eliminates Phase 1 lucky/unlucky drift sign!)
    def make_c_arch(n, hand_y, side=+1.0):
        lo, hi = 0.0, 2 * np.pi / n
        for _ in range(55):
            a = 0.5 * (lo + hi)
            span = (4 / n) * np.sin(n * a / 2) / np.sin(a / 2)
            if span > hand_y:
                lo = a
            else:
                hi = a
        head = np.pi / 2 + side * a * (np.arange(n) - (n - 1) / 2)
        return np.diff(head, prepend=0.0)

    c_rows = []
    for yH_c, R_c in [(3.00, 0.75), (3.10, 0.70), (3.20, 0.65), (3.30, 0.60)]:
        sc_c = Scene8(n=64, amp=0.65, R_main=R_c, R_aux=0.35, T2=3.0, dt2=0.025, scale_gamma=True)
        # Override yH / barrier cleanly via a tiny wrapper subclass
        class CScene(Scene8):
            @property
            def yH(self):
                return yH_c
            @property
            def barrier(self):
                return (np.array([[0.0, 0.5 * yH_c], [0.0, 0.5 * yH_c - 0.50], [0.0, 0.5 * yH_c + 0.50]]),
                        np.array([R_c, 0.35, 0.35]))
        sc_local = CScene(n=64, T2=3.0, dt2=0.025, scale_gamma=True)
        q_c = make_c_arch(64, yH_c, +1.0)
        for target_F in (0.95, 0.98, 0.995):
            P_t = find_P_for_cost(sc_local, q_c, -1, target_F=target_F, p_lo=0.40, p_hi=0.90, iters=18)
            r_full = run_phase2(sc_local, q_c, P_t, -1, mode='full')
            assert r_full['ok']
            save_c_tr = (abs(yH_c - 3.00) < 1e-9 and abs(target_F - 0.995) < 1e-9)
            if save_c_tr:
                r_full = run_phase2(sc_local, q_c, P_t, -1, mode='full', record_trace=True)
            for cname, mode, eps, cap, dcap in controllers:
                if cname == 'full':
                    r = r_full
                else:
                    r = run_phase2(sc_local, q_c, P_t, -1, mode=mode, eps=eps, cap=cap,
                                   d_cap=dcap, eps_min=1e-4, record_trace=save_c_tr)
                drift = float(np.linalg.norm(r['q_end'] - r_full['q_end'])) if r['ok'] else np.nan
                c_rows.append(dict(
                    yH=yH_c, R=R_c, target_F=target_F, P=P_t, controller=cname,
                    ok=r['ok'], maxF=r['max_cost'], full_maxF=r_full['max_cost'],
                    cost_excess=r['max_cost'] - r_full['max_cost'],
                    reuse_rate=r['reuse'] / r['steps'], drift=drift,
                    certified_drift_bound=r['drift_bound'],
                ))
                if save_c_tr:
                    for tr in r['trace']:
                        trace_rows.append(dict(controller='carch_' + cname, P=P_t, **tr))
    write_csv('drift_carch_stress.csv', c_rows)
    if trace_rows:
        write_csv('drift_traces.csv', trace_rows)

    print('\n=== Two-phase Summary (30 runs = 5 postures x 6 levels incl. F~0.985 edge) ===')
    for cname, *_ in controllers:
        sub = [r for r in rows if r['controller'] == cname]
        edge = [r for r in sub if r['rel_level'] == 0.999]
        print(f"  {cname:13s} | all_ok={sum(r['ok'] for r in sub):2d}/30 "
              f"| edge_ok={sum(r['ok'] for r in edge)}/5 "
              f"| mean_reuse={100*np.mean([r['reuse_rate'] for r in sub]):5.1f}% "
              f"| mean_drift_p1={np.mean([r['drift_p1'] for r in sub]):.5f}", flush=True)

    print('\n=== C-arch Phase-2 Boundary Stress (12 runs = 4 geometries x F_full in {0.95, 0.98, 0.995}) ===')
    for cname, *_ in controllers:
        sub = [r for r in c_rows if r['controller'] == cname]
        print(f"  {cname:13s} | ok={sum(r['ok'] for r in sub):2d}/12 "
              f"| mean_excess={np.mean([r['cost_excess'] for r in sub]):+.4f} "
              f"| max_excess={np.max([r['cost_excess'] for r in sub]):+.4f} "
              f"| mean_reuse={100*np.mean([r['reuse_rate'] for r in sub]):5.1f}%", flush=True)


if __name__ == '__main__':
    main()
