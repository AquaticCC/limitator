"""Stage 8 (Stage 3 + Stage 7 integration): multi-step topological bifurcation
on n-DOF full-nonlinear arms with constant-nonlinearity gamma(n) = 200*(n/32).
Read-only imports from coupled/, nonlinear/, active/, audit_patches/.
Requires Python 3, NumPy, SciPy.
"""
from dataclasses import dataclass
from pathlib import Path
import csv
import sys
import numpy as np
from scipy.optimize import minimize, nnls

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / 'coupled'))
sys.path.insert(0, str(ROOT / 'nonlinear'))
sys.path.insert(0, str(ROOT / 'active'))
sys.path.insert(0, str(ROOT / 'audit_patches'))

from arm import points, jac, budget
from model import contacts
from patch_gamma_scaling import ArmGamma, restrict_gamma


def write_csv(name, rows):
    with (HERE / name).open('w', newline='', encoding='utf8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


class Arm8(ArmGamma):
    """Stage 7 ArmGamma supporting arbitrary independent inequality rows C_rows
    and exact vertical-height velocity target vy (default 0) via banded solver.
    """
    def __init__(self, q, C_rows, gamma):
        self.n = n = len(q)
        assert n >= 8 and n & (n - 1) == 0
        self.h = h = n // 2
        self.gamma = float(gamma)
        theta = np.cumsum(q)
        self.w = 0.6 + 1.4 * np.cos(theta[:h] - theta[h:]) ** 2
        J = jac(q)[:2]
        self.J2 = J * budget(n)
        self.y_norm = float(np.linalg.norm(J[1]))
        self.y = J[1] / self.y_norm
        C_rows = np.atleast_2d(C_rows)
        self.A = np.vstack((J[:1], C_rows)) * budget(n)
        self.perm = np.arange(n).reshape(2, h).T
        self.R = np.vstack((self.y, self.A))
        self.scale = np.linalg.norm(self.R, axis=1)
        self.rows = self.R / self.scale[:, None]

    def optimum_vy(self, vx, vy, b, backend='band'):
        """Minimise full nonlinear F(x) s.t. J_y*r_n*x = vy, J_x*r_n*x = vx, C*r_n*x >= b."""
        rows = self.rows
        vy_scaled = vy / (budget(self.n) * self.y_norm)
        t = np.r_[vy_scaled, vx, b] / self.scale
        eq = 2
        x = np.zeros(self.n)
        from scipy.linalg import solveh_banded
        for iteration in range(1, 61):
            g, d, e = self.system(x)
            rhs = np.column_stack((g, rows.T))
            band = np.zeros((3, self.n))
            band[0] = np.diagonal(d, axis1=1, axis2=2).ravel()
            band[1, ::2] = d[:, 1, 0]
            band[1, 1:-1:2] = e[:-1, 1, 0]
            band[2, :-2] = -1.0
            link = np.zeros(self.n)
            link[1] = 1.0
            link[-2] = -1.0
            band[0] -= link * link
            U = solveh_banded(band, np.column_stack((rhs[self.perm].reshape(self.n, -1), link)), lower=True)
            X, c = U[:, :-1], U[:, -1]
            sol = (X - np.outer(c, (link @ X) / (1.0 + link @ c))).reshape(self.h, 2, -1).transpose(1, 0, 2).reshape(self.n, -1)
            block = rhs.T @ sol
            G = block[1:, 1:]
            r = t - rows @ x + block[1:, 0]
            Z = np.linalg.solve(G[:eq, :eq], np.column_stack((r[:eq], G[:eq, eq:])))
            S = G[eq:, eq:] - G[eq:, :eq] @ Z[:, 1:]
            L = np.linalg.cholesky(0.5 * (S + S.T))
            mult = nnls(L.T, np.linalg.solve(L, r[eq:] - G[eq:, :eq] @ Z[:, 0]))[0]
            lam = np.r_[Z[:, 0] - Z[:, 1:] @ mult, mult]
            direction = sol @ np.r_[-1.0, lam]
            goal = x + direction
            if iteration == 1:
                x = goal
                continue
            f = self.cost(x)
            slack = rows @ x - t
            err = max(float(np.max(np.abs(slack[:eq]))), float(np.max(-slack[eq:])))
            residual = g - rows.T @ lam
            lower = f - float(lam @ slack) - 0.25 * float(residual @ residual)
            if abs(f - lower) < 1e-10 * (1.0 + f) and err < 1e-9:
                return x, f, lower, err
            delta = goal - x
            step = 1.0
            while self.cost(x + step * delta) > f + 0.01 * step * float(g @ delta) + 1e-13:
                step *= 0.5
                if step < 1e-11:
                    raise RuntimeError('line search failed')
            x = x + step * delta
        raise RuntimeError(('unresolved', f, lower, err))


def initial_cosine_arch(n, amp=0.65):
    """Smooth left-right centered cosine arch: hand=(0, yH), elbow=(0, yH/2)."""
    t = (np.arange(n) + 0.5) / n
    headings = 0.5 * np.pi + amp * np.cos(2.0 * np.pi * t)
    return np.diff(headings, prepend=0.0)


def pt_jac_x(q, k):
    n = len(q)
    p = points(q)
    before = np.vstack((np.zeros(2), p[:-1]))
    arm = p[k] - before[:k + 1]
    row = np.zeros(n)
    row[:k + 1] = -arm[:, 1]
    return row


def active_indep_contacts(q, centers, radii, tol=1e-4):
    """Exact full-link point-to-segment distance for all obstacles; returns
    priority-ordered (closest first) obstacle Jacobian rows linearly independent
    of [J_y, J_x] and earlier rows, plus full gap vector for auditing.
    """
    C, g_raw, norm, segs = contacts(q, centers)
    gap_all = g_raw + 0.055 - np.asarray(radii, dtype=float)
    J = jac(q)[:2]
    basis = []
    for row in (J[1], J[0]):
        r = row / np.linalg.norm(row)
        for b in basis:
            r = r - (r @ b) * b
        basis.append(r / np.linalg.norm(r))
    keep = []
    for idx in np.argsort(gap_all):
        row = C[idx]
        nr = np.linalg.norm(row)
        if nr < 1e-10:
            continue
        r = row / nr
        for b in basis:
            r = r - (r @ b) * b
        if np.linalg.norm(r) > tol:
            basis.append(r / np.linalg.norm(r))
            keep.append(int(idx))
    return C[keep], gap_all[keep], gap_all, np.array(keep, dtype=int)


def certificate_vy(a, x, vx, vy, b):
    """Certified 2I-minorant suboptimality gap F(x) - lower for equality targets (vy, vx)
    and inequalities b. Zero oracle access.
    """
    M = a.rows
    vy_scaled = vy / (budget(a.n) * a.y_norm)
    t = np.r_[vy_scaled, vx, b] / a.scale
    slack = M @ x - t
    g = a.system(x)[0]
    G = M @ M.T
    rhs = M @ g - 2.0 * slack
    Z = np.linalg.solve(G[:2, :2], np.column_stack([rhs[:2], G[:2, 2:]]))
    S = G[2:, 2:] - G[2:, :2] @ Z[:, 1:]
    L = np.linalg.cholesky(0.5 * (S + S.T))
    mu = nnls(L.T, np.linalg.solve(L, rhs[2:] - G[2:, :2] @ Z[:, 0]))[0]
    lam = np.r_[Z[:, 0] - Z[:, 1:] @ mu, mu]
    err = g - M.T @ lam
    return max(0.0, float(lam @ slack + 0.25 * (err @ err)))


def try_lowrank_step(a, pool, vx, vy, b, eps_tol):
    """Event-triggered Stage 7 low-rank subspace attempt with vertical feedback vy
    and certified suboptimality tolerance eps_tol.
    """
    if not pool:
        return None, 'empty', 0, np.nan
    X = np.column_stack(pool)
    # Orthogonalize cached directions in full joint space (vy is handled directly as eq constraint!)
    U, sv, _ = np.linalg.svd(X, full_matrices=False)
    B = U[:, sv > 1e-9]
    rank = B.shape[1]
    if rank < 2:
        # Need at least 2 eq rows (vx, vy)
        return None, 'low_rank', rank, np.nan
    # Build reduced objective and linear constraints inside col(B)
    _, fun = restrict_gamma(a, B)
    M_eq = a.J2 @ B  # 2 x rank: [J_x; J_y]*r_n*B
    M_in = a.A[1:] @ B
    rhs_eq = np.array([vx, vy])
    if np.linalg.matrix_rank(M_eq) < 2:
        return None, 'singular', rank, np.nan
    z0 = np.linalg.lstsq(M_eq, rhs_eq, rcond=None)[0]
    if rank > 2:
        res = minimize(
            fun, z0, method='SLSQP', jac=True,
            constraints=[
                dict(type='eq', fun=lambda t: M_eq @ t - rhs_eq, jac=lambda t: M_eq),
                dict(type='ineq', fun=lambda t: M_in @ t - b, jac=lambda t: M_in),
            ],
            options={'ftol': 1e-10, 'maxiter': 25},
        )
        z0 = res.x
    x = B @ z0
    if not np.all(np.isfinite(x)):
        return None, 'primal', rank, np.nan
    viol = max(
        float(abs(a.J2[0] @ x - vx)),
        float(abs(a.J2[1] @ x - vy)),
        float(np.max(b - a.A[1:] @ x)),
    )
    f_val = a.cost(x)
    if viol > 1e-8 or f_val > 1.0:
        return None, 'primal', rank, np.nan
    gap = certificate_vy(a, x, vx, vy, b)
    if not np.isfinite(gap) or gap > eps_tol:
        return None, 'dual', rank, gap
    return (x, f_val, gap), 'reuse', rank, gap


@dataclass(frozen=True)
class Scene8:
    n: int = 64
    amp: float = 0.65
    R_main: float = 0.45
    R_aux: float = 0.20
    T1: float = 14.0
    T2: float = 3.0
    dt1: float = 0.05
    dt2: float = 0.025
    scale_gamma: bool = True

    @property
    def gamma(self):
        return 200.0 * (self.n / 32.0) if self.scale_gamma else 200.0

    @property
    def q0(self):
        return initial_cosine_arch(self.n, self.amp)

    @property
    def yH(self):
        return float(points(self.q0)[-1, 1])

    @property
    def barrier(self):
        yh = self.yH
        centers = np.array([[0.0, 0.5 * yh], [0.0, 0.5 * yh - 0.50], [0.0, 0.5 * yh + 0.50]])
        radii = np.array([self.R_main, self.R_aux, self.R_aux])
        return centers, radii


def run_phase1(sc: Scene8, side=+1.0, x_target=0.72, mode='full', eps=0.01, cap=4,
               t_switch=None, new_side=None, d_cap=0.008, eps_min=1e-4, record_trace=False):
    """Phase 1: steer from neutral cosine arch q0 around the rising central barrier
    before closure at T1, holding hand at (0, yH). Optionally switches target side
    mid-preparation at t_switch (for dynamic escalation deadline testing).
    """
    q = sc.q0.copy()
    yH = sc.yH
    k_mid = sc.n // 2 - 1
    steps = int(round(sc.T1 / sc.dt1))
    pool = []
    max_c = 0.0
    reuse_cnt = 0
    drift_bound = 0.0
    prev_cost = 0.0
    cur_side = float(side)
    # Segment schedule: start at (t_seg0=0, x_seg0=0) -> target cur_side * x_target by T1
    t_seg0 = 0.0
    x_seg0 = 0.0
    trace = []
    failed = False

    for i in range(steps):
        t = i * sc.dt1
        if t_switch is not None and new_side is not None and cur_side != float(new_side) and t >= t_switch - 1e-12:
            cur_side = float(new_side)
            t_seg0 = t
            x_seg0 = float(points(q)[k_mid, 0])
            # Switching homotopy direction invalidates old directional cache
            pool = []
        rem_T = max(sc.T1 - t_seg0, sc.dt1)
        u = np.clip((t - t_seg0) / rem_T, 0.0, 1.0)
        s = 3 * u * u - 2 * u * u * u
        ds = (6 * u - 6 * u * u) / rem_T
        x_end = cur_side * x_target
        eg = x_seg0 + s * (x_end - x_seg0)
        veg = ds * (x_end - x_seg0)

        p = points(q)
        tip = p[-1]
        vx = 4.0 * (0.0 - tip[0])
        vy = 4.0 * (yH - tip[1])
        C_rows = np.array([cur_side * pt_jac_x(q, k_mid)])
        a = Arm8(q, C_rows, sc.gamma)
        b = np.array([cur_side * (veg + 3.0 * (eg - p[k_mid, 0]))])

        if mode == 'adaptive_eps':
            m_bud = max(0.0, 1.0 - prev_cost)
            drift_factor = max(0.0, 1.0 - drift_bound / d_cap)
            eps_now = float(np.clip(eps * (m_bud ** 2) * drift_factor, eps_min, eps))
        else:
            eps_now = eps

        x = None
        why = 'full'
        gap = 0.0
        if mode != 'full':
            trial, why, _, gap_est = try_lowrank_step(a, pool, vx, vy, b, eps_now)
            if trial is not None:
                x, f_val, gap = trial
                reuse_cnt += 1
                drift_bound += sc.dt1 * budget(sc.n) * np.sqrt(gap)
        if x is None:
            try:
                x, f_val, lower, _ = a.optimum_vy(vx, vy, b)
            except Exception:
                failed = True
                max_c = np.inf
                break
            gap = max(0.0, f_val - lower)
            if f_val > 1.0 + 1e-8:
                failed = True
                max_c = max(max_c, f_val)
                break
            pool.append(x)
            pool = pool[-cap:]
        prev_cost = f_val
        max_c = max(max_c, f_val)
        q = q + sc.dt1 * budget(sc.n) * x
        if record_trace:
            trace.append(dict(phase=1, step=i, time=t, cost=f_val, status=why,
                              eps_used=eps_now, cert_gap=gap, drift_bound=drift_bound,
                              elb_x=float(points(q)[k_mid, 0]), min_gap=np.nan))

    centers, radii = sc.barrier
    _, g_raw, _, _ = contacts(q, centers)
    gaps_end = g_raw + 0.055 - radii
    if float(np.min(gaps_end)) < 0.0:
        failed = True
    return dict(
        ok=not failed, q_end=q, max_cost=max_c, min_gap_end=float(np.min(gaps_end)),
        gaps_end=gaps_end, reuse=reuse_cnt, steps=steps, drift_bound=drift_bound,
        pool=pool, trace=trace,
    )


def run_phase2(sc: Scene8, q_init, P, branch_sign, mode='full', eps=0.01, cap=4,
               d_cap=0.008, eps_min=1e-4, init_drift=0.0, record_trace=False,
               schedule_waypoints=None):
    """Phase 2: after central barrier closes at T1, execute branch hand trajectory
    at fixed height yH while keeping all n links outside the 3-circle barrier.
    If schedule_waypoints is provided (list of x values), interpolates smoothly
    across waypoints (used for back-and-forth center_mild branch).
    """
    q = q_init.copy()
    yH = sc.yH
    centers, radii = sc.barrier
    steps = int(round(sc.T2 / sc.dt2))
    pool = []
    max_c = 0.0
    min_g = np.inf
    reuse_cnt = 0
    drift_bound = float(init_drift)
    prev_cost = 0.0
    failed = False
    fail_step = -1
    trace = []

    for i in range(steps):
        t = i * sc.dt2
        if schedule_waypoints is None:
            u = i / steps
            x_g = branch_sign * P * (3 * u * u - 2 * u * u * u)
            vx_ff = branch_sign * P * (6 * u - 6 * u * u) / sc.T2
        else:
            # Piecewise smoothstep across equal-duration segments
            n_seg = len(schedule_waypoints) - 1
            seg_T = sc.T2 / n_seg
            seg_idx = min(int(t / seg_T), n_seg - 1)
            u = np.clip((t - seg_idx * seg_T) / seg_T, 0.0, 1.0)
            x0, x1 = schedule_waypoints[seg_idx], schedule_waypoints[seg_idx + 1]
            x_g = x0 + (x1 - x0) * (3 * u * u - 2 * u * u * u)
            vx_ff = (x1 - x0) * (6 * u - 6 * u * u) / seg_T

        C_act, g_act, g_all, _ = active_indep_contacts(q, centers, radii)
        g_now = float(np.min(g_all))
        min_g = min(min_g, g_now)
        if g_now < -1e-6:
            failed = True
            fail_step = i
            break
        a = Arm8(q, C_act, sc.gamma)
        tip = points(q)[-1]
        vx = vx_ff + 4.0 * (x_g - tip[0])
        vy = 4.0 * (yH - tip[1])
        b = -2.5 * g_act

        if mode == 'adaptive_eps':
            # Causal online future-margin proxy: combines clearance slack,
            # budget slack, and remaining Stage 7 §7 certified drift budget.
            m_gap = np.clip(g_now / 0.15, 0.0, 1.0)
            m_bud = np.clip(1.0 - prev_cost, 0.0, 1.0)
            m_live = min(m_gap, m_bud)
            drift_factor = max(0.0, 1.0 - drift_bound / d_cap)
            eps_now = float(np.clip(eps * (m_live ** 2) * drift_factor, eps_min, eps))
        else:
            eps_now = eps

        x = None
        why = 'full'
        gap = 0.0
        if mode != 'full':
            trial, why, _, _ = try_lowrank_step(a, pool, vx, vy, b, eps_now)
            if trial is not None:
                x, f_val, gap = trial
                reuse_cnt += 1
                drift_bound += sc.dt2 * budget(sc.n) * np.sqrt(gap)
        if x is None:
            try:
                x, f_val, lower, _ = a.optimum_vy(vx, vy, b)
            except Exception:
                failed = True
                fail_step = i
                max_c = np.inf
                break
            gap = max(0.0, f_val - lower)
            if f_val > 1.0 + 1e-8:
                failed = True
                fail_step = i
                max_c = max(max_c, f_val)
                break
            pool.append(x)
            pool = pool[-cap:]
        prev_cost = f_val
        max_c = max(max_c, f_val)
        q = q + sc.dt2 * budget(sc.n) * x
        if record_trace:
            trace.append(dict(phase=2, step=i, time=sc.T1 + t, cost=f_val, status=why,
                              eps_used=eps_now, cert_gap=gap, drift_bound=drift_bound,
                              elb_x=float(points(q)[sc.n // 2 - 1, 0]), min_gap=g_now))

    _, g_raw, _, _ = contacts(q, centers)
    min_g = min(min_g, float(np.min(g_raw + 0.055 - radii)))
    tip_end = points(q)[-1]
    target_end = branch_sign * P if schedule_waypoints is None else schedule_waypoints[-1]
    err_x = float(abs(tip_end[0] - target_end))
    err_y = float(abs(tip_end[1] - yH))
    if min_g < -1e-5 or err_x > 0.02 or err_y > 0.01:
        failed = True
    return dict(
        ok=not failed, q_end=q, max_cost=max_c, min_gap=min_g,
        err_x=err_x, err_y=err_y, reuse=reuse_cnt, steps=steps,
        drift_bound=drift_bound, fail_step=fail_step, trace=trace,
    )
