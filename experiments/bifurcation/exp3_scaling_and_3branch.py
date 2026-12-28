"""Experiment 3:
A) Constant-nonlinearity n-scaling control across n = 32, 64, 128, 256
   with gamma(n) = 200 * (n / 32) across all 3 active operational regimes.
B) 64-DOF full-nonlinear 3-branch 1-bit cover (3 future branches covered by m=2
   preparations -> 1 bit < log2(3), executed online with adaptive_eps cap=4).
"""
from model8 import *
from exp1_regimes import find_threshold


def run_scaling_n():
    rows = []
    for n in (32, 64, 128, 256):
        sc = Scene8(n=n, scale_gamma=True)
        p1_min = run_phase1(sc, side=+1.0, x_target=0.58, mode='full')
        p1_R = run_phase1(sc, side=+1.0, x_target=0.72, mode='full')
        p1_L = run_phase1(sc, side=-1.0, x_target=0.72, mode='full')
        assert p1_min['ok'] and p1_R['ok'] and p1_L['ok']
        P0 = find_threshold(sc, p1_min['q_end'], -1, p_lo=0.25, p_hi=0.70, iters=12)
        P1 = find_threshold(sc, p1_R['q_end'], -1, p_lo=0.35, p_hi=0.80, iters=12)
        P2 = find_threshold(sc, p1_R['q_end'], +1, p_lo=0.90, p_hi=1.80, iters=12)

        # Evaluate 3 operational regimes end-to-end with adaptive_eps (cap=4) vs full
        scenarios = [
            ('Regime1_ample_0bit', 0.45, +1.0, -1, 0),
            ('Regime2_tight_0bit', 0.98 * P1, +1.0, -1, 0),
            ('Regime3_branch_1bit', 1.00, +1.0, +1, 1),
        ]
        for sname, P_val, side, bsgn, bits in scenarios:
            # Full reference
            r1f = run_phase1(sc, side=side, x_target=0.72, mode='full')
            r2f = run_phase2(sc, r1f['q_end'], P_val, bsgn, mode='full')
            assert r1f['ok'] and r2f['ok']
            # Adaptive low-rank cap=4
            r1a = run_phase1(sc, side=side, x_target=0.72, mode='adaptive_eps',
                             eps=0.01, cap=4, d_cap=0.0035, eps_min=1e-4)
            r2a = run_phase2(sc, r1a['q_end'], P_val, bsgn, mode='adaptive_eps',
                             eps=0.01, cap=4, d_cap=0.0035, eps_min=1e-4, init_drift=r1a['drift_bound'])
            assert r1a['ok'] and r2a['ok']
            drift = float(np.linalg.norm(r2a['q_end'] - r2f['q_end']))
            reuse_all = (r1a['reuse'] + r2a['reuse']) / (r1a['steps'] + r2a['steps'])
            rows.append(dict(
                n=n, gamma=sc.gamma, P0_min=P0, P1_auto=P1, P2_1bit=P2,
                scenario=sname, P=P_val, advance_bits=bits,
                full_maxF=max(r1f['max_cost'], r2f['max_cost']),
                adapt_ok=r2a['ok'], adapt_maxF=max(r1a['max_cost'], r2a['max_cost']),
                adapt_min_gap=min(r1a['min_gap_end'], r2a['min_gap']),
                reuse_rate=reuse_all, pose_drift=drift,
            ))
        print(f"Scaling n={n:3d} (gamma={sc.gamma:4.0f}): P0={P0:.4f}, P1={P1:.4f}, P2={P2:.4f} | "
              + " | ".join(f"{r['scenario'].split('_')[0]}:ok={r['adapt_ok']},reuse={100*r['reuse_rate']:.1f}%"
                           for r in rows if r['n'] == n), flush=True)
        write_csv('scaling_n.csv', rows)


