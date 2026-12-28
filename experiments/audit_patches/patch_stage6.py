"""Audit & patch verification for Stage 6 (nonlinear/).
1) Rank-adaptive port planner via eigendecomposition (handles rank-deficient G
   from placement.py & repeat_test where Cholesky crashes).
2) Dual feedback.py early-stop certification (dual > 1 -> immediate INFEASIBLE)
   and graceful handling of infeasible queries.
3) Zero-tail-inspection l4 <= l2 tail-aggregate upper bound on both uniform
   63-term tails and decaying-weight 63-term tails.
4) Vertical tip-position drift feedback in motion.py over longer horizon.
Requires Python 3, NumPy, SciPy.
"""
from pathlib import Path
import csv
import sys
import numpy as np
from scipy.optimize import minimize

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / 'nonlinear'))
import model as s6m
import study as s6s
import pressure as s6p
import placement as s6pl
import feedback as s6fb


def write_csv(name, rows):
    with (HERE / name).open('w', newline='', encoding='utf8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


# ---------------------------------------------------------------------------
# 6A: Rank-adaptive port planner (eigendecomposition replaces Cholesky)
# ---------------------------------------------------------------------------
def planner_adaptive(G, V, b, gamma=s6m.GAMMA, tol=1e-11):
    """Accepts positive SEMIDEFINITE port Gram matrix G (e.g., collinear or
    same-link redundant obstacles). Automatically discovers effective rank r.
    """
    Gs = 0.5 * (G + G.T)
    eigvals, eigvecs = np.linalg.eigh(Gs)
    cutoff = max(float(eigvals[-1]), 1.0) * tol
    keep = eigvals > cutoff
    lam = eigvals[keep]
    Q = eigvecs[:, keep]
    T = Q * np.sqrt(lam)  # shape (len(G), r), T @ T.T = G_r
    m = len(b) + 1
    results = [
        s6m.solve(np.eye(len(lam)), T[m:], T[:m], None, np.r_[sgn * V, b], gamma=gamma)
        for sgn in (-1, 1)
    ]
    return results, Q, lam


def probe_adaptive_test(K, A, y, D, V, b, gamma=s6m.GAMMA):
    G, U = s6p.measure(K, A, y, D)
    res, Q, lam = planner_adaptive(G, V, b, gamma=gamma)
    Z = np.stack([t[0] for t in res], axis=1)  # (r, 2)
    commands = U @ (Q @ (Z / np.sqrt(lam)[:, None]))
    for i, sgn in enumerate([-1, 1]):
        x = commands[:, i]
        assert abs(y @ x) < 1e-9 and abs(A[0] @ x - sgn * V) < 1e-8 and np.max(b - A[1:] @ x) < 1e-8
        assert abs(s6m.value(x, K, D, gamma=gamma) - res[i][1]) < 1e-7
    return s6m.cost(res), len(lam), G.shape[0]


def run_stage6_rank_adaptive():
    rows = []
    # 1) All 40 cases from placement.py (20 same_link rank-deficient + 20 scattered)
    chol_crashes_same = 0
    for seed in range(60, 80):
        for same in (True, False):
            K, D, A, y = s6pl.placement(s6m.make_arm(64, seed), same)
            v = 0.06
            b = 0.008 * np.ones(4)
            ref = s6m.cost(s6m.both(K, D, A, y, v, b, compressed=False))
            crashed = False
            try:
                s6p.probe_test(K, A, y, D, v, b)
            except np.linalg.LinAlgError:
                crashed = True
            if same and crashed:
                chol_crashes_same += 1
            val, r_eff, raw_dim = probe_adaptive_test(K, A, y, D, v, b)
            assert abs(val - ref) < 1e-7
            assert r_eff == (5 if same else 7)
            rows.append(dict(
                case=f'placement_s{seed}', same_link=same, raw_G_dim=raw_dim,
                effective_rank=r_eff, old_cholesky_crashed=crashed,
                ref_cost=ref, adaptive_cost=val, err=abs(val - ref),
            ))
    # 2) Duplicated constraints + split quartic features from study.py:repeat_test
    K, D, A, y, V, b, *_ = s6s.sample(64, 4, 0)
    A2 = np.vstack((A, A[1], A[2]))
    b2 = np.r_[b, b[0] - 0.001, b[1] - 0.001]
    D2 = np.repeat(D[:2], 4, axis=0) / np.sqrt(2.0)
    ref_dup = s6m.cost(s6m.both(K, D[:2], A, y, V, b, compressed=False))
    crashed_dup = False
    try:
        s6p.probe_test(K, A2, y, D2, V, b2)
    except np.linalg.LinAlgError:
        crashed_dup = True
    assert crashed_dup
    val_dup, r_dup, raw_dup = probe_adaptive_test(K, A2, y, D2, V, b2)
    assert r_dup == 7 and abs(val_dup - ref_dup) < 1e-7
    rows.append(dict(
        case='repeat_test_collinear_split', same_link=True, raw_G_dim=raw_dup,
        effective_rank=r_dup, old_cholesky_crashed=crashed_dup,
        ref_cost=ref_dup, adaptive_cost=val_dup, err=abs(val_dup - ref_dup),
    ))
    write_csv('stage6_rank_adaptive.csv', rows)
    print(f'Stage 6A rank-adaptive planner verified: old Cholesky crashed on {chol_crashes_same}/20 same-link + repeat_test; '
          f'adaptive passed 41/41 with max err={max(r["err"] for r in rows):.3e}')


# ---------------------------------------------------------------------------
# 6B: Dual feedback early-stop certification & infeasible query handling
# ---------------------------------------------------------------------------
class _EarlyCertified(Exception):
    def __init__(self, decision, bound, calls):
        self.decision = decision
        self.bound = bound
        self.calls = calls


def coordinator_certified(plant, target, limit=1.0, feasible_tol=1e-5, max_calls=200):
    """Stops immediately once weak duality certifies INFEASIBLE (dual > limit)
    OR once primal feasibility is met with cost <= limit - margin.
    """
    best_dual = -np.inf

    def oracle(price):
        nonlocal best_dual
        resp, F = plant.respond(price)
        neg_dual = float(price @ (resp - target) - F)
        dual = -neg_dual
        if dual > best_dual:
            best_dual = dual
        if dual > limit + 1e-7:
            raise _EarlyCertified('INFEASIBLE', dual, plant.calls)
        viol = max(abs(resp[0] - target[0]), float(np.max(np.maximum(0.0, target[1:] - resp[1:]))))
        if viol < feasible_tol and F <= limit - 1e-4:
            raise _EarlyCertified('FEASIBLE', F, plant.calls)
        if plant.calls >= max_calls:
            raise _EarlyCertified('UNRESOLVED', best_dual, plant.calls)
        return neg_dual, resp - target

    try:
        opt = minimize(
            oracle, np.zeros(len(target)), jac=True, method='L-BFGS-B',
            bounds=[(None, None)] + [(0.0, None)] * (len(target) - 1),
            options={'ftol': 2e-15, 'gtol': 1e-10, 'maxiter': 200, 'maxls': 30},
        )
        resp, F = plant.respond(opt.x)
        dec = 'FEASIBLE' if F <= limit else 'INFEASIBLE'
        return dec, F, plant.calls
    except _EarlyCertified as e:
        return e.decision, e.bound, e.calls


def run_stage6_feedback_earlystop():
    rows = []
    for m in (1, 4, 8):
        for seed in range(110, 116):
            K, D, A, y, V, b, *_ = s6s.sample(64, m, seed)
            for factor in (0.80, 0.98, 1.25):
                for sgn in (-1, 1):
                    target = factor * np.r_[sgn * V, b]
                    ref = s6m.solve(K, D, A, y, target)[1]
                    truth = 'FEASIBLE' if ref <= 1.0 else 'INFEASIBLE'

                    # Original full-convergence coordinator
                    p_old = s6fb.Plant(K, D, A, y)
                    f_old, _, _, ok_old = s6fb.coordinator(p_old.respond, target)
                    old_calls = p_old.calls

                    # Certified early-stop coordinator
                    p_new = s6fb.Plant(K, D, A, y)
                    dec_new, val_new, new_calls = coordinator_certified(p_new, target)
                    assert dec_new == truth, (m, seed, factor, sgn, dec_new, truth, ref, val_new)
                    rows.append(dict(
                        m=m, seed=seed, scale=factor, sign=sgn, truth=truth,
                        ref_cost=ref, old_calls=old_calls, new_calls=new_calls,
                        old_ok=ok_old, speedup_ratio=old_calls / max(new_calls, 1),
                    ))
    # Also test a strictly contradictory infeasible request (two opposite requirements)
    K, D, A, y, V, b, *_ = s6s.sample(64, 1, 110)
    A_contra = np.vstack([A, -A[1:2]])  # requires A[1]x >= 0.05 AND -A[1]x >= 0.05 (impossible!)
    t_contra = np.array([0.05, 0.05, 0.05])
    p_contra = s6fb.Plant(K, D, A_contra, y)
    dec_c, bound_c, calls_c = coordinator_certified(p_contra, t_contra)
    assert dec_c == 'INFEASIBLE' and bound_c > 1.0

    write_csv('stage6_feedback_earlystop.csv', rows)
    for m in (1, 4, 8):
        for fac in (0.80, 0.98, 1.25):
            sub = [r for r in rows if r['m'] == m and r['scale'] == fac]
            print(f"Stage 6B m={m} scale={fac:.2f} ({sub[0]['truth']:10s}): "
                  f"old med={np.median([r['old_calls'] for r in sub]):5.1f} -> "
                  f"early med={np.median([r['new_calls'] for r in sub]):5.1f}", flush=True)
    print(f'Contradictory infeasible test: certified {dec_c} in {calls_c} calls (dual={bound_c:.3f})')


# ---------------------------------------------------------------------------
# 6C: Zero-tail-inspection l4 <= l2 tail-aggregate upper bound
# ---------------------------------------------------------------------------
def run_stage6_tail_aggregate():
    """Compare oracle upper bound (evaluating all 63 individual quartic terms)
    vs zero-tail-inspection aggregate bound:
      sum_{l in S_bar} (d_l^T x)^4 <= (x^T Sigma_bar x)^2,
    on BOTH uniform-weight high-rank tail and decaying-weight high-rank tail.
    """
    rows = []
    for profile in ('uniform_63', 'decay_0.65_63'):
        weights = np.ones(63) if profile == 'uniform_63' else 0.65 ** np.arange(63)
        # Apply weight w_l by scaling row d_l by w_l^(1/4), since (w_l^(1/4) d_l^T x)^4 = w_l (d_l^T x)^4
        row_scale = weights ** 0.25
        for m in (1, 4):
            for seed in range(10):
                K, D_raw, A, y, V, b, *_ = s6s.sample(64, m, seed)
                D = D_raw * row_scale[:, None]
                for scale in (0.80, 0.98, 1.03):
                    Vs, bs = V * scale, b * scale
                    truth = s6m.cost(s6m.both(K, D, A, y, Vs, bs, compressed=False))
                    # Solve quadratic relaxation (p = 0)
                    base = s6m.both(K, D[:0], A, y, Vs, bs, compressed=True)
                    lo0 = max(t[2] for t in base)
                    # Oracle upper bound at p = 0 (reads all 63 terms)
                    hi_oracle0 = max(s6m.value(t[0], K, D) for t in base)

                    # Aggregate upper bound at p = 0, 2, 4, 8 (reads ONLY retained S + Sigma_bar)
                    # Note: retain first p rows (no oracle sorting of unseen tail!)
                    dec_oracle = 'pass' if hi_oracle0 < 1 - 1e-7 else ('fail' if lo0 > 1 + 1e-7 else 'refine')
                    agg_stopped_p = 63
                    agg_decision = 'pass' if truth <= 1 else 'fail'
                    agg_hi0 = None
                    for p in (0, 2, 4, 8, 16, 32, 63):
                        sols = base if p == 0 else s6m.both(K, D[:p], A, y, Vs, bs, compressed=True)
                        lo_p = max(t[2] for t in sols)
                        if p < 63:
                            D_bar = D[p:]
                            Sigma_bar = D_bar.T @ D_bar
                            hi_p = max(
                                s6m.value(t[0], K, D[:p]) + s6m.GAMMA * float(t[0] @ Sigma_bar @ t[0]) ** 2
                                for t in sols
                            )
                        else:
                            hi_p = max(s6m.value(t[0], K, D) for t in sols)
                        assert lo_p <= truth + 1e-6 and hi_p >= truth - 1e-6
                        if p == 0:
                            agg_hi0 = hi_p
                        if hi_p < 1 - 1e-7:
                            agg_stopped_p = p
                            agg_decision = 'pass'
                            break
                        if lo_p > 1 + 1e-7:
                            agg_stopped_p = p
                            agg_decision = 'fail'
                            break
                    assert (agg_decision == 'pass') == (truth <= 1)
                    rows.append(dict(
                        profile=profile, m=m, seed=seed, scale=scale, truth=truth,
                        p0_lo=lo0, p0_hi_oracle=hi_oracle0, p0_hi_agg=agg_hi0,
                        oracle_p0_decided=(dec_oracle != 'refine'),
                        agg_stopped_p=agg_stopped_p,
                        agg_decision=agg_decision,
                    ))
    write_csv('stage6_tail_aggregate.csv', rows)
    for prof in ('uniform_63', 'decay_0.65_63'):
        sub80 = [r for r in rows if r['profile'] == prof and r['scale'] == 0.80]
        print(f"Stage 6C {prof:13s} @scale=0.80: "
              f"p0_oracle_pass={sum(r['oracle_p0_decided'] for r in sub80)}/{len(sub80)}, "
              f"p0_agg_pass={sum(r['agg_stopped_p'] == 0 for r in sub80)}/{len(sub80)}, "
              f"agg_med_p={np.median([r['agg_stopped_p'] for r in sub80]):.1f}, "
              f"mean_hi0_ratio={np.mean([r['p0_hi_agg']/r['p0_hi_oracle'] for r in sub80]):.2f}x",
              flush=True)


# ---------------------------------------------------------------------------
# 6D: Vertical position drift feedback in long-horizon motion.py
# ---------------------------------------------------------------------------
def simulate_vertical(seed, p, use_y_feedback, steps=1200, amp=0.07):
    n = 64
    m = 4
    dt = 0.015
    q = s6m.make_arm(n, seed)
    centers = s6m.circles(q, m, seed + 275)
    initial = s6m.points(q)[-1]
    normal0 = s6m.contacts(q, centers)[2]
    min_gap = np.inf
    max_x_err = 0.0
    max_y_err = 0.0
    peak_cost = 0.0
    for i in range(steps + 1):
        t = i * dt
        c = centers + 0.047 * (1.0 - np.cos(t)) * 0.5 * normal0
        dc = 0.047 * np.sin(t) * 0.5 * normal0
        K, D, A, y, gap, norm, _ = s6m.problem(q, c)
        D = D[:p]
        J2 = s6m.jac(q)[:2] * s6m.budget(n)
        tip = s6m.points(q)[-1]
        goal = initial + np.array([amp * np.sin(t), 0.0])
        min_gap = min(min_gap, float(np.min(gap)))
        max_x_err = max(max_x_err, float(abs(goal[0] - tip[0])))
        max_y_err = max(max_y_err, float(abs(goal[1] - tip[1])))
        if i == steps:
            break
        vx = amp * np.cos(t) + 4.0 * (goal[0] - tip[0])
        vy = 4.0 * (goal[1] - tip[1]) if use_y_feedback else 0.0
        b = (norm * dc).sum(axis=1) - s6m.ALPHA * gap
        if not use_y_feedback:
            # Original locked-y port solve
            G, U = s6p.measure(K, A, y, D)
            T = np.linalg.cholesky(G)
            z, c0, _, _ = s6m.solve(np.eye(len(G)), T[len(A):], T[:len(A)], None, np.r_[vx, b])
            x = U @ np.linalg.solve(T.T, z)
        else:
            # Include vertical hand row directly as second equality port (no K-inverse drift)
            F = np.vstack((J2, A[1:], D))
            U = np.linalg.solve(K, F.T)
            G = F @ U
            T = np.linalg.cholesky(0.5 * (G + G.T))
            # Two equality constraints: T[0]@z = vx, T[1]@z = vy; inequalities T[2:2+m]@z >= b
            r = len(G)
            M_eq = T[:2]
            M_in = T[2:2 + m]
            D_r = T[2 + m:]
            rhs_eq = np.array([vx, vy])
            n_eq = np.linalg.norm(M_eq, axis=1)
            n_in = np.linalg.norm(M_in, axis=1)
            M_eq_n, rhs_eq_n = M_eq / n_eq[:, None], rhs_eq / n_eq
            M_in_n, b_n = M_in / n_in[:, None], b / n_in
            def obj(z):
                w = D_r @ z
                return float(z @ z + s6m.GAMMA * np.sum(w ** 4)), 2 * z + 4 * s6m.GAMMA * (D_r.T @ (w ** 3))
            z0 = np.linalg.lstsq(np.vstack([M_eq_n, M_in_n]), np.r_[rhs_eq_n, b_n], rcond=None)[0]
            res = minimize(
                obj, z0, method='SLSQP', jac=True,
                constraints=[
                    dict(type='eq', fun=lambda z: M_eq_n @ z - rhs_eq_n, jac=lambda z: M_eq_n),
                    dict(type='ineq', fun=lambda z: M_in_n @ z - b_n, jac=lambda z: M_in_n),
                ],
                options={'ftol': 2e-12, 'maxiter': 200},
            )
            assert res.success or res.status == 8
            z, c0 = res.x, float(res.fun)
            x = U @ np.linalg.solve(T.T, z)
            assert abs(J2[1] @ x - vy) < 1e-8
        assert abs(A[0] @ x - vx) < 1e-8 and np.min(A[1:] @ x - b) > -1e-8
        peak_cost = max(peak_cost, c0)
        q = q + dt * s6m.budget(n) * x
    return dict(
        seed=seed, p=p, y_feedback=use_y_feedback, steps=steps,
        min_gap=min_gap, max_x_err=max_x_err, max_y_err=max_y_err, peak_cost=peak_cost,
    )


def run_stage6_vertical_feedback():
    rows = []
    for seed in range(100, 106):
        for fb in (False, True):
            r = simulate_vertical(seed, p=2, use_y_feedback=fb)
            rows.append(r)
    write_csv('stage6_vertical_feedback.csv', rows)
    no_fb = [r['max_y_err'] for r in rows if not r['y_feedback']]
    yes_fb = [r['max_y_err'] for r in rows if r['y_feedback']]
    print(f'Stage 6D vertical drift (1200 steps, amp=0.07): '
          f'no_fb max_y_err={max(no_fb):.3e} -> with_fb max_y_err={max(yes_fb):.3e} '
          f'({max(no_fb)/max(yes_fb):.1f}x reduction)')


if __name__ == '__main__':
    run_stage6_rank_adaptive()
    run_stage6_feedback_earlystop()
    run_stage6_tail_aggregate()
    run_stage6_vertical_feedback()
