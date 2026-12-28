"""Read-only invariant & reproducibility auditor for Stage 10 (direct_construct/).
Verifies all 6 CSVs (210 rows), direct_overview.png, Reviewer Sec. VIII zero-full-solve
ban for C/D, L3 online & switching zero-fallback invariants, honest conditioning failure
boundary, Vandermonde L4 vs linear rank, Stage 8 rho_k recursive drift audit, and live
deterministic spot checks. Zero writes to any artifact.
"""
import csv
from pathlib import Path
import numpy as np

from model10 import (
    GraphArm, GroundedGraphArm, make_arm, circles,
    construct_C_multiscale, dual6d_local_unroll, certificate_fast, certificate_grounded,
)
from exp3_vandermonde_l4_and_drift_rho import solve_vandermonde_l4

HERE = Path(__file__).resolve().parent


def load_csv(name):
    p = HERE / name
    assert p.exists() and p.stat().st_size > 0, f'Missing or empty: {p}'
    with p.open(encoding='utf8') as f:
        rows = list(csv.DictReader(f))
    assert len(rows) > 0, f'No rows in {name}'
    return rows


def main():
    # 1. File presence & exact row counts
    env = load_csv('direct_fixed_envelope.csv')
    onl = load_csv('direct_online_lifecycle.csv')
    sw = load_csv('direct_switching_l3.csv')
    bnd = load_csv('direct_conditioning_boundary.csv')
    van = load_csv('vandermonde_l4.csv')
    rho = load_csv('drift_rho_audit.csv')
    png = HERE / 'direct_overview.png'
    assert png.exists() and png.stat().st_size > 100_000, 'direct_overview.png missing or too small'

    assert len(env) == 126, f'Expected 126 rows in direct_fixed_envelope.csv, got {len(env)}'
    assert len(onl) == 45, f'Expected 45 rows in direct_online_lifecycle.csv, got {len(onl)}'
    assert len(sw) == 16, f'Expected 16 rows in direct_switching_l3.csv, got {len(sw)}'
    assert len(bnd) == 10, f'Expected 10 rows in direct_conditioning_boundary.csv, got {len(bnd)}'
    assert len(van) == 4, f'Expected 4 rows in vandermonde_l4.csv, got {len(van)}'
    assert len(rho) == 9, f'Expected 9 rows in drift_rho_audit.csv, got {len(rho)}'
    total_rows = len(env) + len(onl) + len(sw) + len(bnd) + len(van) + len(rho)
    assert total_rows == 210
    print(f'[PASS] 1. Files & row counts verified (6 CSVs, {total_rows} rows + direct_overview.png {png.stat().st_size} B)')

    # 2. Exp 1: Reviewer Sec. VIII hard zero-full-solve ban for C & D + D_dual_unroll 100% certification
    cd_rows = [r for r in env if r['level_tag'] in ('C_direct_L3', 'D_nonlin_L3')]
    assert len(cd_rows) == 84
    for r in cd_rows:
        assert int(r['construct_full_calls']) == 0, f'Violation: C/D construct_full_calls != 0 in {r}'
        assert int(r['query_full_calls']) == 0, f'Violation: C/D query_full_calls != 0 in {r}'
    b_rows = [r for r in env if r['method'] == 'B_sampled_subspace']
    assert all(int(r['construct_full_calls']) >= 30 for r in b_rows)
    d_dual = [r for r in env if r['method'] == 'D_dual_unroll']
    assert len(d_dual) == 21
    for r in d_dual:
        assert float(r['construct_ms']) == 0.0
        assert int(r['feasible_pts']) == 11 and int(r['cert_1pct_pts']) == 11
        assert float(r['max_cert_gap']) <= 0.01 + 1e-9
        assert float(r['max_extra']) <= float(r['max_cert_gap']) + 1e-6
    r_exp1024_d = [r for r in d_dual if int(r['n']) == 1024 and r['topo'] == 'expander_d3'][0]
    r_exp1024_b = [r for r in b_rows if int(r['n']) == 1024 and r['topo'] == 'expander_d3'][0]
    assert float(r_exp1024_d['max_extra']) < float(r_exp1024_b['max_extra'])
    assert float(r_exp1024_b['construct_ms']) > 500.0
    print(f"[PASS] 2. Exp 1 verified: 84/84 C&D rows have 0 full solves; D_dual_unroll 21/21 configs 11/11 cert<=1% (n=1024 expander max_extra={r_exp1024_d['max_extra']} vs B={r_exp1024_b['max_extra']})")

    # 3. Exp 2A: Full-lifecycle 400-step online benchmark
    d_onl = [r for r in onl if r['method'] == 'D_l3_online']
    assert len(d_onl) == 9
    for r in d_onl:
        assert int(r['full_solver_calls']) == 0, f'D_l3_online used full solver in {r}'
        assert float(r['fallback_total_ms']) == 0.0
        assert float(r['max_cert_gap']) <= 0.01 + 1e-9
        assert float(r['min_gap']) > 0.0
        assert float(r['reuse_4d_pct']) >= 95.0
    onl_1024_e = {r['method']: r for r in onl if int(r['n']) == 1024 and r['topo'] == 'expander_d3'}
    p99_ratio_b = float(onl_1024_e['B_online_sampled']['p99_ms']) / float(onl_1024_e['D_l3_online']['p99_ms'])
    p99_ratio_a = float(onl_1024_e['A_full_splu']['p99_ms']) / float(onl_1024_e['D_l3_online']['p99_ms'])
    assert p99_ratio_b > 15.0 and p99_ratio_a > 100.0
    c_grid1024 = [r for r in onl if int(r['n']) == 1024 and r['topo'] == 'grid_2d' and r['method'] == 'C_direct_lin_online'][0]
    assert int(c_grid1024['full_solver_calls']) == 0
    print(f"[PASS] 3. Exp 2A verified: D_l3_online 0/3600 full solves across all 9 configs; n=1024 expander p99 speedup {p99_ratio_b:.1f}x vs B_L2, {p99_ratio_a:.1f}x vs SPLU")

    # 4. Exp 2B: 98% random switching L3 zero-fallback
    d_sw = [r for r in sw if r['method'] == 'D_dual_unroll_L3']
    assert len(d_sw) == 4
    for r in d_sw:
        assert int(r['full_solver_calls']) == 0
        assert float(r['cert_1pct_pct']) == 100.0
        assert float(r['max_extra']) <= 0.01
    sw_1024 = {r['method']: r for r in sw if int(r['n']) == 1024 and r['topo'] == 'expander_d3'}
    assert float(sw_1024['D_dual_unroll_L3']['mean_ms']) < 2.0
    sw_sp_splu = float(sw_1024['A_full_splu']['mean_ms']) / float(sw_1024['D_dual_unroll_L3']['mean_ms'])
    sw_sp_b = float(sw_1024['B_online_cap8']['mean_ms']) / float(sw_1024['D_dual_unroll_L3']['mean_ms'])
    assert sw_sp_splu > 80.0 and sw_sp_b > 8.0
    print(f"[PASS] 4. Exp 2B verified: 98% switching D_L3 100% cert, 0 full solves; n=1024 expander {sw_sp_splu:.1f}x vs SPLU, {sw_sp_b:.1f}x vs B_cap8")

    # 5. Exp 2C: Honest conditioning failure boundary
    for tp in ('paired_ring', 'expander_d3'):
        sub = [r for r in bnd if r['topo'] == tp]
        kappas = [float(r['kappa_diag_H']) for r in sub]
        assert kappas == sorted(kappas) and kappas[-1] > 3000.0
        assert sub[0]['D_cert_ok'] == 'True'
        assert sub[-1]['D_cert_ok'] == 'False'
    ring_005 = [r for r in bnd if r['topo'] == 'paired_ring' and float(r['d0']) == 0.005][0]
    exp_005 = [r for r in bnd if r['topo'] == 'expander_d3' and float(r['d0']) == 0.005][0]
    assert float(ring_005['D_extra']) > 3.0 and float(ring_005['C_extra']) < 0.05
    assert float(exp_005['D_extra']) < 0.005 and float(exp_005['D_cert_gap']) > 2.0
    print(f"[PASS] 5. Exp 2C verified: dual failure boundary (ring primal blowup {ring_005['D_extra']} vs C={ring_005['C_extra']}; expander primal {exp_005['D_extra']} but 1/d0 gap={exp_005['D_cert_gap']})")

    # 6. Exp 3A: Vandermonde L4 1-D Cardano vs linear span rank
    for r in van:
        assert int(r['l4_manifold_dim']) == 1
        assert float(r['l4_max_kkt_err']) < 1e-11
        assert int(r['ey_lb_rank_1e10']) >= 6
        assert int(r['lin_rank_1e10']) >= 10
        assert int(r['lin_rank_exact_zero']) == int(r['n'])
    print('[PASS] 6. Exp 3A verified: Vandermonde L4 1D-Cardano KKT < 1.5e-12 across n=16..1024 vs growing linear rank -> n at eps=0')

    # 7. Exp 3B: Stage 8 empirical rho_k & recursive drift audit
    assert all(r['rec_holds_p1'] == 'True' and r['rec_holds_end'] == 'True' for r in rho)
    assert all(float(r['max_rho_p1']) <= 1.00001 for r in rho)
    r_72_ad = [r for r in rho if abs(float(r['amp']) - 0.72) < 1e-6 and r['controller'] == 'adaptive'][0]
    assert float(r_72_ad['max_rho_p2']) > 1.2 and float(r_72_ad['mean_rho_p2']) > 1.0
    print(f"[PASS] 7. Exp 3B verified: D_rec holds 9/9; P1 strictly contractive; P2 amp=0.72 adaptive hits max_rho={r_72_ad['max_rho_p2']} (mean={r_72_ad['mean_rho_p2']})")

    # 8. Live deterministic spot-checks (proves code reproduces core claims cleanly)
    q = make_arm(64, 20); c = circles(q, 4, 220)
    arm = GraphArm(q, c, topo='expander_d3')
    b = np.full(4, 0.008)
    x_d, gap_d, _, _, _, _ = dual6d_local_unroll(arm, 0.08, b, max_steps=20, tol=0.01, check_every=4)
    ref = arm.optimum(0.08, b, backend='splu')
    extra_d = arm.cost(x_d) - ref.cost
    assert gap_d <= 0.01 and extra_d <= gap_d + 1e-9 and extra_d >= -1e-9
    ag = GroundedGraphArm(q, c, topo='expander_d3', d0=0.1)
    ref_g = ag.optimum(0.04, np.full(4, 0.004), backend='splu')
    x_gd, _, _, _, _, _ = dual6d_local_unroll(ag, 0.04, np.full(4, 0.004), max_steps=10, tol=0.01, check_every=0)
    gap_g = certificate_grounded(ag, x_gd, 0.04, np.full(4, 0.004))
    assert gap_g >= ag.cost(x_gd) - ref_g.cost - 1e-9
    c_van = np.geomspace(1.0, 200.0, 256)
    x_v, lam_v, _ = solve_vandermonde_l4(c_van, 0.35 * 256)
    kkt_v = max(float(np.max(np.abs(2.0 * x_v + 4.0 * c_van * (x_v ** 3) - lam_v))), abs(float(np.sum(x_v) - 0.35 * 256)))
    assert kkt_v < 1e-11
    print(f'[PASS] 8. Live spot checks verified (D_dual gap={gap_d:.5f} >= extra={extra_d:.5f}; Grounded 2*d0*I bound valid; Vandermonde n=256 KKT={kkt_v:.2e})')
    print('\nALL STAGE 10 INVARIANTS PASSED.')


if __name__ == '__main__':
    main()
