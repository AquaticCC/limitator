"""Constant-nonlinearity GAMMA n-scaling control for Stages 6 and 7.
Fixes the implicit O(1/n) quartic decay discovered during audit by scaling
gamma(n) = 200 * (n / 32) for full-arm distributed quartic couplings (p = n-1)
and gamma_loc(n) = 200 * (n / 32)^2 for fixed low-rank couplings (p = 8).
Requires Python 3, NumPy, SciPy.
"""
from pathlib import Path
from time import perf_counter
import csv
import sys
import numpy as np
from scipy.optimize import minimize, nnls, brentq

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / 'nonlinear'))
sys.path.insert(0, str(ROOT / 'active'))
import model as s6m
import study as s6s
import hierarchy as s7h
import atlas as s7a


def write_csv(name, rows):
    with (HERE / name).open('w', newline='', encoding='utf8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


# ---------------------------------------------------------------------------
# Part A: Stage 6 n-scaling control (n = 32, 64, 128; m = 4)
# ---------------------------------------------------------------------------
def run_stage6_gamma_control():
    rows = []
    for n in (32, 64, 128):
        for seed in range(6):
            K, D, A, y, V, b, *_ = s6s.sample(n, 4, seed)
            Vs, bs = V * 0.98, b * 0.98
            for mode, p, gamma in [
                ('fixed_gamma_p8', 8, 200.0),
                ('scaled_n2_p8', 8, 200.0 * (n / 32.0) ** 2),
                ('fixed_gamma_full', n - 1, 200.0),
                ('scaled_n1_full', n - 1, 200.0 * (n / 32.0)),
            ]:
                Dp = D[:p]
                B = s6m.reduce(K, A, y, Dp)
                raw = [s6m.solve(K, Dp, A, y, np.r_[sgn * Vs, bs], gamma=gamma) for sgn in (-1, 1)]
                red = [s6m.reduced_solve(B, A, Dp, np.r_[sgn * Vs, bs], gamma=gamma) for sgn in (-1, 1)]
                c_raw = s6m.cost(raw)
                c_red = s6m.cost(red)
                assert abs(c_raw - c_red) < 1e-6
                # Measure quartic share at the worst endpoint
                worst_x = raw[int(raw[1][1] > raw[0][1])][0]
                quad = float(worst_x @ K @ worst_x)
                quar = float(gamma * np.sum((Dp @ worst_x) ** 4))
                rows.append(dict(
                    n=n, seed=seed, mode=mode, p=p, gamma=gamma, rank=B.shape[1],
                    full_cost=c_raw, compressed_cost=c_red, err=abs(c_raw - c_red),
                    quad_part=quad, quartic_part=quar,
                    quartic_share=quar / (quad + quar),
                    infeasible=(c_raw > 1.0),
                ))
    write_csv('gamma_control_stage6.csv', rows)
    print('=== Stage 6 GAMMA n-scaling control (m=4, scale=0.98, quad base=0.9604) ===')
    for mode in ('fixed_gamma_p8', 'scaled_n2_p8', 'fixed_gamma_full', 'scaled_n1_full'):
        parts = []
        for n in (32, 64, 128):
            sub = [r for r in rows if r['mode'] == mode and r['n'] == n]
            parts.append(f"n={n:3d}: cost={np.mean([r['full_cost'] for r in sub]):.4f} "
                         f"(qshare={100*np.mean([r['quartic_share'] for r in sub]):4.1f}%, "
                         f"inf={sum(r['infeasible'] for r in sub)}/6, r={sub[0]['rank']})")
        print(f"  {mode:16s} | " + " | ".join(parts), flush=True)


# ---------------------------------------------------------------------------
# Part B: Stage 7 constant-nonlinearity control (n = 32..1024; gamma = 200*n/32)
# ---------------------------------------------------------------------------
class ArmGamma(s7h.Arm):
    """Exact copy of Stage 7 Arm with explicit per-instance quartic weight gamma."""
    def __init__(self, q, centers, gamma):
        super().__init__(q, centers)
        self.gamma = float(gamma)

    def cost_parts(self, x):
        h = self.h
        a = x[:h] - x[h:]
        b = x[h:-1] - x[1:h]
        quad = float(x @ x + 0.5 * np.sum(np.diff(x) ** 2) + self.w @ (a * a))
        quar = float((self.gamma / 4.0) * (np.sum(a ** 4) + np.sum(b ** 4)))
        return quad, quar

    def cost(self, x):
        quad, quar = self.cost_parts(x)
        return quad + quar

    def system(self, x):
        h = self.h
        a = x[:h] - x[h:]
        b = x[h:-1] - x[1:h]
        g = 2 * x.copy()
        adj = x[:-1] - x[1:]
        g[:-1] += adj
        g[1:] -= adj
        p = 2 * self.w * a + self.gamma * a ** 3
        k = self.gamma * b ** 3
        g[:h] += p
        g[h:] -= p
        g[h:-1] += k
        g[1:h] -= k
        p = 2 * self.w + 3 * self.gamma * a * a
        k = 3 * self.gamma * b * b
        d = np.empty((h, 2, 2))
        d[:, 0, 0] = d[:, 1, 1] = 4 + p
        d[0, 0, 0] -= 1
        d[-1, 1, 1] -= 1
        d[:, 0, 1] = d[:, 1, 0] = -p
        d[:-1, 1, 1] += k
        d[1:, 0, 0] += k
        e = np.zeros_like(d)
        e[:-1, 0, 0] = e[:-1, 1, 1] = -1
        e[:-1, 1, 0] = -k
        e[-1, 0, 1] = -1
        return g, d, e


def restrict_gamma(a, B):
    U, V = np.split(B, 2)
    W = np.diff(B, axis=0)
    Q = B.T @ B + 0.5 * W.T @ W + (U - V).T @ (a.w[:, None] * (U - V))
    features = np.vstack((U - V, V[:-1] - U[1:]))
    gam = a.gamma

    def objective(z):
        f = features @ z
        return float(z @ Q @ z + (gam / 4.0) * np.sum(f ** 4)), 2 * Q @ z + gam * features.T @ (f ** 3)

    return a.A @ B, objective


def compress_gamma(a, b, table, tol=0.01):
    speeds = np.array([v for v, _ in table])
    ref = np.stack([x.x for _, x in table], axis=1)
    chosen = [0, len(table) - 1]
    extra = np.array([s7a.bound(l, r) for l, r in zip(table, table[1:])])
    local = np.maximum(np.r_[extra, 0.0], np.r_[0.0, extra])
    history = []
    while True:
        B, R = np.linalg.qr(ref[:, chosen], mode='reduced')
        A, objective = restrict_gamma(a, B)
        commands, errors = [], []
        for i, (v, refsol) in enumerate(table):
            alpha = (v - speeds[0]) / (speeds[-1] - speeds[0])
            z = (1 - alpha) * R[:, 0] + alpha * R[:, 1]
            if i in chosen:
                z = R[:, chosen.index(i)]
            elif len(chosen) > 2:
                sol = minimize(
                    objective, z, method='SLSQP', jac=True,
                    constraints=[
                        dict(type='eq', fun=lambda t: A[0] @ t - v, jac=lambda t: A[0]),
                        dict(type='ineq', fun=lambda t: A[1:] @ t - b, jac=lambda t: A[1:]),
                    ],
                    options={'ftol': 1e-12, 'maxiter': 200},
                )
                if abs(A[0] @ sol.x - v) < 1e-10 and min(A[1:] @ sol.x - b) > -1e-10 and sol.fun < objective(z)[0]:
                    z = sol.x
            x = B @ z
            assert max(abs(a.y @ x), abs(a.A[0] @ x - v), max(b - a.A[1:] @ x)) < 1e-8
            assert abs(objective(z)[0] - a.cost(x)) < 1e-9
            errors.append(max(0.0, a.cost(x) - refsol.cost))
            commands.append(z)
        total = np.array(errors) + local
        history.append((len(chosen), float(max(total))))
        if max(total) <= tol:
            break
        new = int(np.argmax(total))
        assert new not in chosen
        chosen.append(new)
    return B, np.array(commands), chosen, history


def run_stage7_gamma_control():
    rows = []
    for n in (32, 64, 128, 256, 512, 1024):
        gamma = 200.0 * (n / 32.0)
        for seed in (20, 21, 22, 23):
            t0 = perf_counter()
            q = s6m.make_arm(n, seed)
            c = s6m.circles(q, 4, seed + 200)
            a = ArmGamma(q, c, gamma)
            b = np.full(4, 0.008)
            ends, _ = a.envelope(b)
            raw = np.array([v for v, _ in ends])
            vs = raw + (raw.mean() - raw) * 1e-8
            # Measure true quartic share at the left and right endpoints!
            ql, qrl = a.cost_parts(ends[0][1])
            qr, qrr = a.cost_parts(ends[1][1])
            share_l = qrl / (ql + qrl)
            share_r = qrr / (qr + qrr)

            # Build knot table & compress for tol=0.01 (1%) and tol=0.001 (0.1%)
            table_1, _ = s7a.build(a, b, [(z, None) for z in vs], 0.004)
            B1, W1, _, hist1 = compress_gamma(a, b, table_1, tol=0.01)
            ms_1 = (perf_counter() - t0) * 1e3

            # Verify 21 interior points for tol=0.01
            speeds = np.array([v for v, _ in table_1])
            worst_extra = 0.0
            worst_viol = 0.0
            for v in np.linspace(*vs, 21):
                j = np.clip(np.searchsorted(speeds, v) - 1, 0, len(speeds) - 2)
                alpha = (v - speeds[j]) / (speeds[j + 1] - speeds[j])
                x = B1 @ (W1[j] * (1 - alpha) + W1[j + 1] * alpha)
                best = a.optimum(v, b, backend='band')
                worst_viol = max(worst_viol, abs(a.y @ x), abs(a.A[0] @ x - v), max(b - a.A[1:] @ x), a.cost(x) - 1)
                worst_extra = max(worst_extra, a.cost(x) - best.cost)
            assert worst_viol < 1e-8 and worst_extra <= hist1[-1][1] + 1e-7

            # Also check tol = 0.001 (0.1%)
            table_01, _ = s7a.build(a, b, [(z, None) for z in vs], 0.0004)
            B01, _, _, hist01 = compress_gamma(a, b, table_01, tol=0.001)

            rows.append(dict(
                n=n, seed=seed, gamma=gamma,
                interval_width=float(raw[1] - raw[0]),
                left_quartic_share=share_l,
                right_quartic_share=share_r,
                rank_1pct=B1.shape[1],
                bound_1pct=hist1[-1][1],
                worst_sample_1pct=worst_extra,
                rank_01pct=B01.shape[1],
                bound_01pct=hist01[-1][1],
                violation=worst_viol,
                build_ms_1pct=ms_1,
            ))
        sub = [r for r in rows if r['n'] == n]
        print(f"Stage 7 scaled n={n:4d} gamma={gamma:6.0f} | width={np.median([r['interval_width'] for r in sub]):.4f} | "
              f"qshare_L={100*np.mean([r['left_quartic_share'] for r in sub]):4.1f}% | "
              f"rank@1%={[r['rank_1pct'] for r in sub]} | rank@0.1%={[r['rank_01pct'] for r in sub]}",
              flush=True)
    write_csv('gamma_control_stage7.csv', rows)


def run_stage7_switching_scaled():
    """Re-test Stage 7 switching.py (level=0.98, cap=4 and 8) at n=64 vs n=1024
    with scaled gamma(n) = 200 * (n / 32) so both sizes have equal nonlinearity!
    """
    rows = []
    for n in (64, 1024):
        gamma = 200.0 * (n / 32.0)
        for seed in range(20, 24):
            q = s6m.make_arm(n, seed)
            a = ArmGamma(q, s6m.circles(q, 4, seed + 200), gamma)
            rng = np.random.default_rng(5000 + seed)
            pools = {k: [] for k in (4, 8)}
            for i in range(48):
                v0 = (-1) ** i * rng.uniform(0.06, 0.22)
                b0 = rng.uniform(0.004, 0.035, 4)
                def residual(s):
                    return a.optimum(s * v0, s * b0, backend='band').cost - 0.98
                hi = 1.0 / np.sqrt(a.optimum(v0, b0, backend='band').cost)
                while residual(hi) < 0:
                    hi *= 2.0
                fac = brentq(residual, 0.0, hi, xtol=1e-12)
                v, b = fac * v0, fac * b0
                for cap, pool in pools.items():
                    if not pool:
                        trial, why = None, 'empty'
                    else:
                        X = np.column_stack(pool)
                        X -= np.outer(a.y, a.y @ X)
                        U, svals, _ = np.linalg.svd(X, full_matrices=False)
                        B = U[:, svals > 1e-9]
                        A_sub, fun = restrict_gamma(a, B)
                        z = A_sub[0] * (v / (A_sub[0] @ A_sub[0]))
                        if B.shape[1] > 1:
                            res = minimize(
                                fun, z, method='SLSQP', jac=True,
                                constraints=[
                                    dict(type='eq', fun=lambda t: A_sub[0] @ t - v, jac=lambda t: A_sub[0]),
                                    dict(type='ineq', fun=lambda t: A_sub[1:] @ t - b, jac=lambda t: A_sub[1:]),
                                ],
                                options={'ftol': 1e-10, 'maxiter': 25},
                            )
                            z = res.x
                        x = B @ z
                        if (not np.all(np.isfinite(x)) or
                                max(abs(a.y @ x), abs(a.A[0] @ x - v), max(b - a.A[1:] @ x)) > 1e-9 or
                                a.cost(x) > 1.0):
                            trial, why = None, 'primal'
                        else:
                            # Same certified 2I minorant check as online.py
                            M = a.rows
                            slack = M @ x - np.r_[0.0, v, b] / a.scale
                            g = a.system(x)[0]
                            G = M @ M.T
                            rhs = M @ g - 2 * slack
                            Z = np.linalg.solve(G[:2, :2], np.column_stack([rhs[:2], G[:2, 2:]]))
                            S = G[2:, 2:] - G[2:, :2] @ Z[:, 1:]
                            L = np.linalg.cholesky((S + S.T) * 0.5)
                            mu = nnls(L.T, np.linalg.solve(L, rhs[2:] - G[2:, :2] @ Z[:, 0]))[0]
                            lam = np.r_[Z[:, 0] - Z[:, 1:] @ mu, mu]
                            err = g - M.T @ lam
                            gap = max(0.0, float(lam @ slack + 0.25 * (err @ err)))
                            if gap > 0.01:
                                trial, why = None, 'dual'
                            else:
                                trial, why = x, 'reuse'
                    if trial is None:
                        exact = a.optimum(v, b, backend='band')
                        pool.append(exact.x)
                        if len(pool) > cap:
                            pool.pop(0)
                    rows.append(dict(n=n, gamma=gamma, seed=seed, step=i, cap=cap, status=why))
        for cap in (4, 8):
            sub = [r for r in rows if r['n'] == n and r['cap'] == cap]
            re = sum(r['status'] == 'reuse' for r in sub)
            pr = sum(r['status'] == 'primal' for r in sub)
            du = sum(r['status'] == 'dual' for r in sub)
            print(f"Switching scaled @0.98 n={n:4d} cap={cap}: reuse={re}/192 ({100*re/192:4.1f}%), primal={pr}, dual={du}",
                  flush=True)
    write_csv('gamma_control_switching.csv', rows)


if __name__ == '__main__':
    run_stage6_gamma_control()
    run_stage7_gamma_control()
    run_stage7_switching_scaled()
