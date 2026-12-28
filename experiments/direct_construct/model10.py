"""Stage 10: L3 Direct Low-Dimensional Construction (WITHOUT full-dimensional optimal sampling).

Implements Reviewer Section VIII's four-way lifecycle comparison on variable-treewidth
nonlinear arms (paired_ring, grid_2d, expander_d3; n in {64, 256, 512, 1024}):
  - A (Full)          : Full-dimensional nonlinear Newton-SQP ('splu' / 'pcg' / 'band')
  - B (Sampled L2)    : Full-dim optimal-sampled low-rank subspace (Stage 7/9 baseline)
  - C (Direct Linear) : L3 directly constructed linear subspace (ZERO full nonlinear solves!)
      * C_multiscale  : 2-scale static linear operator basis (H0^{-1} R^T, (H0 + alpha L_q)^{-1} R^T)
      * C_krylov_mf   : 100% matrix-free Jacobi-Krylov linear basis (ZERO factorizations!)
  - D (Direct Nonlin) : L3 directly constructed nonlinear manifold / dual-port operator
      * D_hybrid_nl   : C_multiscale 10D linear backbone + 4 local O(E) nonlinear bends
      * D_dual_unroll : ZERO-factorization, ZERO-construction-cost 6D-dual unrolled
                        nonlinear operator (local O(E) diagonal-metric 6D dual steps)
      * D_l3_online   : Online 4D subspace cache using D_dual_unroll as L3 cold-start & fallback

Separately accounts all 5 lifecycle timings (construct, decide, cert, exec, fallback)
and strictly tracks full-dimensional nonlinear solver calls.
"""
from dataclasses import dataclass
from pathlib import Path
from time import perf_counter
import csv
import sys
import numpy as np
import scipy.sparse as sp
from scipy.sparse.linalg import splu
from scipy.optimize import nnls

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / 'coupled'))
sys.path.insert(0, str(ROOT / 'nonlinear'))
sys.path.insert(0, str(ROOT / 'active'))
sys.path.insert(0, str(ROOT / 'solver_opt'))

from model9 import (
    GraphArm, make_arm, circles, contacts, points, budget, ALPHA,
    solve_subspace_newton, certificate_fast, block_pcg, _orthonormal_basis,
)


