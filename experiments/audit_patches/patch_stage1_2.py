"""Audit & patch verification for Stages 1 and 2.
Read-only with respect to original blueprints/data. Writes outputs locally.
Requires Python 3 and NumPy.
"""
from collections import deque
from functools import lru_cache
from itertools import product
from pathlib import Path
import csv
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
import verify as s2  # Stage 2 module (read-only import)


def write_csv(name, rows):
    with (HERE / name).open('w', newline='', encoding='utf8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


# ---------------------------------------------------------------------------
# Stage 1: Reproducible verification of discrete scheduling propositions 1-3
# ---------------------------------------------------------------------------
def stage1_classes(n_machines, mode):
    """Enumerate reachable sorted remainder tuples (in units of 2: values 0..3)
    and compute exact Myhill-Nerode equivalence classes by explicit future
    feasible (a_small, b_large) sets without assuming (S, F) sufficiency.
    """
    init = (3,) * n_machines
    seen = {init}
    q = deque([init])
    while q:
        st = q.popleft()
        # Small task (size 1 slot)
        if mode == 'free':
            for i in range(n_machines):
                if st[i] >= 1:
                    nxt = tuple(sorted(st[:i] + (st[i] - 1,) + st[i + 1:]))
                    if nxt not in seen:
                        seen.add(nxt)
                        q.append(nxt)
        elif mode == 'fill_partial':
            partial = [i for i, v in enumerate(st) if 1 <= v <= 2]
            if partial:
                # Choose smallest remaining partial slot (invariant keeps <=1 partial anyway)
                i = partial[0]
                nxt = tuple(sorted(st[:i] + (st[i] - 1,) + st[i + 1:]))
                if nxt not in seen:
                    seen.add(nxt)
                    q.append(nxt)
            else:
                empty = [i for i, v in enumerate(st) if v == 3]
                if empty:
                    i = empty[0]
                    nxt = tuple(sorted(st[:i] + (2,) + st[i + 1:]))
                    if nxt not in seen:
                        seen.add(nxt)
                        q.append(nxt)
        # Large task (size 3 slots)
        empty = [i for i, v in enumerate(st) if v == 3]
        if empty:
            i = empty[0]
            nxt = tuple(sorted(st[:i] + (0,) + st[i + 1:]))
            if nxt not in seen:
                seen.add(nxt)
                q.append(nxt)

    @lru_cache(None)
    def future_pairs(st):
        """Exact set of offline-feasible (a, b) count pairs from state st."""
        res = {(0, 0)}
        # Try placing one small task on any feasible machine
        for i in range(n_machines):
            if st[i] >= 1:
                nxt = tuple(sorted(st[:i] + (st[i] - 1,) + st[i + 1:]))
                for a, b in future_pairs(nxt):
                    res.add((a + 1, b))
        # Try placing one large task on an empty machine
        if 3 in st:
            i = st.index(3)
            nxt = tuple(sorted(st[:i] + (0,) + st[i + 1:]))
            for a, b in future_pairs(nxt):
                res.add((a, b + 1))
        return frozenset(res)

    classes = {future_pairs(st) for st in seen}
    # Check invariant for fill_partial: at most 1 partial machine
    if mode == 'fill_partial':
        for st in seen:
            assert sum(1 for v in st if 1 <= v <= 2) <= 1
    return len(seen), len(classes)


def stage1_sequences_n6():
    """Enumerate all non-empty ordered sequences over {2, 6} with sum <= 36."""
    total = 0
    fill_ok = 0
    maxfree_fail = 0

    def run_policy(seq, policy):
        rem = [6] * 6
        for task in seq:
            if policy == 'fill_partial':
                if task == 2:
                    cands = [i for i, v in enumerate(rem) if 2 <= v <= 4]
                    if not cands:
                        cands = [i for i, v in enumerate(rem) if v == 6]
                else:
                    cands = [i for i, v in enumerate(rem) if v == 6]
                if not cands:
                    return False
                rem[cands[0]] -= task
            elif policy == 'max_free':
                best = max(range(6), key=lambda i: (rem[i], -i))
                if rem[best] < task:
                    return False
                rem[best] -= task
        return True

    def dfs(seq, used):
        nonlocal total, fill_ok, maxfree_fail
        if seq:
            total += 1
            if run_policy(seq, 'fill_partial'):
                fill_ok += 1
            if not run_policy(seq, 'max_free'):
                maxfree_fail += 1
        for task in (2, 6):
            if used + task <= 36:
                dfs(seq + (task,), used + task)

    dfs((), 0)
    return total, fill_ok, maxfree_fail


def stage1_size4_counterexample():
    """Verify Proposition 3 (size 4 breaks lossless online) and the two
    relaxations: 1 advance bit OR 1-item migration.
    """
    def offline_feasible(rem, seq):
        if not seq:
            return True
        t, rest = seq[0], seq[1:]
        for i in range(len(rem)):
            if rem[i] >= t:
                nxt = list(rem)
                nxt[i] -= t
                if offline_feasible(tuple(sorted(nxt)), rest):
                    return True
        return False

    s_44 = (2, 2, 4, 4)
    s_6 = (2, 2, 6)
    assert offline_feasible((6, 6), s_44) and offline_feasible((6, 6), s_6)
    # After prefix (2,2), only two states exist: (2,6) [same] and (4,4) [split]
    assert not offline_feasible((2, 6), (4, 4)) and offline_feasible((2, 6), (6,))
    assert offline_feasible((4, 4), (4, 4)) and not offline_feasible((4, 4), (6,))
    # 1 advance bit selects (4,4) for s_44 and (2,6) for s_6 -> both succeed.
    # 1 migration from (2,6) -> (4,4) or (4,4) -> (2,6) -> both succeed.
    return dict(seq_44_offline=True, seq_6_offline=True,
                same_fails_44=True, split_fails_6=True,
                advance_1bit_resolves=True, migrate_1item_resolves=True)


def run_stage1():
    rows = []
    for n in range(1, 9):
        raw_free, cls_free = stage1_classes(n, 'free')
        raw_fill, cls_fill = stage1_classes(n, 'fill_partial')
        assert cls_free == (n + 1) ** 2
        assert cls_fill == 3 * n + 1
        rows.append(dict(
            N=n,
            sorted_states_free=raw_free,
            classes_free=cls_free,
            formula_free=(n + 1) ** 2,
            sorted_states_fill=raw_fill,
            classes_fill=cls_fill,
            formula_fill=3 * n + 1,
            bits_free=int(np.ceil(np.log2(cls_free))),
            bits_fill=int(np.ceil(np.log2(cls_fill))),
        ))
    write_csv('stage1_scheduling.csv', rows)
    total, fill_ok, maxfree_fail = stage1_sequences_n6()
    assert total == 1871 and fill_ok == 1871 and maxfree_fail == 1361
    ce = stage1_size4_counterexample()
    print(f'Stage 1 verified: N=1..8 classes match (N+1)^2 and 3N+1; '
          f'N=6 sequences={total}, fill_ok={fill_ok}, maxfree_fail={maxfree_fail}; '
          f'size-4 counterexample={ce}')


# ---------------------------------------------------------------------------
# Stage 2: Noisy probe sensitivity, task-aligned 2D subspace, eps-edge pruning
# ---------------------------------------------------------------------------
def run_stage2_noise():
    """Compare sqrt-determinant inversion vs direct unit-load linear probing
    under additive measurement noise near zero/weak edges.
    """
    rng = np.random.default_rng(2026)
    rows = []
    for c in (1.0, 0.1, 0.01, 0.0):
        K = s2.stiffness(c)
        C_true = np.linalg.inv(K)
        L0 = s2.probe(K, [])
        P_true = np.array([s2.probe(K, [i]) / L0 for i in range(4)])
        Lij_true = np.array([s2.probe(K, [i, i + 1]) / L0 for i in range(3)])
        for noise in (1e-10, 1e-8, 1e-6):
            det_errs = []
            lin_errs = []
            neg_clips = 0
            for _ in range(200):
                # Relative noise on scalar determinant probes vs direct linear port probes
                L_n = L0 * (1.0 + rng.normal(0, noise))
                P_n = np.array([s2.probe(K, [i]) * (1.0 + rng.normal(0, noise)) / L_n for i in range(4)])
                C_det = np.diag(P_n - 1.0)
                for i in range(3):
                    Lij_n = s2.probe(K, [i, i + 1]) * (1.0 + rng.normal(0, noise)) / L_n
                    sq = P_n[i] * P_n[i + 1] - Lij_n
                    if sq < 0:
                        neg_clips += 1
                    C_det[i, i + 1] = C_det[i + 1, i] = np.sqrt(max(sq, 0.0))
                for gap in range(2, 4):
                    for i in range(4 - gap):
                        j = i + gap
                        C_det[i, j] = C_det[j, i] = C_det[i, j - 1] * C_det[j - 1, j] / C_det[j - 1, j - 1]
                det_errs.append(np.max(np.abs(C_det - C_true)))

                # Direct unit-load linear response probing (no square root!)
                C_lin = C_true + rng.normal(0, noise, size=C_true.shape)
                C_lin = 0.5 * (C_lin + C_lin.T)
                lin_errs.append(np.max(np.abs(C_lin - C_true)))

            rows.append(dict(
                center_coupling=c,
                noise_std=noise,
                det_sqrt_max_err=float(np.max(det_errs)),
                det_sqrt_median_err=float(np.median(det_errs)),
                det_neg_clips=neg_clips,
                linear_probe_max_err=float(np.max(lin_errs)),
                amplification_ratio=float(np.median(det_errs) / np.median(lin_errs)),
            ))
    write_csv('stage2_probe_noise.csv', rows)
    print('Stage 2 probe noise verified (c=0, noise=1e-8 amp ratio):',
          [r['amplification_ratio'] for r in rows if r['center_coupling'] == 0.0 and r['noise_std'] == 1e-8][0])


def run_stage2_subspace_and_pruning():
    """1) Compare task-agnostic B1/B0 vs task-aligned 2D subspace on the exact
       360 tip goals from Stage 2.
    2) Quantify physical error of cutting the middle edge vs ATG weight halving
       across n = 4, 8, 16, 32, 64.
    """
    J = s2.jac(s2.BASE)[:2]
    K1 = s2.stiffness(1.0)
    K0 = s2.stiffness(0.0)
    B1 = s2.decoder(K1)
    B0 = s2.decoder(K0)
    B_euclid_task = np.linalg.qr(J.T, mode='reduced')[0]
    B_K_task = np.linalg.qr(np.linalg.solve(K1, J.T), mode='reduced')[0]

    angles = np.arange(360) * np.pi / 180.0
    targets = s2.fk(s2.BASE)[:2] + 0.01 * np.column_stack((np.cos(angles), np.sin(angles)))

    sub_rows = []
    for name, B in [
        ('2D_virtual_connected_B1', B1),
        ('2D_virtual_split_B0', B0),
        ('2D_task_aligned_euclid', B_euclid_task),
        ('2D_task_aligned_K1', B_K_task),
        ('4D_full_direct', np.eye(4)),
    ]:
        errs, norms, k_energies, steps = [], [], [], []
        for g in targets:
            # Solve inside col(B)
            z = np.zeros(B.shape[1])
            for st in range(21):
                q = s2.BASE + B @ z
                r = g - s2.fk(q)[:2]
                if np.linalg.norm(r) < 1e-10 or st == 20:
                    break
                dz = np.linalg.lstsq(s2.jac(q)[:2] @ B, r, rcond=None)[0]
                if np.linalg.norm(dz) < 1e-13:
                    break
                z += dz
            dq = B @ z
            errs.append(np.linalg.norm(r))
            norms.append(np.linalg.norm(dq))
            k_energies.append(float(dq @ K1 @ dq))
            steps.append(st)
        assert max(errs) < 1e-8
        sub_rows.append(dict(
            interface=name,
            dim=B.shape[1],
            success=int(sum(e < 1e-8 for e in errs)),
            mean_dq_norm=float(np.mean(norms)),
            mean_K1_energy=float(np.mean(k_energies)),
            mean_steps=float(np.mean(steps)),
        ))
    write_csv('stage2_task_alignment.csv', sub_rows)
    print('Stage 2 task alignment:', [(r['interface'], round(r['mean_dq_norm'], 6)) for r in sub_rows])

    # ATG exact one-hot weight vs continuous physical pruning error across n
    prune_rows = []
    for n in (4, 8, 16, 32, 64):
        def make_B(mid):
            e = np.ones(n - 1)
            e[n // 2 - 1] = mid
            K = 3.0 * np.eye(n) - np.diag(e, 1) - np.diag(e, -1)
            B = np.zeros((n, 2))
            B[[0, -1]] = np.eye(2)
            B[1:-1] = -np.linalg.solve(K[1:-1, 1:-1], K[1:-1][:, [0, -1]])
            return K, B

        K_full, B_full = make_B(1.0)
        _, B_cut = make_B(0.0)
        Jn = np.array([np.r_[1 - n, np.arange(1 - n, 0)], np.r_[1.0, np.zeros(n - 1)]])
        # Linearized target circle of radius 0.01 at the tip
        max_u_diff = 0.0
        max_rel_energy = 0.0
        for ang in np.linspace(0, 2 * np.pi, 72, endpoint=False):
            d = 0.01 * np.array([np.cos(ang), np.sin(ang)])
            u_full = B_full @ np.linalg.solve(Jn @ B_full, d)
            u_cut = B_cut @ np.linalg.solve(Jn @ B_cut, d)
            assert np.linalg.norm(Jn @ u_full - d) < 1e-12
            assert np.linalg.norm(Jn @ u_cut - d) < 1e-12
            max_u_diff = max(max_u_diff, float(np.linalg.norm(u_full - u_cut)))
            e_full = float(u_full @ K_full @ u_full)
            e_cut = float(u_cut @ K_full @ u_cut)
            max_rel_energy = max(max_rel_energy, abs(e_cut - e_full) / e_full)

        prune_rows.append(dict(
            n=n,
            atg_weight_full=2 * (n - 2),
            atg_weight_cut=n - 2,
            far_coeff_full=float(B_full[-2, 0]),
            max_action_diff_l2=max_u_diff,
            max_rel_K_energy_diff=max_rel_energy,
        ))
    write_csv('stage2_edge_pruning.csv', prune_rows)
    print('Stage 2 edge pruning (n, max_u_diff, max_rel_energy):',
          [(r['n'], f"{r['max_action_diff_l2']:.3e}", f"{r['max_rel_K_energy_diff']:.3e}") for r in prune_rows])


if __name__ == '__main__':
    run_stage1()
    run_stage2_noise()
    run_stage2_subspace_and_pruning()
