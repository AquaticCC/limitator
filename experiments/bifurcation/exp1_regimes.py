"""Experiment 1: 64-DOF full-nonlinear 4-regime bifurcation phase diagram
and dynamic escalation deadline t_dead under F(x) <= 1.
"""
from model8 import *


def find_threshold(sc, q_prep, branch_sign, p_lo=0.30, p_hi=1.60, iters=16):
    """Binary search exact max feasible P under full exact nonlinear control."""
    assert run_phase2(sc, q_prep, p_lo, branch_sign, mode='full')['ok']
    while run_phase2(sc, q_prep, p_hi, branch_sign, mode='full')['ok']:
        p_hi += 0.30
        if p_hi > 2.60:
            break
    lo, hi = p_lo, p_hi
    for _ in range(iters):
        mid = 0.5 * (lo + hi)
        if run_phase2(sc, q_prep, mid, branch_sign, mode='full')['ok']:
            lo = mid
        else:
            hi = mid
    return lo


def main():
    sc = Scene8(n=64, scale_gamma=True)
    # 1) Compare two zero-bit preparations (minimal reactive clearance vs wide autonomous prep)
    #    and 1-bit advance hint (selects side == branch_sign)
    p1_min = run_phase1(sc, side=+1.0, x_target=0.58, mode='full')
    p1_wide = run_phase1(sc, side=+1.0, x_target=0.72, mode='full')
    p1_left = run_phase1(sc, side=-1.0, x_target=0.72, mode='full')
    assert p1_min['ok'] and p1_wide['ok'] and p1_left['ok']
    print(f"Phase 1 exact: min_prep maxF={p1_min['max_cost']:.4f} minG={p1_min['min_gap_end']:.4f} | "
          f"wide_R maxF={p1_wide['max_cost']:.4f} minG={p1_wide['min_gap_end']:.4f} | "
          f"wide_L maxF={p1_left['max_cost']:.4f} minG={p1_left['min_gap_end']:.4f}", flush=True)

    P0 = find_threshold(sc, p1_min['q_end'], -1)
    P1_R = find_threshold(sc, p1_wide['q_end'], -1)
    P1_L = find_threshold(sc, p1_left['q_end'], +1)
    P2_R = find_threshold(sc, p1_wide['q_end'], +1)
    P2_L = find_threshold(sc, p1_left['q_end'], -1)
    P2 = min(P2_R, P2_L)
    print(f"Exact 64-DOF thresholds (gamma={sc.gamma:.0f}): "
          f"P0_min={P0:.4f}, P1_auto_R={P1_R:.4f}, P1_auto_L={P1_L:.4f}, "
          f"P2_1bit_R={P2_R:.4f}, P2_1bit_L={P2_L:.4f}", flush=True)

    # 2) Sweep P across all 4 regimes
    rows = []
    for P in np.round(np.linspace(0.35, 1.45, 23), 3):
        r_min_neg = run_phase2(sc, p1_min['q_end'], P, -1, mode='full')
        r_min_pos = run_phase2(sc, p1_min['q_end'], P, +1, mode='full')
        r_wide_neg = run_phase2(sc, p1_wide['q_end'], P, -1, mode='full')
        r_wide_pos = run_phase2(sc, p1_wide['q_end'], P, +1, mode='full')
        r_left_neg = run_phase2(sc, p1_left['q_end'], P, -1, mode='full')
        min_ok = r_min_neg['ok'] and r_min_pos['ok']
        wide_ok = r_wide_neg['ok'] and r_wide_pos['ok']
        hint_ok = r_wide_pos['ok'] and r_left_neg['ok']
        if min_ok:
            regime = 'AUTONOMOUS_MIN'
        elif wide_ok:
            regime = 'AUTONOMOUS_WIDE'
        elif hint_ok:
            regime = 'BRANCH_1BIT'
        else:
            regime = 'INFEASIBLE'
        rows.append(dict(
            P=float(P), regime=regime,
            min_dual_ok=min_ok, wide_dual_ok=wide_ok, hint_1bit_ok=hint_ok,
            min_opp_F=r_min_neg['max_cost'], wide_opp_F=r_wide_neg['max_cost'],
            wide_same_F=r_wide_pos['max_cost'], left_same_F=r_left_neg['max_cost'],
            wide_opp_gap=r_wide_neg['min_gap'],
        ))
    write_csv('regimes.csv', rows)
    counts = {}
    for r in rows:
        counts[r['regime']] = counts.get(r['regime'], 0) + 1
    print('Regime sweep counts:', counts, flush=True)

    # 3) Dynamic escalation deadline t_dead on 64-DOF nonlinear arm!
    # Start preparing toward default side=+1. At t_ask, learn branch is -1 (P=0.90 > P1)
    # and switch Phase 1 target to side=-1 (x_target=0.72) before barrier closure at T1=14.0!
    P_branch = 0.90
    dead_rows = []
    for t_ask in np.round(np.linspace(0.0, 10.0, 21), 2):
        p1_sw = run_phase1(sc, side=+1.0, x_target=0.72, mode='full', t_switch=t_ask, new_side=-1.0)
        if p1_sw['ok']:
            p2_sw = run_phase2(sc, p1_sw['q_end'], P_branch, -1, mode='full')
            ok_all = p2_sw['ok']
            p2_F = p2_sw['max_cost']
            p2_g = p2_sw['min_gap']
        else:
            ok_all = False
            p2_F = np.inf
            p2_g = p1_sw['min_gap_end']
        dead_rows.append(dict(
            t_ask=float(t_ask), T_close=sc.T1, P=P_branch,
            phase1_ok=p1_sw['ok'], phase1_maxF=p1_sw['max_cost'],
            phase1_min_gap=p1_sw['min_gap_end'],
            phase2_ok=ok_all, phase2_maxF=p2_F, phase2_min_gap=p2_g,
        ))
    write_csv('deadline.csv', dead_rows)
    ok_times = [r['t_ask'] for r in dead_rows if r['phase2_ok']]
    fail_times = [r['t_ask'] for r in dead_rows if not r['phase2_ok']]
    print(f"Dynamic deadline (P={P_branch}, T_close={sc.T1}): "
          f"latest ok t_ask={max(ok_times) if ok_times else None}, "
          f"earliest fail t_ask={min(fail_times) if fail_times else None}", flush=True)

    write_csv('thresholds_64.csv', [dict(
        n=sc.n, gamma=sc.gamma, P0_min=P0, P1_auto_R=P1_R, P1_auto_L=P1_L,
        P2_1bit_R=P2_R, P2_1bit_L=P2_L,
        t_dead_latest_ok=max(ok_times) if ok_times else -1.0,
        t_dead_earliest_fail=min(fail_times) if fail_times else -1.0,
    )])


if __name__ == '__main__':
    main()