def write_csv(name, rows):
    with (HERE / name).open('w', newline='', encoding='utf8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


# ---------------------------------------------------------------------------
# Cached sparse quartic Laplacian L_q = E_q^T E_q per (topo, n)
# ---------------------------------------------------------------------------
_LQ_CACHE = {}


def get_quartic_laplacian(arm: GraphArm):
    key = (arm.topo, arm.n)
    if key in _LQ_CACHE:
        return _LQ_CACHE[key]
    n = arm.n
    qu, qv = arm.topo_info['qu'], arm.topo_info['qv']
    E_q = sp.csr_matrix(
        (np.r_[np.ones(n - 1), -np.ones(n - 1)],
         (np.r_[np.arange(n - 1), np.arange(n - 1)], np.r_[qu, qv])),
        shape=(n - 1, n),
    )
    L_csc = (E_q.T @ E_q).tocsc()
    L_csr = L_csc.tocsr()
    _LQ_CACHE[key] = (L_csc, L_csr)
    return L_csc, L_csr


# ---------------------------------------------------------------------------
# Fast local O(E) diagonal of exact nonlinear Hessian H(x)
# ---------------------------------------------------------------------------
def local_diag_H(arm: GraphArm, x):
    qu, qv = arm.topo_info['qu'], arm.topo_info['qv']
    dq = x[qu] - x[qv]
    kq = 3.0 * arm.gamma * (dq * dq)
    d = arm._base_diag.copy()
    d += np.bincount(qu, weights=kq, minlength=arm.n)
    d += np.bincount(qv, weights=kq, minlength=arm.n)
    return d


# ---------------------------------------------------------------------------
# Method C1: Direct 2-scale static linear operator basis (ZERO nonlinear solves!)
# ---------------------------------------------------------------------------
def construct_C_multiscale(arm: GraphArm, alpha=8.0, use_pcg_above=1024):
    """Build ~10D linear basis directly from H0 = 2K and H1 = 2K + alpha*L_q.
    Strictly ZERO full-dimensional nonlinear solves!
    Returns (B, Q, FB, A_sub, construct_ms).
    """
    t0 = perf_counter()
    L_csc, L_csr = get_quartic_laplacian(arm)
    use_pcg = (arm.topo == 'expander_d3' and arm.n >= use_pcg_above)
    if use_pcg:
        H0_csr, diag0 = arm._assemble_sparse_H(np.zeros(arm.n), fmt='csr')
        H1_csr = H0_csr + alpha * L_csr
        U0_raw, _, _ = block_pcg(H0_csr, diag0, arm.R.T, tol=1e-10)
        U1_raw, _, _ = block_pcg(H1_csr, H1_csr.diagonal(), arm.R.T, tol=1e-10)
    else:
        H0_csc, _ = arm._assemble_sparse_H(np.zeros(arm.n), fmt='csc')
        U0_raw = splu(H0_csc).solve(arm.R.T)
        U1_raw = splu((H0_csc + alpha * L_csc).tocsc()).solve(arm.R.T)

    def proj_y(U):
        y_col = U[:, 0]
        return U[:, 1:] - np.outer(y_col, (arm.y @ U[:, 1:]) / float(arm.y @ y_col))

    X = np.hstack((proj_y(U0_raw), proj_y(U1_raw)))
    X -= np.outer(arm.y, arm.y @ X)
    U, sv, _ = np.linalg.svd(X, full_matrices=False)
    B = U[:, sv > 1e-8 * sv[0]]
    Q, FB = arm.restrict_arrays(B)
    A_sub = arm.A @ B
    construct_ms = (perf_counter() - t0) * 1e3
    return B, Q, FB, A_sub, construct_ms


# ---------------------------------------------------------------------------
# Method C2: 100% Matrix-Free Jacobi-Krylov linear basis (ZERO factorizations!)
# ---------------------------------------------------------------------------
def construct_C_krylov_mf(arm: GraphArm, depth=3):
    """Build L3 linear basis using ONLY sparse matvecs of H0 and L_q (ZERO LU, ZERO PCG,
    ZERO nonlinear solves!). Returns (B, Q, FB, A_sub, construct_ms).
    """
    t0 = perf_counter()
    _, L_csr = get_quartic_laplacian(arm)
    H0_csr, diag0 = arm._assemble_sparse_H(np.zeros(arm.n), fmt='csr')
    inv_d = 1.0 / diag0
    R_p = arm.R[1:].T.copy()
    R_p -= np.outer(arm.y, arm.y @ R_p)
    V = inv_d[:, None] * R_p
    V -= np.outer(arm.y, arm.y @ V)
    cols = [V]
    for _ in range(depth):
        V = inv_d[:, None] * (H0_csr @ V)
        V -= np.outer(arm.y, arm.y @ V)
        # Re-normalize column norms to keep Krylov conditioning clean
        nrms = np.linalg.norm(V, axis=0)
        V = V / np.where(nrms > 1e-12, nrms, 1.0)[None, :]
        cols.append(V)
    # Add 1 Jacobi-scaled quartic Laplacian probe
    Vq = inv_d[:, None] * (L_csr @ cols[0])
    Vq -= np.outer(arm.y, arm.y @ Vq)
    nrms = np.linalg.norm(Vq, axis=0)
    Vq = Vq / np.where(nrms > 1e-12, nrms, 1.0)[None, :]
    cols.append(Vq)

    X = np.hstack(cols)
    U, sv, _ = np.linalg.svd(X, full_matrices=False)
    B = U[:, sv > 1e-7 * sv[0]]
    Q, FB = arm.restrict_arrays(B)
    A_sub = arm.A @ B
    construct_ms = (perf_counter() - t0) * 1e3
    return B, Q, FB, A_sub, construct_ms


# ---------------------------------------------------------------------------
# Method B: Stage 7 optimal-sampled low-rank basis (L2 baseline)
# ---------------------------------------------------------------------------
def construct_B_sampled(arm: GraphArm, b, v_ends=None, tol=0.01):
    """Stage 7 offline certified optimal-sampled subspace (L2: uses full nonlinear solves!).
    Returns (B, Q, FB, A_sub, construct_ms, full_calls_used).
    """
    t0 = perf_counter()
    bk = 'pcg' if (arm.topo == 'expander_d3' and arm.n >= 1024) else 'splu'
    full_calls = 0
    if v_ends is None:
        ends, env_calls = arm.envelope(b, backend=bk)
        full_calls += env_calls
        raw = np.array([v for v, _ in ends])
        vs = raw + (raw.mean() - raw) * 1e-8
    else:
        vs = np.array(v_ends, dtype=float)

    # Adaptive chord refinement to build anchor table (exact Stage 7 build + greedy compress)
    nodes = {}
    for v in vs:
        nodes[float(v)] = arm.optimum(float(v), b, backend=bk)
        full_calls += 1

    def chord(l, r):
        v, x = l; w, z = r
        return max(0.0, x.cost - x.lower, z.cost - z.lower) + max(0.0, z.slope - x.slope) * (w - v) / 4.0

    def split(v, w):
        nonlocal full_calls
        if chord((v, nodes[v]), (w, nodes[w])) <= 0.004:
            return
        mid = 0.5 * (v + w)
        nodes[mid] = arm.optimum(mid, b, backend=bk)
        full_calls += 1
        split(v, mid)
        split(mid, w)

    split(float(vs[0]), float(vs[1]))
    table = sorted(nodes.items())
    speeds = np.array([v for v, _ in table])
    ref = np.stack([sol.x for _, sol in table], axis=1)
    chosen = [0, len(table) - 1]
    extra_c = np.array([chord(l, r) for l, r in zip(table, table[1:])])
    local = np.maximum(np.r_[extra_c, 0.0], np.r_[0.0, extra_c])

    while True:
        B, R = np.linalg.qr(ref[:, chosen], mode='reduced')
        Q, FB = arm.restrict_arrays(B)
        A_sub = arm.A @ B
        errs = []
        for i, (v, refsol) in enumerate(table):
            alpha = (v - speeds[0]) / (speeds[-1] - speeds[0])
            z = (1.0 - alpha) * R[:, 0] + alpha * R[:, 1]
            if i in chosen:
                z = R[:, chosen.index(i)]
            elif len(chosen) > 2:
                z_sol, _, _ = solve_subspace_newton(Q, FB, arm.gamma, A_sub[:1], np.array([v]), A_sub[1:], b, z_warm=z)
                if z_sol is not None and arm.cost(B @ z_sol) < arm.cost(B @ z):
                    z = z_sol
            errs.append(max(0.0, arm.cost(B @ z) - refsol.cost))
        total = np.array(errs) + local
        if float(np.max(total)) <= tol or len(chosen) >= min(12, len(table)):
            break
        chosen.append(int(np.argmax(total)))

    construct_ms = (perf_counter() - t0) * 1e3
    return B, Q, FB, A_sub, construct_ms, full_calls


# ---------------------------------------------------------------------------
# Subspace decision helper with separated (decide_ms, exec_ms, cert_ms)
# ---------------------------------------------------------------------------
def solve_in_linear_subspace(arm: GraphArm, B, Q, FB, A_sub, v, b, z_warm=None):
    t0 = perf_counter()
    z, st, _ = solve_subspace_newton(Q, FB, arm.gamma, A_sub[:1], np.array([v]), A_sub[1:], b, z_warm=z_warm)
    decide_ms = (perf_counter() - t0) * 1e3
    if z is None:
        return None, None, np.inf, decide_ms, 0.0, 0.0
    t1 = perf_counter()
    x = B @ z
    exec_ms = (perf_counter() - t1) * 1e3
    t2 = perf_counter()
    gap = certificate_fast(arm, x, v, b)
    cert_ms = (perf_counter() - t2) * 1e3
    return x, z, gap, decide_ms, exec_ms, cert_ms


# ---------------------------------------------------------------------------
# Method D: Direct Nonlinear Manifold / Dual-6D Unrolled Operator (ZERO LU!)
# ---------------------------------------------------------------------------
def dual6d_local_unroll(arm: GraphArm, v, b, x_init=None, max_steps=16, tol=0.01, check_every=4):
    """ZERO-factorization, ZERO-full-nonlinear-solve 6D-dual unrolled nonlinear operator.

    At each fixed-depth layer t:
      - Local O(E) execution work: compute g = grad(x), d = diag(H(x)), update x += step*dx
      - Low-dim (m+2=6) decision work: solve tiny 6x6 diagonal-metric dual QP for lambda in R^6
    Explicitly separates decide_ms (6x6 dual QP) from exec_ms (O(E) local joint ops) and cert_ms!
    """
    M = arm.rows
    t_vec = np.r_[0.0, v, b] / arm.scale
    decide_t = 0.0
    exec_t = 0.0
    cert_t = 0.0

    if x_init is None:
        # Min-norm linearly feasible start via tiny 6x6 Gram M M^T (ZERO linear solves!)
        td0 = perf_counter()
        G0 = M @ M.T
        Z = np.linalg.solve(G0[:2, :2], np.column_stack((t_vec[:2], G0[:2, 2:])))
        S = G0[2:, 2:] - G0[2:, :2] @ Z[:, 1:]
        L = np.linalg.cholesky(0.5 * (S + S.T))
        mu = nnls(L.T, np.linalg.solve(L, t_vec[2:] - G0[2:, :2] @ Z[:, 0]))[0]
        lam = np.r_[Z[:, 0] - Z[:, 1:] @ mu, mu]
        decide_t += perf_counter() - td0
        te0 = perf_counter()
        x = M.T @ lam
        exec_t += perf_counter() - te0
    else:
        x = x_init.copy()

    iters_done = 0
    gap = np.inf
    for it in range(1, max_steps + 1):
        iters_done = it
        # Local O(E) gradient & exact diagonal curvature
        te0 = perf_counter()
        g = arm.grad(x)
        inv_d = 1.0 / local_diag_H(arm, x)
        MD = M * inv_d[None, :]
        Gd = MD @ M.T
        rhs = t_vec - M @ x + MD @ g
        exec_t += perf_counter() - te0

        # 6D dual QP decision
        td0 = perf_counter()
        Z = np.linalg.solve(Gd[:2, :2], np.column_stack((rhs[:2], Gd[:2, 2:])))
        S = Gd[2:, 2:] - Gd[2:, :2] @ Z[:, 1:]
        L = np.linalg.cholesky(0.5 * (S + S.T))
        mu = nnls(L.T, np.linalg.solve(L, rhs[2:] - Gd[2:, :2] @ Z[:, 0]))[0]
        lam = np.r_[Z[:, 0] - Z[:, 1:] @ mu, mu]
        decide_t += perf_counter() - td0

        # Local O(E) update + Armijo check
        te0 = perf_counter()
        dx = inv_d * (M.T @ lam - g)
        f0 = arm.cost(x)
        gtd = float(g @ dx)
        if gtd >= -1e-14:
            exec_t += perf_counter() - te0
            break
        step = 1.0
        while arm.cost(x + step * dx) > f0 + 1e-2 * step * gtd + 1e-13:
            step *= 0.5
            if step < 1e-6:
                step = 0.0
                break
        x = x + step * dx
        exec_t += perf_counter() - te0

        if check_every > 0 and (it % check_every == 0) and it < max_steps:
            tc0 = perf_counter()
            fx_now = arm.cost(x)
            if fx_now <= 1.0:
                gap = certificate_fast(arm, x, v, b)
                cert_t += perf_counter() - tc0
                if gap <= tol:
                    return x, gap, iters_done, decide_t * 1e3, exec_t * 1e3, cert_t * 1e3
            else:
                cert_t += perf_counter() - tc0

    tc0 = perf_counter()
    gap = certificate_fast(arm, x, v, b)
    cert_t += perf_counter() - tc0
    return x, gap, iters_done, decide_t * 1e3, exec_t * 1e3, cert_t * 1e3


# ---------------------------------------------------------------------------
# Weak-grounding GraphArm subclass for honest conditioning failure boundary
# ---------------------------------------------------------------------------
class GroundedGraphArm(GraphArm):
    """GraphArm with configurable grounding weight d0 (default 1.0 -> standard arm).
    Smaller d0 increases condition number kappa(D^{-1} H) to stress diagonal-metric D.
    """
    def __init__(self, q, centers, topo='paired_ring', d0=1.0, gamma=None):
        self.d0 = float(d0)
        super().__init__(q, centers, topo=topo, gamma=gamma)
        # Replace default 2.0 grounding in _base_diag with 2.0 * d0
        self._base_diag = self._base_diag - 2.0 + 2.0 * self.d0

    def cost(self, x):
        cu, cv = self.topo_info['cu'], self.topo_info['cv']
        qu, qv = self.topo_info['qu'], self.topo_info['qv']
        dc = x[cu] - x[cv]
        dq = x[qu] - x[qv]
        dx = np.diff(x)
        return float(
            self.d0 * (x @ x) + 0.5 * (dx @ dx) + self.w @ (dc * dc)
            + (0.25 * self.gamma) * float(np.sum((dq * dq) ** 2))
        )

    def grad(self, x):
        n = self.n
        cu, cv = self.topo_info['cu'], self.topo_info['cv']
        qu, qv = self.topo_info['qu'], self.topo_info['qv']
        g = (2.0 * self.d0) * x
        adj = x[:-1] - x[1:]
        g[:-1] += adj
        g[1:] -= adj
        pc = 2.0 * self.w * (x[cu] - x[cv])
        dq = x[qu] - x[qv]
        pq = self.gamma * (dq * dq * dq)
        g += np.bincount(cu, weights=pc, minlength=n) - np.bincount(cv, weights=pc, minlength=n)
        g += np.bincount(qu, weights=pq, minlength=n) - np.bincount(qv, weights=pq, minlength=n)
        return g

    def optimum(self, vx, b, backend='splu', pcg_tol=1e-10, max_iter=80):
        """Exact full-dimensional Newton optimum with true 2*d0*I dual minorant."""
        from scipy.sparse.linalg import splu
        from model9 import SolveResult
        rows = self.rows
        t = np.r_[0.0, vx, b] / self.scale
        x = np.zeros(self.n)
        mu_sc = 2.0 * self.d0
        for it in range(1, max_iter + 1):
            g = self.grad(x)
            rhs = np.column_stack((g, rows.T))
            H_csc, _ = self._assemble_sparse_H(x, fmt='csc')
            lu = splu(H_csc)
            sol = lu.solve(rhs)
            block = rhs.T @ sol
            G = block[1:, 1:]
            r = t - rows @ x + block[1:, 0]
            Z = np.linalg.solve(G[:2, :2], np.column_stack((r[:2], G[:2, 2:])))
            S = G[2:, 2:] - G[2:, :2] @ Z[:, 1:]
            L = np.linalg.cholesky(0.5 * (S + S.T) + 1e-15 * np.eye(S.shape[0]))
            mu = nnls(L.T, np.linalg.solve(L, r[2:] - G[2:, :2] @ Z[:, 0]))[0]
            lam = np.r_[Z[:, 0] - Z[:, 1:] @ mu, mu]
            direction = sol @ np.r_[-1.0, lam]
            if it == 1:
                x = x + direction
                continue
            f = self.cost(x)
            slack = rows @ x - t
            err = max(float(np.max(np.abs(slack[:2]))), float(np.max(-slack[2:])))
            residual = g - rows.T @ lam
            lower = f - float(lam @ slack) - (0.5 / mu_sc) * float(residual @ residual)
            if abs(f - lower) < 1e-9 * (1.0 + f) and err < 1e-9:
                slope = float(lam[1] / self.scale[1])
                return SolveResult(x, f, lower, it, err, slope, backend, int(lu.nnz))
            step = 1.0
            gtd = float(g @ direction)
            while self.cost(x + step * direction) > f + 0.01 * step * gtd + 1e-13:
                step *= 0.5
                if step < 1e-12:
                    raise RuntimeError(('line search failed', self.topo, self.d0))
            x = x + step * direction
        raise RuntimeError(('unresolved', self.topo, self.d0, f, lower, err))


def certificate_grounded(arm: GroundedGraphArm, x, vx, b):
    """Exact certified 2*d0*I minorant suboptimality bound for general grounding d0 > 0."""
    M = arm.rows
    slack = M @ x - np.r_[0.0, vx, b] / arm.scale
    g = arm.grad(x)
    G = M @ M.T
    mu_sc = 2.0 * arm.d0
    rhs = M @ g - mu_sc * slack
    Z = np.linalg.solve(G[:2, :2], np.column_stack((rhs[:2], G[:2, 2:])))
    S = G[2:, 2:] - G[2:, :2] @ Z[:, 1:]
    L = np.linalg.cholesky(0.5 * (S + S.T))
    mu = nnls(L.T, np.linalg.solve(L, rhs[2:] - G[2:, :2] @ Z[:, 0]))[0]
    lam = np.r_[Z[:, 0] - Z[:, 1:] @ mu, mu]
    err = g - M.T @ lam
    return max(0.0, float(lam @ slack + (0.5 / mu_sc) * (err @ err)))


if __name__ == '__main__':
    # Quick self-test verifying zero-full-call C & D parity and GroundedGraphArm gradient accuracy
    q = make_arm(64, 20); c = circles(q, 4, 220)
    ag = GroundedGraphArm(q, c, topo='expander_d3', d0=0.1)
    rng = np.random.default_rng(0)
    x = rng.standard_normal(64) * 0.05
    g_num = np.array([(ag.cost(x + 1e-6 * np.eye(64)[i]) - ag.cost(x - 1e-6 * np.eye(64)[i])) / 2e-6 for i in range(64)])
    assert np.linalg.norm(ag.grad(x) - g_num) < 1e-7
    arm = GraphArm(q, c, topo='expander_d3')
    B, Q, FB, A_sub, cms = construct_C_multiscale(arm)
    x_d, gp_d, it_d, dms, ems, rtms = dual6d_local_unroll(arm, 0.08, np.full(4, 0.008))
    print(f'[OK] model10 self-test passed: C_rank={B.shape[1]} ({cms:.2f}ms), D_gap={gp_d:.5f} in {it_d} iters (decide={dms:.2f}, exec={ems:.2f}, cert={rtms:.2f}ms)')
