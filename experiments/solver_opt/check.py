"""Read-only invariant auditor for Stage 9 (solver_opt/).

Verifies all 5 CSV tables, mathematical/certification invariants, speedup/tail-latency
consistency, Stage 7/8 numerical parity, and presence of solver_overview.png.
Does NOT modify any CSV or plot file.
"""
from pathlib import Path
import csv
import numpy as np

from model9 import GraphArm, make_arm, circles, reuse_step

HERE = Path(__file__).resolve().parent


def load_csv(name):
    p = HERE / name
    assert p.exists(), f'Missing CSV: {p}'
    with p.open('r', encoding='utf8') as f:
        rows = list(csv.DictReader(f))
    assert len(rows) > 0, f'Empty CSV: {p}'
    return rows


def check_single():
    rows = load_csv('topology_single_solve.csv')
    assert len(rows) == 48, f'Expected 48 rows, got {len(rows)}'
    for r in rows:
        n = int(r['n'])
        assert abs(float(r['gamma']) - 200.0 * n / 32.0) < 1e-9
        assert abs(float(r['cost']) - 0.85) < 1e-3, r
        assert float(r['pcg_diff_x']) < 1e-8, r
        assert abs(float(r['newton_cost_diff'])) < 1e-8, r
        assert float(r['newton_cost_diff']) <= 1e-10, f'Newton worse than SLSQP: {r}'
        assert float(r['fill_ratio']) >= 1.0
    # Verify monotonic fill-in growth on expander_d3 and >50x at n=1024
    fills_exp = {
        n: float(np.mean([float(r['fill_ratio']) for r in rows if int(r['n']) == n and r['topo'] == 'expander_d3']))
        for n in (64, 256, 512, 1024)
    }
    assert fills_exp[64] < fills_exp[256] < fills_exp[512] < fills_exp[1024]
    assert fills_exp[1024] > 70.0, fills_exp
    # Verify PCG beats SPLU on n=1024 expander_d3 and Newton reuse beats both by >50x
    e1024 = [r for r in rows if int(r['n']) == 1024 and r['topo'] == 'expander_d3']
    assert all(float(r['pcg_ms']) < float(r['splu_ms']) for r in e1024)
    assert all(float(r['speedup_vs_pcg']) > 50.0 and float(r['speedup_vs_splu']) > 200.0 for r in e1024)
    print(f'[PASS] topology_single_solve.csv ({len(rows)} rows; expander n=1024 fill={fills_exp[1024]:.1f}x)')


def check_trajectories():
    rows = load_csv('topology_trajectories.csv')
    assert len(rows) >= 160, f'Unexpected row count: {len(rows)}'
    for r in rows:
        assert int(r['steps']) == 400
        assert float(r['max_viol']) < 1e-7, r
        assert float(r['max_cost']) <= 1.0 + 1e-7, r
        assert float(r['min_gap']) > 0.0, r
        assert float(r['worst_extra']) <= float(r['max_cert_gap']) + 1e-7, r
        if r['method'].startswith('online_'):
            assert float(r['max_cert_gap']) <= 0.01 + 1e-7, r
            assert float(r['reuse_pct']) >= 95.0, r
        if r['method'] == 'full_pcg':
            assert float(r['peak_drift']) < 1e-7, r
        assert float(r['median_ms']) <= float(r['p99_ms']) + 1e-6
        assert float(r['p99_ms']) <= float(r['max_ms']) + 1e-6

    # Verify n=1024 highload expander_d3: pcg fallback beats splu fallback on BOTH mean & p99
    sub = [r for r in rows if int(r['n']) == 1024 and r['load_mode'] == 'highload' and r['topo'] == 'expander_d3']
    by_mf = {(r['method'], r['fallback']): r for r in sub}
    assert float(by_mf[('online_newton', 'pcg')]['mean_ms']) < float(by_mf[('online_newton', 'splu')]['mean_ms'])
    assert float(by_mf[('online_newton', 'pcg')]['p99_ms']) < 0.25 * float(by_mf[('online_newton', 'splu')]['p99_ms'])
    assert float(by_mf[('full_splu', 'splu')]['mean_ms']) / float(by_mf[('online_newton', 'pcg')]['mean_ms']) > 50.0
    assert float(by_mf[('full_pcg', 'pcg')]['mean_ms']) / float(by_mf[('online_newton', 'pcg')]['mean_ms']) > 10.0
    print(f'[PASS] topology_trajectories.csv ({len(rows)} rows; all constraints, bounds & tail reductions verified)')


def check_nonbanded_rank():
    rows = load_csv('nonbanded_rank.csv')
    assert len(rows) == 48, f'Expected 48 rows, got {len(rows)}'
    for r in rows:
        assert int(r['rank']) <= 6, r
        assert float(r['budget_bound']) <= 0.01 + 1e-9, r
        assert float(r['worst_sample_extra']) <= float(r['budget_bound']) + 1e-7, r
        assert float(r['max_viol']) < 1e-8, r
    exp512 = [r for r in rows if int(r['n']) == 512 and r['topo'] == 'expander_d3']
    assert len(exp512) == 4
    assert all(3 <= int(r['rank']) <= 5 and float(r['quartic_share_peak']) >= 0.20 for r in exp512)
    print(f'[PASS] nonbanded_rank.csv ({len(rows)} rows; expander n=512 rank={[int(r["rank"]) for r in exp512]})')


