"""Audit & patch verification for Stage 5 (coupled/).
1) General D_cut outer relaxation valid for arbitrary positive grounding K = D0 + L_graph.
2) Tolerance-band safe assess_safe() handling [truth - GUARD, truth + GUARD].
3) Coupling-paired 4-joint block partition vs physical 4-joint block partition
   on the exact Stage 5 sparse & paired benchmarks (n=32, 64).
Requires Python 3 and NumPy.
"""
from pathlib import Path
import csv
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / 'coupled'))
import arm as s5a
import experiment as s5e

GUARD = s5e.GUARD
BLOCK = s5e.BLOCK
COST = s5e.COST


def write_csv(name, rows):
    with (HERE / name).open('w', newline='', encoding='utf8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def bounds_general(J, K, idx, V, r):
    """Sound inner/outer bounds for ANY K = diag(d0) + L_graph with d0 > 0
    and non-positive off-diagonals (not restricted to d0 = 1).
    """
    n = len(K)
    idx = np.asarray(idx, dtype=int)
    mask = np.zeros(n, dtype=bool)
    mask[idx] = True
    comp = np.flatnonzero(~mask)

    # Grounding diagonal d0 = K @ 1 (strictly positive for PD Laplacian + grounding)
    d0 = K.sum(axis=1)
    assert np.all(d0 > 1e-12)

    Kss = K[np.ix_(idx, idx)]
    JS = J[:, idx]
    lo = JS @ np.linalg.solve(Kss, JS.T)

    # Exact cut degree for every i in S: sum_{j not in S} (-K_ij)
    if len(comp) > 0:
        d_cut = -K[np.ix_(idx, comp)].sum(axis=1)
        assert np.all(d_cut >= -1e-12)
        internal = Kss - np.diag(np.maximum(0.0, d_cut))
        Jbar = J[:, comp]
        ext = (Jbar / d0[comp][None, :]) @ Jbar.T
    else:
        internal = Kss
        ext = np.zeros((len(J), len(J)))

    hi = JS @ np.linalg.solve(internal, JS.T) + ext
    if np.linalg.eigvalsh(lo)[0] < 1e-10:
        return np.full_like(V, -np.inf, dtype=float), s5a.limit(hi, V, r)
    return s5a.limit(lo, V, r), s5a.limit(hi, V, r)


def assess_safe(levels, b, truth, stages):
    """Handles samples falling strictly inside [truth - GUARD, truth + GUARD]
    at the full-arm stage as explicit UNCERTAIN instead of crashing.
    """
    pending = np.ones_like(b, dtype=bool)
    accept = np.zeros_like(pending)
    reject = np.zeros_like(pending)
    reached = np.zeros_like(b)
    rounds = np.zeros_like(b)
    for j in stages:
        lo, hi = levels[j - 1]
        rounds += pending
        reached[pending] = j * BLOCK
        accept |= pending & (b < lo - GUARD)
        reject |= pending & (b > hi + GUARD)
        pending &= s5e.unresolved(lo, hi, b)
    uncertain = pending
    # All decided queries must match ground truth exactly
    decided = ~uncertain
    assert np.array_equal(accept[decided], (b <= truth)[decided])
    assert np.array_equal(reject[decided], (b > truth)[decided])
    return dict(
        mean_scope=float(reached.mean()),
        mean_rounds=float(rounds.mean()),
        full_pct=float(100.0 * np.mean(reached == BLOCK * len(levels))),
        mean_pass_scope=float(reached[accept].mean()) if accept.any() else 0.0,
        mean_cost=float((reached + COST * rounds).mean()),
        uncertain_count=int(uncertain.sum()),
    )


def run_general_dcut_and_tol_test():
    """1) Verify bounds_general matches arm.bounds to 1e-15 on unit grounding,
       and stays 100% sound on nonuniform grounding where old arm.bounds fails.
    2) Verify assess_safe cleanly flags a tolerance-band tie where old assess fails.
    """
    rng = np.random.default_rng(505)
    n = 32
    K_unit, _ = s5a.metric(n, 'paired')
    q = s5a.posture(n, rng)
    J = s5a.jac(q)
    V = rng.uniform(0.05, 0.30, 20)
    idx = np.arange(12)
    lo_old, hi_old = s5a.bounds(J, K_unit, idx, V, s5a.budget(n))
    lo_new, hi_new = bounds_general(J, K_unit, idx, V, s5a.budget(n))
    assert np.max(np.abs(lo_old - lo_new)) < 1e-13
    assert np.max(np.abs(hi_old - hi_new)) < 1e-13

    # Non-uniform grounding: d0 in [0.15, 0.35] on a chain (strictly PD, lighter grounding than 1.0)
    # Old arm.bounds hardcodes grounding=1.0 -> assumes system is stiffer than reality -> UNSOUND hi < truth!
    K_chain, _ = s5a.metric(n, 'chain')
    d0 = rng.uniform(0.15, 0.35, n)
    K_non = K_chain - np.eye(n) + np.diag(d0)
    truth = s5a.independent(J, K_non, V, s5a.budget(n))
    lo_g, hi_g = bounds_general(J, K_non, idx, V, s5a.budget(n))
    assert np.all(lo_g <= truth + GUARD) and np.all(hi_g >= truth - GUARD)
    old_crashed = False
    old_unsound_cnt = 0
    old_max_unsound = 0.0
    try:
        _, hi_o = s5a.bounds(J, K_non, idx, V, s5a.budget(n))
        old_unsound_cnt = int(np.sum(hi_o < truth - 1e-6))
        old_max_unsound = float(np.max(truth - hi_o))
    except Exception:
        old_crashed = True
    assert old_crashed or old_unsound_cnt > 0

    # Tolerance-band test: only entry 0 falls strictly inside [truth - GUARD, truth]
    b_tie = truth - 0.01
    b_tie[0] = truth[0] - 5e-10
    levels_full = [(truth, truth)]
    old_assess_crashed = False
    try:
        s5e.assess(levels_full, b_tie, truth, [1])
    except AssertionError:
        old_assess_crashed = True
    assert old_assess_crashed
    res_safe = assess_safe(levels_full, b_tie, truth, [1])
    assert res_safe['uncertain_count'] == 1

    write_csv('stage5_bugfixes.csv', [dict(
        unit_max_diff=float(max(np.max(np.abs(lo_old - lo_new)), np.max(np.abs(hi_old - hi_new)))),
        nonuniform_old_crashed=old_crashed,
        nonuniform_old_unsound_cnt=old_unsound_cnt,
        nonuniform_new_sound=True,
        tol_tie_old_assess_crashed=old_assess_crashed,
        tol_tie_new_uncertain_cnt=res_safe['uncertain_count'],
    )])
    print(f'Stage 5 bugfixes verified: nonuniform old_crashed={old_crashed} unsound={old_unsound_cnt}; '
          f'tol-tie old crashed={old_assess_crashed}, new uncertain=1')


def paired_block_indices(n, order):
    """Each 4-joint block k contains {2k, 2k+1, 2k+n/2, 2k+1+n/2}.
    Zero long-range bridges cross block boundaries!
    """
    h = n // 2
    out = []
    for k in order:
        out.extend([2 * k, 2 * k + 1, 2 * k + h, 2 * k + 1 + h])
    return np.array(out, dtype=int)


def physical_block_indices(n, order):
    return s5e.indices(order)


def fit_and_eval_partition(n, graph, mode):
    K, _ = s5a.metric(n, graph)
    train = s5e.cases(n, K, 60, 171)
    test = s5e.cases(n, K, 200, 391)
    idx_fn = paired_block_indices if mode == 'paired_blocks' else physical_block_indices
    n_blocks = n // BLOCK

    def env_mode(data, order):
        J, V, _, truth, _, _ = data
        idx = idx_fn(n, order)
        lo, hi = np.array([bounds_general(j, K, idx, v, s5a.budget(n)) for j, v in zip(J, V)]).transpose(1, 0, 2)
        assert (lo <= truth + GUARD).all() and (hi >= truth - GUARD).all()
        return lo, hi

    # Greedy block ordering on training broad workload
    used = []
    pending = np.ones_like(train[2], dtype=bool)
    while len(used) < n_blocks:
        best = None
        for j in range(n_blocks):
            if j in used:
                continue
            lo, hi = env_mode(train, used + [j])
            mask = s5e.unresolved(lo, hi, train[2]) & pending
            key = (int(mask.sum()), float(np.mean(hi - lo)), j)
            if best is None or key < best[0]:
                best = key, mask
        used.append(best[0][2])
        pending = best[1]

    train_levels = [env_mode(train, used[:i]) for i in range(1, n_blocks + 1)]
    test_levels = [env_mode(test, used[:i]) for i in range(1, n_blocks + 1)]
    for (a, b), (c, d) in zip(test_levels, test_levels[1:]):
        assert (a <= c + GUARD).all() and (d <= b + GUARD).all()

    rows = []
    for task, req, fit_idx in [('broad', test[2], 2), ('boundary', test[4], 2), ('boundary_refit', test[4], 4)]:
        stages = s5e.fit_schedule(train_levels, train[fit_idx], COST)
        stats = assess_safe(test_levels, req, test[3], stages)
        rows.append(dict(
            n=n, graph=graph, partition=mode, task=task,
            scopes=' '.join(str(j * BLOCK) for j in stages),
            **stats,
        ))
    return rows


def run_partition_comparison():
    rows = []
    for n in (32, 64):
        for graph in ('sparse', 'paired'):
            for mode in ('physical_blocks', 'paired_blocks'):
                res = fit_and_eval_partition(n, graph, mode)
                rows.extend(res)
                b_row = [r for r in res if r['task'] == 'boundary'][0]
                g_row = [r for r in res if r['task'] == 'broad'][0]
                print(f"n={n:2d} {graph:6s} {mode:15s} | broad={g_row['mean_scope']:5.2f} (cost={g_row['mean_cost']:5.2f}) | "
                      f"boundary={b_row['mean_scope']:5.2f} (cost={b_row['mean_cost']:5.2f}, full={b_row['full_pct']:5.1f}%)",
                      flush=True)
    write_csv('stage5_partition_comparison.csv', rows)


if __name__ == '__main__':
    run_general_dcut_and_tol_test()
    run_partition_comparison()
