"""Read-only auditor for all Stage 1-6 audit patch CSV outputs.
Does not overwrite any files. Verifies exact mathematical invariants and counts.
"""
from pathlib import Path
import csv
import numpy as np

HERE = Path(__file__).resolve().parent


def read(name):
    with (HERE / (name + '.csv')).open(encoding='utf8') as f:
        return list(csv.DictReader(f))


# Stage 1
s1 = read('stage1_scheduling')
assert len(s1) == 8
for r in s1:
    n = int(r['N'])
    assert int(r['classes_free']) == (n + 1) ** 2
    assert int(r['classes_fill']) == 3 * n + 1

# Stage 2
s2n = read('stage2_probe_noise')
assert len(s2n) == 12
zero_1e8 = [r for r in s2n if float(r['center_coupling']) == 0.0 and float(r['noise_std']) == 1e-8][0]
assert float(zero_1e8['det_sqrt_max_err']) > 1000 * float(zero_1e8['linear_probe_max_err'])
s2t = read('stage2_task_alignment')
euclid = [r for r in s2t if r['interface'] == '2D_task_aligned_euclid'][0]
full4 = [r for r in s2t if r['interface'] == '4D_full_direct'][0]
assert int(euclid['success']) == 360 and abs(float(euclid['mean_dq_norm']) - float(full4['mean_dq_norm'])) < 1e-5
s2p = read('stage2_edge_pruning')
assert float([r for r in s2p if int(r['n']) == 64][0]['max_rel_K_energy_diff']) < 1e-11

# Stage 3
s3b = read('stage3_three_branches')
assert len(s3b) == 3 and {int(r['policy_bit']) for r in s3b} == {0, 1}
assert all(float(r['tip_err']) < 1e-10 and float(r['min_elbow_clearance']) >= -1e-10 for r in s3b)
s3d = read('stage3_dynamic_deadline')
assert len(s3d) == 27
assert all(float(r['min_clear_before']) >= -1e-7 and float(r['min_clear_after']) < -1e-4 for r in s3d)
s3l = read('stage3_full_link_audit')
assert len(s3l) == 5
assert all(float(r['P1_full_link_stationary']) < float(r['P1_elbow_only']) for r in s3l)

# Stage 4
s4w = read('stage4_weak_dominance')
assert len(s4w) == 6
assert [int(r['extra_sites_for_1e4']) for r in s4w] == sorted(int(r['extra_sites_for_1e4']) for r in s4w)
s4s = read('stage4_schedule_and_soundness')[0]
assert float(s4s['fixed_mean_cost']) > float(s4s['buggy_mean_cost'])
assert float(s4s['unsound_excess']) > 1e-4

# Stage 5
s5b = read('stage5_bugfixes')[0]
assert float(s5b['unit_max_diff']) < 1e-13
assert int(s5b['nonuniform_old_unsound_cnt']) == 20 and s5b['nonuniform_new_sound'] == 'True'
assert s5b['tol_tie_old_assess_crashed'] == 'True' and int(s5b['tol_tie_new_uncertain_cnt']) == 1
s5p = read('stage5_partition_comparison')
assert len(s5p) == 24 and all(int(r['uncertain_count']) == 0 for r in s5p)

# Stage 6
s6a = read('stage6_rank_adaptive')
assert len(s6a) == 41 and max(float(r['err']) for r in s6a) < 1e-7
s6b = read('stage6_feedback_earlystop')
assert len(s6b) == 108
for m in ('1', '4', '8'):
    for sc in ('0.8', '0.98', '1.25'):
        sub = [r for r in s6b if r['m'] == m and r['scale'] == sc]
        assert np.median([int(r['new_calls']) for r in sub]) <= np.median([int(r['old_calls']) for r in sub])
s6c = read('stage6_tail_aggregate')
assert len(s6c) == 120
decay80 = [r for r in s6c if r['profile'] == 'decay_0.65_63' and float(r['scale']) == 0.80]
assert sum(int(r['agg_stopped_p']) == 0 for r in decay80) == 20
s6d = read('stage6_vertical_feedback')
assert len(s6d) == 12
no_fb = max(float(r['max_y_err']) for r in s6d if r['y_feedback'] == 'False')
yes_fb = max(float(r['max_y_err']) for r in s6d if r['y_feedback'] == 'True')
assert yes_fb < no_fb / 5.0 and all(float(r['min_gap']) > 0 for r in s6d)

# Constant-nonlinearity GAMMA controls
g6 = read('gamma_control_stage6')
assert len(g6) == 72 and max(float(r['err']) for r in g6) < 1e-6
g7 = read('gamma_control_stage7')
assert len(g7) == 24
assert all(3 <= int(r['rank_1pct']) <= 5 for r in g7)
assert all(float(r['violation']) < 1e-8 and float(r['worst_sample_1pct']) <= float(r['bound_1pct']) + 1e-7 for r in g7)
assert min(max(float(r['left_quartic_share']), float(r['right_quartic_share'])) for r in g7) > 0.20
assert np.mean([float(r['left_quartic_share']) for r in g7 if int(r['n']) == 1024]) > 0.20
gsw = read('gamma_control_switching')
assert len(gsw) == 768

print('All Stage 1-6 audit patch invariants and 15 CSV tables verified.')
