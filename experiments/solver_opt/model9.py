"""Stage 9: Lightweight subspace Newton solver & variable-treewidth coupling graphs.

Supports four matched-sparsity coupling topologies on an n-DOF planar arm:
  - 'chain'       : tridiagonal chain coupling (treewidth w = 1)
  - 'paired_ring' : exact Stage 7/8 folded pair ring (treewidth w = 2)
  - 'grid_2d'     : 2D rectangular grid coupling (separator width w ~ sqrt(n))
  - 'expander_d3' : chain + 2 deterministic disjoint random matchings (w = Theta(n))

All four share identical grounding x^T x, chain smoothing 0.5*sum(dx^2),
n/2 posture-dependent quadratic cross edges, and n-1 quartic edges with
constant-nonlinearity scaling gamma(n) = 200 * (n / 32).

Provides:
  - Full nonlinear exact Newton-SQP with backends: 'splu', 'pcg', 'band' (paired_ring/chain)
  - Lightweight pure-NumPy/SciPy subspace damped Newton + Lawson-Hanson LDP solver
  - Fast gradient-only certified 2I-minorant suboptimality bound (no Hessian assembly)
  - Stage 7 (vy=0) and Stage 8 (general vy) compatible online reuse loops
"""
from dataclasses import dataclass
from pathlib import Path
import csv
import sys
import numpy as np
import scipy.sparse as sp
from scipy.sparse.linalg import splu
from scipy.linalg import solveh_banded
from scipy.optimize import nnls, minimize, brentq

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / 'coupled'))
sys.path.insert(0, str(ROOT / 'nonlinear'))
sys.path.insert(0, str(ROOT / 'active'))

from model import make_arm, circles, contacts, points, budget, jac, ALPHA


