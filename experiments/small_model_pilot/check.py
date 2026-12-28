"""Read-only invariant auditor for small_model_pilot/ CSVs and paper figure."""
from pathlib import Path
import csv

HERE = Path(__file__).resolve().parent


def load_csv(name):
    p = HERE / name
    assert p.exists(), f'Missing {p}'
    with p.open('r', encoding='utf8') as f:
        rows = list(csv.DictReader(f))
    assert len(rows) > 0, f'Empty {p}'
    return rows


def main():
    # 1. Exp A1
    a1 = load_csv('expA1_minijepa_worldmodel.csv')
    assert len(a1) == 9
    for n_tr in (30, 80, 160):
        by = {r['method']: r for r in a1 if int(r['n_train']) == n_tr}
        # Passive hand-only hits ambiguity ceiling < 0.70 even at N=160
        assert float(by['Passive-HandOnly-JEPA']['bal_acc_mean']) < 0.70
        # Active Limitator beats both passive baselines on continuous F2_MAE by >2x at every N
        assert float(by['Active-Limitator-JEPA']['f2_mae_mean']) < 0.5 * float(by['Passive-Full64-JEPA']['f2_mae_mean'])
        assert float(by['Active-Limitator-JEPA']['f2_mae_mean']) < 0.3 * float(by['Passive-HandOnly-JEPA']['f2_mae_mean'])
        # Both datasets contain non-trivial infeasible cases (zero trivial 100%-ok confound)
        assert 0.35 < float(by['Passive-HandOnly-JEPA']['test_ok_rate']) < 0.65
        assert 0.65 < float(by['Active-Limitator-JEPA']['test_ok_rate']) < 0.90
    print('[PASS] expA1_minijepa_worldmodel.csv (9 rows, 3 seeds each)')

    # 2. Exp A2 (3 seeds = 18 rollouts per method)
    a2_s = load_csv('expA2_tiny_policy_seeds.csv')
    a2 = load_csv('expA2_tiny_policy.csv')
    assert len(a2_s) == 18 and len(a2) == 6
    by = {r['method']: r for r in a2}
    assert float(by['Direct-64']['pass_rate']) == 0.0
    assert float(by['Filter-64']['pass_rate']) == 0.0 and float(by['Filter-64']['budget_viol_pct']) > 50.0
    assert float(by['Limitator-Pure-ML']['pass_rate']) > float(by['Static-Quad-4']['pass_rate'])
    assert float(by['Limitator-Pure-ML']['budget_viol_pct']) == 0.0
    assert float(by['Limitator-Cert']['pass_rate']) == 1.0 and float(by['Limitator-Cert']['coll_pct']) == 0.0
    assert float(by['Limitator-Cert-CE']['pass_rate']) == 1.0
    assert float(by['Limitator-Cert-CE']['ml_accept_pct']) > float(by['Limitator-Cert']['ml_accept_pct'])
    print('[PASS] expA2_tiny_policy.csv & seeds (18 seed rows, 6 aggregated methods)')

    # 3. Exp B1 & B2
    b1 = load_csv('expB1_subspace_train_summary.csv')
    b2 = load_csv('expB2_noisy_sgd_boundary.csv')
    by_b1 = {r['method']: r for r in b1}
    assert float(by_b1['Certified-Limitator-GN']['r2_end_val_mse']) <= float(by_b1['Full-Adam']['r2_end_val_mse']) * 1.1
    assert float(by_b1['Static-LowRank']['r2_end_val_mse']) > 10.0 * float(by_b1['Certified-Limitator-GN']['r2_end_val_mse'])
    assert float(b2[0]['reuse_pct']) > 30.0 and float(b2[-1]['reuse_pct']) == 0.0
    print('[PASS] expB1 & expB2 CSVs (certified dynamic-rank training + noisy SGD boundary)')

    fig = HERE / 'small_model_paper_fig.png'
    assert fig.exists() and fig.stat().st_size > 20000
    print(f'[PASS] Figure present: {fig.name} ({fig.stat().st_size:,} bytes)')
    print('All small_model_pilot invariants and 5 CSV tables verified.')


if __name__ == '__main__':
    main()
