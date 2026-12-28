"""Read-only auditor for all Stage 8 (Stage 3 + Stage 7 bifurcation integration) CSVs.
Does not overwrite any files. Checks exact invariants and counts.
"""
from pathlib import Path
import csv
import numpy as np

HERE = Path(__file__).resolve().parent


def read(name):
    with (HERE / (name + '.csv')).open(encoding='utf8') as f:
        return list(csv.DictReader(f))


# 1) Thresholds & 4-regime sweep
th = read('thresholds_64')[0]
P0, P1, P2 = float(th['P0_min']), float(th['P1_auto_R']), float(th['P2_1bit_R'])
assert 0.35 < P0 < P1 < P2
assert P1 - P0 > 0.10 and P2 > 2.0 * P1
assert float(th['t_dead_latest_ok']) == 4.5 and float(th['t_dead_earliest_fail']) == 5.0

reg = read('regimes')
assert len(reg) == 23
assert set(r['regime'] for r in reg) == {'AUTONOMOUS_MIN', 'AUTONOMOUS_WIDE', 'BRANCH_1BIT', 'INFEASIBLE'}

# 2) Dynamic deadline monotonicity
dl = read('deadline')
assert len(dl) == 21
for r in dl:
    t_ask = float(r['t_ask'])
    assert (r['phase2_ok'] == 'True') == (t_ask <= 4.5 + 1e-9)

# 3) Drift sweep & C-arch boundary stress
dr = read('drift_sweep')
assert len(dr) == 150  # 5 postures x 6 levels x 5 controllers
for cname, expected_ok in [('full', 30), ('fixed_0.05', 28), ('fixed_0.01', 30),
                           ('fixed_0.0005', 30), ('adaptive', 30)]:
    sub = [r for r in dr if r['controller'] == cname]
    assert len(sub) == 30 and sum(r['ok'] == 'True' for r in sub) == expected_ok
edge_f05 = [r for r in dr if r['controller'] == 'fixed_0.05' and float(r['rel_level']) == 0.999]
edge_adp = [r for r in dr if r['controller'] == 'adaptive' and float(r['rel_level']) == 0.999]
assert sum(r['ok'] == 'True' for r in edge_f05) == 3
assert sum(r['ok'] == 'True' for r in edge_adp) == 5
assert np.mean([float(r['drift_p1']) for r in edge_adp]) < 0.1 * np.mean([float(r['drift_p1']) for r in edge_f05])
assert np.mean([float(r['certified_drift_bound']) for r in edge_adp]) < np.mean(
    [float(r['certified_drift_bound']) for r in dr if r['controller'] == 'fixed_0.0005' and float(r['rel_level']) == 0.999]
)

cs = read('drift_carch_stress')
assert len(cs) == 60  # 4 geometries x 3 F_full levels x 5 controllers
assert all(r['ok'] == 'True' for r in cs)

# 4) Constant-nonlinearity n-scaling (32..256)
sc = read('scaling_n')
assert len(sc) == 12
assert all(r['adapt_ok'] == 'True' for r in sc)
assert all(float(r['reuse_rate']) > 0.90 for r in sc)
p1s = [float(r['P1_auto']) for r in sc]
assert max(p1s) - min(p1s) < 0.01

# 5) 64-DOF 3-branch 1-bit cover
tb = read('three_branch_64')
assert len(tb) == 3
assert {int(r['policy_bit']) for r in tb} == {0, 1}
assert all(r['ok'] == 'True' and float(r['reuse_rate']) > 0.93 and float(r['min_gap']) > 0.03 for r in tb)

print('All Stage 8 bifurcation integration invariants and 7 CSV tables verified.')