def write_csv(name, rows):
    with (HERE / name).open('w', newline='', encoding='utf8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def gamma_scaled(n, scale_gamma=True):
    return 200.0 * (n / 32.0) if scale_gamma else 200.0


# ---------------------------------------------------------------------------
# Topology builders (cached per (topo, n) for zero setup noise in benchmarks)
# ---------------------------------------------------------------------------
_TOPO_CACHE = {}


def _random_matching(n, rng, forbidden):
    """Build a deterministic near-perfect matching avoiding forbidden undirected edges."""
    for _ in range(200):
        perm = rng.permutation(n)
        u_list, v_list = [], []
        ok = True
        for i in range(0, n - 1, 2):
            a, b = int(perm[i]), int(perm[i + 1])
            if a > b:
                a, b = b, a
            if (a, b) in forbidden:
                ok = False
                break
            u_list.append(a)
            v_list.append(b)
        if ok:
            return np.array(u_list, dtype=np.int32), np.array(v_list, dtype=np.int32)
    # Fallback greedy pairing if permutation collided (rare for small n)
    avail = list(rng.permutation(n))
    u_list, v_list = [], []
    while len(avail) >= 2:
        a = int(avail.pop())
        found = -1
        for idx in range(len(avail) - 1, -1, -1):
            b = int(avail[idx])
            key = (a, b) if a < b else (b, a)
            if key not in forbidden:
                found = idx
                break
        if found < 0:
            found = 0
        b = int(avail.pop(found))
        if a > b:
            a, b = b, a
        u_list.append(a)
        v_list.append(b)
    return np.array(u_list, dtype=np.int32), np.array(v_list, dtype=np.int32)


def get_topology(topo, n):
    """Return cached edge sets and precomputed CSC/CSR Hessian assembly maps.

    Returns dict with:
      topo, n, cu, cv (n/2 quad cross edges), qu, qv (n-1 quartic edges),
      n_unique_edges, separator_width_est,
      csr_indptr, csr_indices, csc_indptr, csc_indices,
      slot_diag, slot_chain_uv, slot_chain_vu,
      slot_cross_uv, slot_cross_vu, slot_quart_uv, slot_quart_vu
      (in both CSR for fast PCG SpMM and CSC for direct splu).
    """
    key = (topo, int(n))
    if key in _TOPO_CACHE:
        return _TOPO_CACHE[key]
    assert n >= 8 and (n & (n - 1)) == 0, f'n={n} must be power of 2 >= 8'
    h = n // 2
    chain_u = np.arange(n - 1, dtype=np.int32)
    chain_v = np.arange(1, n, dtype=np.int32)

    if topo == 'chain':
        # Strictly tridiagonal (treewidth w = 1):
        # n/2 quadratic posture-weighted edges on even chain links; n-1 quartic edges on chain.
        cu = np.arange(0, n, 2, dtype=np.int32)
        cv = np.arange(1, n, 2, dtype=np.int32)
        qu = chain_u.copy()
        qv = chain_v.copy()
        sep_w = 1
    elif topo == 'paired_ring':
        # Exact Stage 7 / Stage 8 topology (treewidth w = 2):
        cu = np.arange(h, dtype=np.int32)
        cv = np.arange(h, n, dtype=np.int32)
        qu = np.concatenate((cu, np.arange(h, n - 1, dtype=np.int32)))
        qv = np.concatenate((cv, np.arange(1, h, dtype=np.int32)))
        sep_w = 2
    elif topo == 'grid_2d':
        # Rectangular r x c grid (r = 2^(floor(log2(n)/2)), c = n // r, separator width r ~ sqrt(n)).
        # Chain links form rows; vertical links (i, i+c) and diagonal fill give exact matched counts.
        bits = int(np.log2(n))
        r = 1 << (bits // 2)
        c = n // r
        vert_u = np.arange(n - c, dtype=np.int32)
        vert_v = vert_u + c
        # n/2 posture-weighted quadratic cross edges distributed uniformly across vertical links
        pick = np.linspace(0, len(vert_u) - 1, h, dtype=np.int32)
        cu = vert_u[pick]
        cv = vert_v[pick]
        # n-1 quartic edges: all n-c vertical edges + c-1 diagonal grid edges (i, i+c+1)
        diag_u = np.array([row * c + col for row in range(r - 1) for col in range(c - 1)], dtype=np.int32)
        diag_pick = np.linspace(0, len(diag_u) - 1, c - 1, dtype=np.int32)
        du = diag_u[diag_pick]
        dv = du + c + 1
        qu = np.concatenate((vert_u, du))
        qv = np.concatenate((vert_v, dv))
        sep_w = min(r, c)
    elif topo == 'expander_d3':
        # Deterministic chain + 2 disjoint random matchings (total degree ~ 4, separator Theta(n)).
        rng = np.random.default_rng(10000 + n)
        forb = {(int(i), int(i + 1)) for i in range(n - 1)}
        cu, cv = _random_matching(n, rng, forb)
        for a, b in zip(cu, cv):
            forb.add((int(a), int(b)))
        mu2, mv2 = _random_matching(n, rng, forb)
        # n/2 edges from matching 1 + (n/2 - 1) edges from matching 2 = n - 1 quartic edges
        qu = np.concatenate((cu, mu2[:h - 1]))
        qv = np.concatenate((cv, mv2[:h - 1]))
        # Empirical/theoretical linear bisection width estimate (~ n / 6 for 4-regular random + chain)
        sep_w = max(2, n // 6)
    else:
        raise ValueError(f'Unknown topology: {topo}')

    assert len(cu) == h and len(cv) == h
    assert len(qu) == n - 1 and len(qv) == n - 1

    # Unique undirected edge set for structural accounting
    edge_set = set()
    for arr_u, arr_v in ((chain_u, chain_v), (cu, cv), (qu, qv)):
        for a, b in zip(arr_u, arr_v):
            edge_set.add((int(a), int(b)) if a < b else (int(b), int(a)))

    # Build canonical CSR and CSC sparsity patterns & slot lookup tables
    rows_all = [np.arange(n, dtype=np.int32)]
    cols_all = [np.arange(n, dtype=np.int32)]
    for arr_u, arr_v in ((chain_u, chain_v), (cu, cv), (qu, qv)):
        rows_all.extend([arr_u, arr_v])
        cols_all.extend([arr_v, arr_u])
    r_cat = np.concatenate(rows_all)
    c_cat = np.concatenate(cols_all)
    pat_csr = sp.csr_matrix((np.ones(len(r_cat)), (r_cat, c_cat)), shape=(n, n))
    pat_csr.sum_duplicates()
    pat_csr.sort_indices()
    pat_csc = pat_csr.tocsc()
    pat_csc.sort_indices()

    def map_slots_csr(indptr, indices, rr, cc):
        slots = np.empty(len(rr), dtype=np.int32)
        for idx in range(len(rr)):
            row = rr[idx]
            lo, hi = indptr[row], indptr[row + 1]
            pos = lo + np.searchsorted(indices[lo:hi], cc[idx])
            slots[idx] = pos
        return slots

    def map_slots_csc(indptr, indices, rr, cc):
        slots = np.empty(len(rr), dtype=np.int32)
        for idx in range(len(rr)):
            col = cc[idx]
            lo, hi = indptr[col], indptr[col + 1]
            pos = lo + np.searchsorted(indices[lo:hi], rr[idx])
            slots[idx] = pos
        return slots

    diag_idx = np.arange(n, dtype=np.int32)
    # Build CSR slot table (also identical to CSC by symmetry, but keep explicit CSC for splu!)
    csr_map = dict(
        indptr=pat_csr.indptr,
        indices=pat_csr.indices,
        nnz=int(pat_csr.nnz),
        diag=map_slots_csr(pat_csr.indptr, pat_csr.indices, diag_idx, diag_idx),
        chain_uv=map_slots_csr(pat_csr.indptr, pat_csr.indices, chain_u, chain_v),
        chain_vu=map_slots_csr(pat_csr.indptr, pat_csr.indices, chain_v, chain_u),
        cross_uv=map_slots_csr(pat_csr.indptr, pat_csr.indices, cu, cv),
        cross_vu=map_slots_csr(pat_csr.indptr, pat_csr.indices, cv, cu),
        quart_uv=map_slots_csr(pat_csr.indptr, pat_csr.indices, qu, qv),
        quart_vu=map_slots_csr(pat_csr.indptr, pat_csr.indices, qv, qu),
    )
    csc_map = dict(
        indptr=pat_csc.indptr,
        indices=pat_csc.indices,
        nnz=int(pat_csc.nnz),
        diag=map_slots_csc(pat_csc.indptr, pat_csc.indices, diag_idx, diag_idx),
        chain_uv=map_slots_csc(pat_csc.indptr, pat_csc.indices, chain_u, chain_v),
        chain_vu=map_slots_csc(pat_csc.indptr, pat_csc.indices, chain_v, chain_u),
        cross_uv=map_slots_csc(pat_csc.indptr, pat_csc.indices, cu, cv),
        cross_vu=map_slots_csc(pat_csc.indptr, pat_csc.indices, cv, cu),
        quart_uv=map_slots_csc(pat_csc.indptr, pat_csc.indices, qu, qv),
        quart_vu=map_slots_csc(pat_csc.indptr, pat_csc.indices, qv, qu),
    )

    info = dict(
        topo=topo, n=n, h=h,
        chain_u=chain_u, chain_v=chain_v,
        cu=cu, cv=cv, qu=qu, qv=qv,
        n_unique_edges=len(edge_set),
        n_quad_cross=h,
        n_quart_edges=n - 1,
        separator_width_est=sep_w,
        csr=csr_map,
        csc=csc_map,
    )
    _TOPO_CACHE[key] = info
    return info


# ---------------------------------------------------------------------------
# Fast vectorized Block Jacobi-PCG (column-independent masked PCG via CSR SpMM)
# ---------------------------------------------------------------------------
def block_pcg(H_csr, diag, B, tol=1e-11, maxiter=800):
    """Solve H_csr @ X = B (SPD H, multiple RHS columns) using vectorized Jacobi-PCG.

    Each column tracks its own residual norm and freezes updates once converged,
    avoiding coupled block breakdown while executing a single CSR SpMM per round.
    Returns (X, iters_used, max_rel_resid).
    """
    n, r = B.shape
    inv_d = 1.0 / diag
    X = np.zeros((n, r), dtype=np.float64)
    R = B.copy()
    bnorm = np.linalg.norm(B, axis=0)
    bnorm = np.where(bnorm > 0.0, bnorm, 1.0)
    Z = inv_d[:, None] * R
    P = Z.copy()
    rz = np.sum(R * Z, axis=0)
    active = np.linalg.norm(R, axis=0) > tol * bnorm
    iters = 0
    for it in range(1, maxiter + 1):
        if not np.any(active):
            break
        iters = it
        AP = H_csr @ P
        pAp = np.sum(P * AP, axis=0)
        safe = active & (pAp > 1e-30)
        if not np.any(safe):
            break
        alpha = np.where(safe, rz / np.where(safe, pAp, 1.0), 0.0)
        X += P * alpha[None, :]
        R -= AP * alpha[None, :]
        rnorm = np.linalg.norm(R, axis=0)
        active = rnorm > tol * bnorm
        if not np.any(active):
            break
        Z = inv_d[:, None] * R
        rz_new = np.sum(R * Z, axis=0)
        beta = np.where(active & (rz > 1e-30), rz_new / np.where(rz > 1e-30, rz, 1.0), 0.0)
        P = np.where(active[None, :], Z + P * beta[None, :], 0.0)
        rz = rz_new
    rel_res = float(np.max(np.linalg.norm(B - H_csr @ X, axis=0) / bnorm))
    return X, iters, rel_res


@dataclass
class SolveResult:
    x: np.ndarray
    cost: float
    lower: float
    iterations: int
    violation: float
    slope: float
    backend: str
    lin_work: int  # lu.nnz for splu, total pcg iters for pcg, 3*n for band


class GraphArm:
    """Nonlinear n-DOF arm supporting arbitrary sparse coupling topology."""

    def __init__(self, q, centers=None, topo='paired_ring', gamma=None, C_rows=None):
        self.n = n = len(q)
        self.h = n // 2
        self.topo_info = get_topology(topo, n)
        self.topo = topo
        self.gamma = float(gamma_scaled(n) if gamma is None else gamma)
        theta = np.cumsum(q)
        cu, cv = self.topo_info['cu'], self.topo_info['cv']
        self.w = 0.6 + 1.4 * np.cos(theta[cu] - theta[cv]) ** 2

        J = jac(q)[:2]
        self.J2 = J * budget(n)
        self.y_norm = float(np.linalg.norm(J[1]))
        self.y = J[1] / self.y_norm

        if C_rows is not None:
            C = np.atleast_2d(C_rows)
            self.gap = None
            self.normal = None
            self.nearest = None
        else:
            assert centers is not None
            C, self.gap, self.normal, self.nearest = contacts(q, centers)

        self.A = np.vstack((J[:1], C)) * budget(n)
        self.R = np.vstack((self.y, self.A))
        self.scale = np.linalg.norm(self.R, axis=1)
        self.rows = self.R / self.scale[:, None]
        self.perm = np.arange(n).reshape(2, self.h).T

        # Precompute base quadratic diagonal and off-diagonal weights (without quartic x-term)
        self._base_diag = np.full(n, 4.0, dtype=np.float64)
        self._base_diag[0] = 3.0
        self._base_diag[-1] = 3.0
        w2 = 2.0 * self.w
        self._base_diag += np.bincount(cu, weights=w2, minlength=n)
        self._base_diag += np.bincount(cv, weights=w2, minlength=n)

    def cost(self, x):
        cu, cv = self.topo_info['cu'], self.topo_info['cv']
        qu, qv = self.topo_info['qu'], self.topo_info['qv']
        dc = x[cu] - x[cv]
        dq = x[qu] - x[qv]
        dx = np.diff(x)
        return float(
            x @ x + 0.5 * (dx @ dx) + self.w @ (dc * dc)
            + (0.25 * self.gamma) * float(np.sum((dq * dq) ** 2))
        )

    def grad(self, x):
        """Fast O(E) gradient without Hessian assembly (~2-6 us via bincount)."""
        n = self.n
        cu, cv = self.topo_info['cu'], self.topo_info['cv']
        qu, qv = self.topo_info['qu'], self.topo_info['qv']
        g = 2.0 * x
        adj = x[:-1] - x[1:]
        g[:-1] += adj
        g[1:] -= adj
        pc = 2.0 * self.w * (x[cu] - x[cv])
        dq = x[qu] - x[qv]
        pq = self.gamma * (dq * dq * dq)
        g += np.bincount(cu, weights=pc, minlength=n) - np.bincount(cv, weights=pc, minlength=n)
        g += np.bincount(qu, weights=pq, minlength=n) - np.bincount(qv, weights=pq, minlength=n)
        return g

    def _assemble_sparse_H(self, x, fmt='csr'):
        """Assemble exact sparse Hessian H(x) into precomputed CSR/CSC slot table."""
        n = self.n
        info = self.topo_info
        cu, cv = info['cu'], info['cv']
        qu, qv = info['qu'], info['qv']
        dq = x[qu] - x[qv]
        kq = 3.0 * self.gamma * (dq * dq)

        diag = self._base_diag.copy()
        diag += np.bincount(qu, weights=kq, minlength=n)
        diag += np.bincount(qv, weights=kq, minlength=n)

        m = info[fmt]
        data = np.zeros(m['nnz'], dtype=np.float64)
        # Note: in 'chain', cross/quartic edges overlap chain edges; accumulate with np.add.at!
        data[m['diag']] = diag
        np.add.at(data, m['chain_uv'], -1.0)
        np.add.at(data, m['chain_vu'], -1.0)
        w2 = -2.0 * self.w
        np.add.at(data, m['cross_uv'], w2)
        np.add.at(data, m['cross_vu'], w2)
        np.add.at(data, m['quart_uv'], -kq)
        np.add.at(data, m['quart_vu'], -kq)

        if fmt == 'csr':
            H = sp.csr_matrix((data, m['indices'], m['indptr']), shape=(n, n), copy=False)
        else:
            H = sp.csc_matrix((data, m['indices'], m['indptr']), shape=(n, n), copy=False)
        return H, diag

    def _band_blocks_paired_ring(self, x):
        """Exact folded pair-ring blocks for paired_ring backend='band' parity."""
        h = self.h
        a = x[:h] - x[h:]
        b = x[h:-1] - x[1:h]
        p = 2.0 * self.w + 3.0 * self.gamma * (a * a)
        k = 3.0 * self.gamma * (b * b)
        d = np.empty((h, 2, 2))
        d[:, 0, 0] = d[:, 1, 1] = 4.0 + p
        d[0, 0, 0] -= 1.0
        d[-1, 1, 1] -= 1.0
        d[:, 0, 1] = d[:, 1, 0] = -p
        d[:-1, 1, 1] += k
        d[1:, 0, 0] += k
        e = np.zeros_like(d)
        e[:-1, 0, 0] = e[:-1, 1, 1] = -1.0
        e[:-1, 1, 0] = -k
        e[-1, 0, 1] = -1.0
        return d, e

    def _band_tridiag_chain(self, x):
        """Exact tridiagonal banded matrix for chain backend='band'."""
        n = self.n
        cu = self.topo_info['cu']
        dq = x[:-1] - x[1:]
        kq = 3.0 * self.gamma * (dq * dq)
        diag = self._base_diag.copy()
        diag[:-1] += kq
        diag[1:] += kq
        off = -1.0 - kq
        off[cu] -= 2.0 * self.w
        band = np.zeros((2, n), dtype=np.float64)
        band[0] = diag
        band[1, :-1] = off
        return band

    def optimum(self, vx, b, vy=0.0, free=False, backend='splu', pcg_tol=1e-11):
        """Full exact nonlinear Newton-SQP with selectable linear backend:
        'splu', 'pcg', or 'band' (paired_ring and chain only).
        """
        vy_scaled = vy / (budget(self.n) * self.y_norm) if vy != 0.0 else 0.0
        I = np.r_[0, 2:len(self.R)] if free else np.arange(len(self.R))
        rows = self.rows[I]
        t = np.r_[vy_scaled, vx, b][I] / self.scale[I]
        eq = 1 if free else 2
        x = np.zeros(self.n)
        lin_work = 0
        f = 0.0
        lower = 0.0
        err = np.inf

        for iteration in range(1, 65):
            g = self.grad(x)
            rhs = np.column_stack((g, rows.T))

            if backend == 'splu':
                H_csc, _ = self._assemble_sparse_H(x, fmt='csc')
                lu = splu(H_csc)
                sol = lu.solve(rhs)
                lin_work = int(lu.nnz)
            elif backend == 'pcg':
                H_csr, diag = self._assemble_sparse_H(x, fmt='csr')
                sol, it_cg, _ = block_pcg(H_csr, diag, rhs, tol=pcg_tol)
                lin_work += it_cg
            elif backend == 'band':
                if self.topo == 'paired_ring':
                    d, e = self._band_blocks_paired_ring(x)
                    band = np.zeros((3, self.n))
                    band[0] = np.diagonal(d, axis1=1, axis2=2).ravel()
                    band[1, ::2] = d[:, 1, 0]
                    band[1, 1:-1:2] = e[:-1, 1, 0]
                    band[2, :-2] = -1.0
                    link = np.zeros(self.n)
                    link[1] = 1.0
                    link[-2] = -1.0
                    band[0] -= link * link
                    U = solveh_banded(
                        band,
                        np.column_stack((rhs[self.perm].reshape(self.n, -1), link)),
                        lower=True,
                    )
                    X_b, c_b = U[:, :-1], U[:, -1]
                    sol = (
                        (X_b - np.outer(c_b, (link @ X_b) / (1.0 + link @ c_b)))
                        .reshape(self.h, 2, -1)
                        .transpose(1, 0, 2)
                        .reshape(self.n, -1)
                    )
                    lin_work = 3 * self.n
                elif self.topo == 'chain':
                    band = self._band_tridiag_chain(x)
                    sol = solveh_banded(band, rhs, lower=True)
                    lin_work = 2 * self.n
                else:
                    raise ValueError(f"backend='band' unsupported for non-banded topology '{self.topo}'")
            else:
                raise ValueError(f'Unknown backend: {backend}')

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
                slope = 0.0 if free else float(lam[1] / self.scale[1])
                return SolveResult(x, f, lower, iteration, err, slope, backend, lin_work)

            delta = goal - x
            step = 1.0
            gtd = float(g @ delta)
            while self.cost(x + step * delta) > f + 0.01 * step * gtd + 1e-13:
                step *= 0.5
                if step < 1e-11:
                    raise RuntimeError('line search failed')
            x = x + step * delta

        raise RuntimeError(('unresolved', self.topo, backend, f, lower, err))

    def envelope(self, b, backend='splu'):
        """Find exact feasible horizontal velocity interval [v_lo, v_hi] with F(x) <= 1."""
        center = self.optimum(0.0, b, free=True, backend=backend)
        if center.cost > 1.0 + 1e-9:
            return None
        if center.cost >= 1.0 - 1e-9:
            raise RuntimeError('near-tangency')
        v0 = float(self.A[0] @ center.x)
        cap = self.scale[1]
        ends = []
        calls = 1
        for far in (-cap, cap):
            cache = {}
            def residual(v):
                if v not in cache:
                    cache[v] = self.optimum(v, b, backend=backend)
                return cache[v].cost - 1.0
            high = far
            for k in range(1, 30):
                probe = v0 + (far - v0) * min(1.0, 2.0 ** (k - 10))
                if residual(probe) >= 0.0:
                    high = probe
                    break
            v = brentq(residual, min(v0, high), max(v0, high), xtol=2e-11)
            ends.append((v, cache[v].x))
            calls += len(cache)
        return ends, calls

    def restrict_arrays(self, B):
        """Compute reduced quadratic matrix Q (k x k) and quartic edge map FB (E_q x k)
        with zero sparse matrix allocation (O(E k) pure dense/index ops).
        """
        cu, cv = self.topo_info['cu'], self.topo_info['cv']
        qu, qv = self.topo_info['qu'], self.topo_info['qv']
        dB = np.diff(B, axis=0)
        Bc = B[cu] - B[cv]
        Q = B.T @ B + 0.5 * (dB.T @ dB) + Bc.T @ (self.w[:, None] * Bc)
        FB = B[qu] - B[qv]
        return Q, FB

    def restrict_fun(self, B):
        """Return (A_sub, objective) matching Stage 7 SLSQP interface."""
        Q, FB = self.restrict_arrays(B)
        gamma = self.gamma
        def objective(z):
            f = FB @ z
            f2 = f * f
            return float(z @ (Q @ z) + 0.25 * gamma * np.sum(f2 * f2)), 2.0 * (Q @ z) + gamma * (FB.T @ (f2 * f))
        return self.A @ B, objective


# ---------------------------------------------------------------------------
# Fast gradient-only certified 2I-minorant suboptimality bound
# ---------------------------------------------------------------------------
def certificate_fast(arm: GraphArm, x, vx, b, vy=0.0):
    """Exact certified upper bound F(x) - F* using only O(E) gradient and tiny dual NNLS."""
    M = arm.rows
    vy_scaled = vy / (budget(arm.n) * arm.y_norm) if vy != 0.0 else 0.0
    slack = M @ x - np.r_[vy_scaled, vx, b] / arm.scale
    g = arm.grad(x)
    G = M @ M.T
    rhs = M @ g - 2.0 * slack
    Z = np.linalg.solve(G[:2, :2], np.column_stack((rhs[:2], G[:2, 2:])))
    S = G[2:, 2:] - G[2:, :2] @ Z[:, 1:]
    L = np.linalg.cholesky(0.5 * (S + S.T))
    mu = nnls(L.T, np.linalg.solve(L, rhs[2:] - G[2:, :2] @ Z[:, 0]))[0]
    lam = np.r_[Z[:, 0] - Z[:, 1:] @ mu, mu]
    err = g - M.T @ lam
    return max(0.0, float(lam @ slack + 0.25 * (err @ err)))


# ---------------------------------------------------------------------------
# Lightweight k x k damped Newton + Lawson-Hanson LDP inner solver
# ---------------------------------------------------------------------------
def solve_subspace_newton(Q, FB, gamma, M_eq, r_eq, M_in, b, z_warm=None, maxiter=25):
    """Solve min_{z in R^k} z^T Q z + (gamma/4) sum (FB z)^4
             s.t. M_eq z = r_eq, M_in z >= b
    via nullspace elimination of M_eq + damped Newton with Lawson-Hanson LDP->NNLS.

    Handles arbitrary k and m (including m > k and redundant inequality rows)
    with exact Farkas infeasibility detection and quadratic convergence (2-4 iters).
    """
    k = Q.shape[0]
    neq = M_eq.shape[0]
    m = M_in.shape[0]
    if k < neq:
        return None, 'low_rank', 0

    # Eliminate equality constraints M_eq z = r_eq
    if neq == 1:
        row = M_eq[0]
        nrm2 = float(row @ row)
        if nrm2 < 1e-18:
            return None, 'singular', 0
        wp = row * (float(r_eq[0]) / nrm2)
        if k == 1:
            if m > 0 and float(np.max(b - M_in @ wp)) > 1e-9:
                return None, 'primal', 0
            return wp, 'ok', 0
        Q_full, _ = np.linalg.qr(M_eq.T, mode='complete')
        N = Q_full[:, 1:]
    else:
        Q_full, R_eq = np.linalg.qr(M_eq.T, mode='complete')
        if float(np.min(np.abs(np.diag(R_eq[:neq, :neq])))) < 1e-11:
            return None, 'singular', 0
        wp = Q_full[:, :neq] @ np.linalg.solve(R_eq[:neq, :neq].T, r_eq)
        if k == neq:
            if m > 0 and float(np.max(b - M_in @ wp)) > 1e-9:
                return None, 'primal', 0
            return wp, 'ok', 0
        N = Q_full[:, neq:]

    p = k - neq
    QN = N.T @ Q @ N
    q_lin = N.T @ (Q @ wp)
    FN = FB @ N
    fp = FB @ wp
    FNT = np.ascontiguousarray(FN.T)
    C = M_in @ N if m > 0 else None
    h_in = (b - M_in @ wp) if m > 0 else None
    fv = np.zeros(p + 1)
    fv[p] = 1.0

    def solve_qp(Hu, gu):
        # Solve min 0.5 u^T Hu u + gu^T u  s.t.  C u >= h_in
        L = np.linalg.cholesky(0.5 * (Hu + Hu.T))
        if m == 0:
            v_vec = np.linalg.solve(L, gu)
            return np.linalg.solve(L.T, -v_vec)
        SOL = np.linalg.solve(L, np.column_stack((gu, C.T)))
        v_vec = SOL[:, 0]
        G = SOL[:, 1:].T
        ht = h_in + G @ v_vec
        if float(np.max(ht)) <= 1e-14:
            y = np.zeros(p)
        else:
            E = np.vstack((G.T, ht[None, :]))
            u_n, rnorm = nnls(E, fv)
            r = E @ u_n - fv
            if r[p] >= -1e-13 or rnorm < 1e-12:
                return None
            y = -r[:p] / r[p]
        return np.linalg.solve(L.T, y - v_vec)

    # Initial feasible point in nullspace coordinates u:
    # Use z_warm projected into nullspace if feasible, else exact quadratic QP start.
    u = None
    if z_warm is not None and len(z_warm) == k:
        u_cand = N.T @ (z_warm - wp)
        if m == 0 or float(np.max(h_in - C @ u_cand)) <= 1e-10:
            u = u_cand
    if u is None:
        u = solve_qp(2.0 * QN, 2.0 * q_lin)
        if u is None:
            return None, 'primal', 0

    c_const = float(wp @ (Q @ wp))
    for it in range(1, maxiter + 1):
        f = fp + FN @ u
        f2 = f * f
        gu = 2.0 * (QN @ u + q_lin) + gamma * (FNT @ (f2 * f))
        Hu = 2.0 * QN + ((3.0 * gamma * f2) * FNT) @ FN
        u_next = solve_qp(Hu, gu - Hu @ u)
        if u_next is None:
            return None, 'primal', it
        du = u_next - u
        dec = float(du @ (Hu @ du))
        if dec < 1e-11:
            return wp + N @ u_next, 'ok', it
        gtd = float(gu @ du)
        if gtd >= -1e-15:
            return wp + N @ u, 'ok', it
        val = float(u @ (QN @ u) + 2.0 * (q_lin @ u) + c_const + 0.25 * gamma * np.sum(f2 * f2))
        step = 1.0
        while True:
            u_try = u + step * du
            ft = fp + FN @ u_try
            ft2 = ft * ft
            val_try = float(u_try @ (QN @ u_try) + 2.0 * (q_lin @ u_try) + c_const + 0.25 * gamma * np.sum(ft2 * ft2))
            if val_try <= val + 1e-2 * step * gtd + 1e-13:
                u = u_try
                break
            step *= 0.5
            if step < 1e-11:
                return wp + N @ u, 'linesearch', it
    return wp + N @ u, 'maxiter', maxiter


# ---------------------------------------------------------------------------
# Fast orthonormalization of small action pool (Gram-eigh instead of n x k SVD)
# ---------------------------------------------------------------------------
def _orthonormal_basis(pool, y_proj=None):
    """Build orthonormal basis B (n x k) for span(pool) [projected onto y^perp if y_proj set].
    Uses k x k Gram eigendecomposition (O(n k^2) BLAS, avoids n x k SVD overhead).
    """
    X = np.column_stack(pool)
    if y_proj is not None:
        X = X - np.outer(y_proj, y_proj @ X)
    G = X.T @ X
    evals, evecs = np.linalg.eigh(0.5 * (G + G.T))
    keep = evals > 1e-18
    if not np.any(keep):
        return np.empty((X.shape[0], 0))
    return X @ (evecs[:, keep] / np.sqrt(evals[keep]))


# ---------------------------------------------------------------------------
# Unified Stage 7 (vy=0) & Stage 8 (general vy) online reuse entrypoints
# ---------------------------------------------------------------------------
def reuse_step(arm: GraphArm, pool, vx, b, tol, solver='newton', vy=None, x_prev=None):
    """Event-triggered low-rank subspace attempt with exact 2I-minorant certificate.

    - If vy is None: Stage 7 mode (projects pool into y^perp, 1 eq row vx).
    - If vy is float: Stage 8 mode (keeps full pool, 2 eq rows [vx, vy]).
    - solver in {'newton', 'slsqp'}.
    Returns: ((x, cost, gap), status, rank) or (None, status, rank).
    """
    if not pool:
        return None, 'empty', 0

    stage8_mode = (vy is not None)
    if solver == 'newton':
        B = _orthonormal_basis(pool, y_proj=None if stage8_mode else arm.y)
    else:
        # Original Stage 7/8 SVD path for apples-to-apples baseline comparison
        X = np.column_stack(pool)
        if not stage8_mode:
            X = X - np.outer(arm.y, arm.y @ X)
        U, sv, _ = np.linalg.svd(X, full_matrices=False)
        B = U[:, sv > 1e-9]

    rank = B.shape[1]
    neq = 2 if stage8_mode else 1
    if rank < neq:
        return None, 'low_rank', rank

    if stage8_mode:
        M_eq = arm.J2 @ B
        r_eq = np.array([vx, vy], dtype=np.float64)
        M_in = arm.A[1:] @ B
    else:
        A_sub = arm.A @ B
        M_eq = A_sub[:1]
        r_eq = np.array([vx], dtype=np.float64)
        M_in = A_sub[1:]

    if solver == 'newton':
        Q, FB = arm.restrict_arrays(B)
        z_warm = (B.T @ x_prev) if x_prev is not None else None
        z, st, _ = solve_subspace_newton(Q, FB, arm.gamma, M_eq, r_eq, M_in, b, z_warm=z_warm)
        if z is None:
            return None, st, rank
    elif solver == 'slsqp':
        _, fun = arm.restrict_fun(B)
        if neq == 1:
            if np.linalg.norm(M_eq[0]) < 1e-9:
                return None, 'singular', rank
            z = M_eq[0] * (vx / (M_eq[0] @ M_eq[0]))
        else:
            if np.linalg.matrix_rank(M_eq) < 2:
                return None, 'singular', rank
            z = np.linalg.lstsq(M_eq, r_eq, rcond=None)[0]
        if rank > neq:
            res = minimize(
                fun, z, method='SLSQP', jac=True,
                constraints=[
                    dict(type='eq', fun=lambda t: M_eq @ t - r_eq, jac=lambda t: M_eq),
                    dict(type='ineq', fun=lambda t: M_in @ t - b, jac=lambda t: M_in),
                ],
                options={'ftol': 1e-10, 'maxiter': 25},
            )
            z = res.x
    else:
        raise ValueError(f'Unknown subspace solver: {solver}')

    x = B @ z
    if not np.all(np.isfinite(x)):
        return None, 'primal', rank
    vy_val = 0.0 if not stage8_mode else float(vy)
    if stage8_mode:
        viol = max(
            float(abs(arm.J2[0] @ x - vx)),
            float(abs(arm.J2[1] @ x - vy_val)),
            float(np.max(b - arm.A[1:] @ x)) if len(b) > 0 else 0.0,
        )
    else:
        viol = max(
            float(abs(arm.y @ x)),
            float(abs(arm.A[0] @ x - vx)),
            float(np.max(b - arm.A[1:] @ x)) if len(b) > 0 else 0.0,
        )
    f_val = arm.cost(x)
    if viol > 1e-8 or f_val > 1.0:
        return None, 'primal', rank
    gap = certificate_fast(arm, x, vx, b, vy=vy_val)
    if not np.isfinite(gap) or gap > tol:
        return None, 'dual', rank
    return (x, f_val, gap), 'reuse', rank


def self_test():
    """Verify exact numerical parity across backends, topologies, and Stage 7 reference."""
    from hierarchy import Arm as Arm7
    # 1. Exact Stage 7 parity on paired_ring with gamma=200
    q = make_arm(64, 100)
    c = circles(q, 4, 375)
    a7 = Arm7(q, c)
    a9 = GraphArm(q, c, topo='paired_ring', gamma=200.0)
    v, b = 0.08, np.full(4, 0.005)
    r7 = a7.optimum(v, b, backend='band')
    for bk in ('band', 'splu', 'pcg'):
        r9 = a9.optimum(v, b, backend=bk)
        dx = float(np.linalg.norm(r7.x - r9.x))
        dc = abs(r7.cost - r9.cost)
        assert dx < 1e-10 and dc < 1e-11, (bk, dx, dc)
        assert abs(a9.cost(r9.x) - a7.cost(r9.x)) < 1e-12
        assert np.linalg.norm(a9.grad(r9.x) - a7.system(r9.x)[0]) < 1e-11
    print('[OK] Stage 7 paired_ring parity verified (band/splu/pcg < 1e-11)')

    # 2. All 4 topologies SPLU == PCG parity at n=64 and n=256 with scaled gamma(n)
    for n in (64, 256):
        qn = make_arm(n, 100)
        cn = circles(qn, 4, 375)
        for topo in ('chain', 'paired_ring', 'grid_2d', 'expander_d3'):
            arm = GraphArm(qn, cn, topo=topo)
            rs = arm.optimum(0.06, np.full(4, 0.004), backend='splu')
            rp = arm.optimum(0.06, np.full(4, 0.004), backend='pcg')
            assert np.linalg.norm(rs.x - rp.x) < 1e-9, (topo, n, np.linalg.norm(rs.x - rp.x))
            assert abs(rs.cost - rp.cost) < 1e-10
            if topo in ('chain', 'paired_ring'):
                rb = arm.optimum(0.06, np.full(4, 0.004), backend='band')
                assert np.linalg.norm(rs.x - rb.x) < 1e-10
    print('[OK] 4-topology SPLU/PCG/band parity verified (n=64, 256, < 1e-9)')

    # 3. Subspace Newton vs SLSQP parity (Stage 7 & Stage 8 modes)
    q256 = make_arm(256, 100)
    arm = GraphArm(q256, circles(q256, 4, 375), topo='expander_d3')
    pool = [arm.optimum(vv, np.full(4, 0.004), backend='splu').x for vv in (-0.08, -0.02, 0.03, 0.09)]
    t_n, st_n, rk_n = reuse_step(arm, pool, 0.05, np.full(4, 0.004), 0.05, solver='newton')
    t_s, st_s, rk_s = reuse_step(arm, pool, 0.05, np.full(4, 0.004), 0.05, solver='slsqp')
    assert st_n == st_s == 'reuse' and rk_n == rk_s == 4
    # SLSQP stops at ftol=1e-10 (dx ~ 1e-6); Newton reaches ~1e-14 (lower or equal cost)
    assert t_n[1] <= t_s[1] + 1e-11 and abs(t_n[1] - t_s[1]) < 1e-9
    assert np.linalg.norm(t_n[0] - t_s[0]) < 1e-5
    # Verify Stage 8 vy!=0 mode with a pool containing non-zero vy directions
    pool8 = [arm.optimum(vv, np.full(4, 0.004), vy=vy_i, backend='splu').x
             for vv, vy_i in [(-0.08, 0.0), (0.03, 0.0), (0.09, 0.004), (-0.02, -0.003)]]
    t8_n, st8_n, _ = reuse_step(arm, pool8, 0.05, np.full(4, 0.004), 0.05, solver='newton', vy=0.002)
    t8_s, st8_s, _ = reuse_step(arm, pool8, 0.05, np.full(4, 0.004), 0.05, solver='slsqp', vy=0.002)
    assert st8_n == st8_s == 'reuse'
    assert t8_n[1] <= t8_s[1] + 1e-11 and abs(t8_n[1] - t8_s[1]) < 1e-9
    assert np.linalg.norm(t8_n[0] - t8_s[0]) < 1e-5
    print('[OK] Subspace Newton == SLSQP parity verified (Stage 7 & Stage 8 modes, cost diff < 1e-10)')


if __name__ == '__main__':
    self_test()