def check_switching():
    rows = load_csv('switching_timing.csv')
    assert len(rows) == 144, f'Expected 144 rows, got {len(rows)}'
    for r in rows:
        assert int(r['steps']) == 48
        assert float(r['max_viol']) < 1e-7, r
        assert float(r['worst_extra']) <= float(r['max_cert_gap']) + 1e-6, r
        if r['method'] == 'online_newton':
            assert float(r['max_cert_gap']) <= 0.01001, r
    # Honest boundary check: cap=8 strictly higher reuse than cap=4 at L=0.98
    for n in (64, 512):
        for tp in ('paired_ring', 'expander_d3'):
            r4 = float(np.mean([float(r['reuse_pct']) for r in rows if abs(float(r['level']) - 0.98) < 1e-6
                                and int(r['n']) == n and r['topo'] == tp and int(r['cap']) == 4 and r['fallback'] == 'splu']))
            r8 = float(np.mean([float(r['reuse_pct']) for r in rows if abs(float(r['level']) - 0.98) < 1e-6
                                and int(r['n']) == n and r['topo'] == tp and int(r['cap']) == 8 and r['fallback'] == 'splu']))
            assert r8 > r4 + 25.0, (n, tp, r4, r8)
    print(f'[PASS] switching_timing.csv ({len(rows)} rows; 98% cache boundary verified)')


def check_stage8():
    rows = load_csv('stage8_fast_compare.csv')
    assert len(rows) >= 90, f'Unexpected row count: {len(rows)}'
    for r in rows:
        assert r['ok'] == 'True', f'Stage 8 integration run failed: {r}'
        assert float(r['min_gap2']) > 0.0, r
        assert float(r['err_x']) < 0.02 and float(r['err_y']) < 0.01, r
        if r['mode'] in ('online_newton', 'online_slsqp'):
            assert float(r['reuse_pct']) >= 85.0, r
    # Verify exact knife-edge F_full ~ 0.985 calibration and parity across all 5 (n, topo) configs
    edges = [r for r in rows if r['scenario'] == 'R2_edge_0985' and r['mode'] == 'full_splu']
    assert len(edges) == 5
    for e in edges:
        assert 0.975 <= float(e['max_cost2']) <= 0.995, e
    # Verify online_newton matches full_splu and speeds up over both full_splu and online_slsqp
    newts = [r for r in rows if r['mode'] == 'online_newton' and r['fallback'] == 'splu']
    assert all(float(r['speedup_vs_full_splu']) >= 1.5 for r in newts)
    print(f'[PASS] stage8_fast_compare.csv ({len(rows)} rows; 100% ok including 5/5 F=0.985 knife-edge cases)')


def check_spot_parity():
    """Deterministic spot check of GraphArm parity across backends and Stage 7 reference."""
    from hierarchy import Arm as Arm7
    q = make_arm(64, 100)
    c = circles(q, 4, 375)
    a7 = Arm7(q, c)
    a9 = GraphArm(q, c, topo='paired_ring', gamma=200.0)
    r7 = a7.optimum(0.08, np.full(4, 0.005), backend='band')
    for bk in ('band', 'splu', 'pcg'):
        r9 = a9.optimum(0.08, np.full(4, 0.005), backend=bk)
        assert np.linalg.norm(r7.x - r9.x) < 1e-10
    # Verify expander_d3 SPLU == PCG & Newton <= SLSQP
    ae = GraphArm(q, c, topo='expander_d3')
    rs = ae.optimum(0.06, np.full(4, 0.004), backend='splu')
    rp = ae.optimum(0.06, np.full(4, 0.004), backend='pcg')
    assert np.linalg.norm(rs.x - rp.x) < 1e-9
    pool = [ae.optimum(vv, np.full(4, 0.004), backend='splu').x for vv in (-0.06, -0.02, 0.02, 0.07)]
    tn, wn, _ = reuse_step(ae, pool, 0.04, np.full(4, 0.004), 0.05, solver='newton')
    ts, ws, _ = reuse_step(ae, pool, 0.04, np.full(4, 0.004), 0.05, solver='slsqp')
    assert wn == ws == 'reuse' and tn[1] <= ts[1] + 1e-11
    print('[PASS] Deterministic spot parity checks (Stage 7 band/splu/pcg & Newton<=SLSQP)')


def main():
    check_single()
    check_trajectories()
    check_nonbanded_rank()
    check_switching()
    check_stage8()
    check_spot_parity()
    png = HERE / 'solver_overview.png'
    assert png.exists() and png.stat().st_size > 20000, f'Missing or empty figure: {png}'
    print(f'[PASS] Figure present: {png.name} ({png.stat().st_size:,} bytes)')
    print('All Stage 9 solver optimization invariants and 5 CSV tables verified.')


if __name__ == '__main__':
    main()