def run_three_branch_64():
    """64-DOF full-nonlinear 3-branch 1-bit cover:
    - left_far:    0 -> -1.00 (only Left homotopy feasible)
    - center_mild: 0 -> -0.35 -> +0.35 -> 0 (BOTH Left and Right feasible)
    - right_far:   0 -> +1.00 (only Right homotopy feasible)
    Total intersection is empty, yet m=2 policies (bit 0 = Left, bit 1 = Right)
    cover all 3 branches -> 1 bit < ceil(log2(3)) = 2 bits!
    """
    sc = Scene8(n=64, scale_gamma=True)
    # First certify empty triple intersection & feasibility masks using full solver
    p1_L = run_phase1(sc, side=-1.0, x_target=0.72, mode='full')
    p1_R = run_phase1(sc, side=+1.0, x_target=0.72, mode='full')
    center_wp = [0.0, -0.22, 0.22]  # 2 smooth segments in T2=3.0s visiting both left and right

    # Left-only fails right_far; Right-only fails left_far; BOTH pass center_mild!
    assert run_phase2(sc, p1_L['q_end'], 1.00, -1, mode='full')['ok']
    assert not run_phase2(sc, p1_L['q_end'], 1.00, +1, mode='full')['ok']
    assert run_phase2(sc, p1_L['q_end'], 0.22, +1, mode='full', schedule_waypoints=center_wp)['ok']
    assert run_phase2(sc, p1_R['q_end'], 0.22, +1, mode='full', schedule_waypoints=center_wp)['ok']
    assert not run_phase2(sc, p1_R['q_end'], 1.00, -1, mode='full')['ok']
    assert run_phase2(sc, p1_R['q_end'], 1.00, +1, mode='full')['ok']

    # Execute all 3 branches end-to-end using adaptive_eps (cap=4) with ONLY 2 prep policies!
    # Policy bit 0 (Left) serves left_far and center_mild; Policy bit 1 (Right) serves right_far.
    plan = [
        ('left_far', 0, -1.0, 1.00, -1, None),
        ('center_mild', 0, -1.0, 0.22, +1, center_wp),
        ('right_far', 1, +1.0, 1.00, +1, None),
    ]
    rows = []
    # Check identical Phase 1 joint trajectories for left_far & center_mild (no sign leak!)
    p1_by_bit = {}
    for b_id, side in [(0, -1.0), (1, +1.0)]:
        p1_by_bit[b_id] = run_phase1(sc, side=side, x_target=0.72, mode='adaptive_eps',
                                     eps=0.01, cap=4, d_cap=0.0035, eps_min=1e-4)
        assert p1_by_bit[b_id]['ok']

    for bname, b_id, side, P_val, bsgn, wp in plan:
        r1 = p1_by_bit[b_id]
        r2 = run_phase2(sc, r1['q_end'], P_val, bsgn, mode='adaptive_eps',
                        eps=0.01, cap=4, d_cap=0.0035, eps_min=1e-4,
                        init_drift=r1['drift_bound'], schedule_waypoints=wp)
        assert r2['ok']
        reuse_all = (r1['reuse'] + r2['reuse']) / (r1['steps'] + r2['steps'])
        rows.append(dict(
            branch=bname, policy_bit=b_id, prep_side=int(side),
            feasible_sides='L_only' if bname == 'left_far' else ('R_only' if bname == 'right_far' else 'L_and_R'),
            ok=r2['ok'], p1_maxF=r1['max_cost'], p2_maxF=r2['max_cost'],
            min_gap=min(r1['min_gap_end'], r2['min_gap']),
            reuse_rate=reuse_all, err_x=r2['err_x'], err_y=r2['err_y'],
        ))
    write_csv('three_branch_64.csv', rows)
    print('64-DOF 3-branch 1-bit cover verified (m=2 < 3 branches):',
          [(r['branch'], f"bit={r['policy_bit']}", f"F2={r['p2_maxF']:.3f}", f"reuse={100*r['reuse_rate']:.1f}%")
           for r in rows], flush=True)


if __name__ == '__main__':
    run_scaling_n()
    run_three_branch_64()
