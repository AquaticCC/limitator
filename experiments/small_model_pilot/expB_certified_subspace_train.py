"""Small-Model Pilot — Experiment B:
Applying the ATG+SAC+Limitator mechanism (zero weight pruning + event-triggered
certified dynamic low-rank parameter-update subspace + curvature Gauss-Newton
step + automatic full-space fallback) DIRECTLY to neural network training!

Tests:
  B1. Two-regime nonlinear MLP training (d = 2,980 parameters, sudden task shift
      at step 150) comparing:
        - Full-Adam (full d=2,980 baseline)
        - Static-LowRank (frozen k=12 subspace after warmup -> stalls on shift!)
        - Blind-LowRank (rolling k=12 without gradient-residual certification)
        - Certified-Limitator-GN (k=12 rolling orthonormal basis + orthogonal
          gradient energy certification eta_t <= tau + exact 12x12 Gauss-Newton
          step inside subspace + event-triggered full-space escalation on shift!)
  B2. Honest failure boundary under noisy stochastic mini-batch SGD:
      measures how orthogonal gradient energy eta_t and subspace reuse rate
      degrade as mini-batch noise increases (exact analog of Stage 7/9 switching!).

Outputs:
  - expB1_subspace_train_trace.csv
  - expB1_subspace_train_summary.csv
  - expB2_noisy_sgd_boundary.csv
"""
import csv
from pathlib import Path
from time import perf_counter
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

torch.set_num_threads(1)
HERE = Path(__file__).resolve().parent


def write_csv(name, rows):
    with (HERE / name).open('w', newline='', encoding='utf8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


class SmoothMLP(nn.Module):
    """3-layer nonlinear MLP with d = 2,980 parameters."""
    def __init__(self, in_dim=8, hid=48, out_dim=4):
        super().__init__()
        self.fc1 = nn.Linear(in_dim, hid)
        self.fc2 = nn.Linear(hid, hid)
        self.fc3 = nn.Linear(hid, out_dim)

    def forward(self, x):
        h = torch.tanh(self.fc1(x))
        h = torch.tanh(self.fc2(h))
        return self.fc3(h)


def flatten_params(model):
    return torch.cat([p.detach().reshape(-1) for p in model.parameters()])


def set_params_from_flat(model, vec):
    offset = 0
    with torch.no_grad():
        for p in model.parameters():
            n = p.numel()
            p.copy_(vec[offset:offset + n].reshape(p.shape))
            offset += n


def flatten_grads(model):
    return torch.cat([p.grad.detach().reshape(-1) for p in model.parameters()])


def make_regime_data(n_pts=256, seed=42):
    rng = np.random.default_rng(seed)
    X = rng.uniform(-1.5, 1.5, size=(n_pts, 8)).astype(np.float32)
    # Regime 1: smooth coupled nonlinear targets
    y1 = np.stack([
        np.sin(X[:, 0] + 0.5 * X[:, 1]) + 0.3 * (X[:, 2] ** 2),
        np.cos(X[:, 2] - 0.6 * X[:, 3]) - 0.25 * X[:, 0] * X[:, 4],
        0.5 * np.tanh(X[:, 4] + X[:, 5]) + 0.4 * np.sin(X[:, 6]),
        0.3 * (X[:, 1] * X[:, 7]) + 0.5 * np.cos(X[:, 0] + X[:, 7]),
    ], axis=1).astype(np.float32)
    # Regime 2: sharp rotated/shifted nonlinear targets (distribution/task shift!)
    y2 = np.stack([
        np.cos(1.3 * X[:, 5] - X[:, 6]) + 0.4 * np.sin(X[:, 7] * X[:, 0]),
        -0.8 * np.sin(X[:, 1] + X[:, 4]) + 0.35 * (X[:, 3] ** 2),
        0.7 * np.tanh(X[:, 0] - 1.2 * X[:, 2]) - 0.4 * X[:, 5] * X[:, 7],
        0.6 * np.sin(X[:, 2] + X[:, 3] + X[:, 6]) - 0.25 * (X[:, 1] ** 2),
    ], axis=1).astype(np.float32)
    return torch.tensor(X), torch.tensor(y1), torch.tensor(y2)


def loss_and_grad(model, X, Y, wd=1e-4):
    model.zero_grad(set_to_none=True)
    pred = model(X)
    mse = F.mse_loss(pred, Y)
    theta = flatten_params(model)
    reg = 0.5 * wd * float(theta @ theta)
    loss = mse + 0.5 * wd * sum((p * p).sum() for p in model.parameters())
    loss.backward()
    return float(loss.detach()), float(mse.detach()), flatten_grads(model)


def subspace_gauss_newton_step(model, theta0, X, Y, B, g_full, wd=1e-4, damping=1e-2):
    """Exact k x k Gauss-Newton step inside col(B) via k directional forward-diffs
    (exact JVP approximation with eps=1e-4, zero d x d Hessian allocation!).
    """
    k = B.shape[1]
    g_sub = B.T @ g_full  # k
    with torch.no_grad():
        set_params_from_flat(model, theta0)
        f0 = model(X)  # (N, out)
        N_out = f0.numel()
        eps = 1e-4
        # Compute J_B = df/dz in R^{N_out x k} via k forward passes (tiny!)
        J_cols = []
        for j in range(k):
            set_params_from_flat(model, theta0 + eps * B[:, j])
            fj = model(X)
            J_cols.append(((fj - f0) / eps).reshape(-1))
        J_B = torch.stack(J_cols, dim=1)  # (N_out, k)
        # Gauss-Newton Hessian of MSE (2/N_out * J^T J) + wd * I + damping * I
        H_sub = (2.0 / N_out) * (J_B.T @ J_B) + (wd + damping) * torch.eye(k)
        # Solve k x k SPD linear system
        dz = -torch.linalg.solve(H_sub, g_sub)
        dx = B @ dz
        # Armijo backtracking line search on exact loss
        loss0 = float(F.mse_loss(f0, Y)) + 0.5 * wd * float(theta0 @ theta0)
        gtd = float(g_sub @ dz)
        step = 1.0
        best_theta = theta0
        best_loss = loss0
        if gtd < 0:
            for _ in range(8):
                th_try = theta0 + step * dx
                set_params_from_flat(model, th_try)
                f_try = model(X)
                l_try = float(F.mse_loss(f_try, Y)) + 0.5 * wd * float(th_try @ th_try)
                if l_try <= loss0 + 1e-4 * step * gtd:
                    best_theta, best_loss = th_try, l_try
                    break
                step *= 0.5
        set_params_from_flat(model, best_theta)
    return best_theta, best_loss


def orthonormalize_cols(cols):
    M = torch.stack(cols, dim=1)  # (d, m)
    G = M.T @ M
    evals, evecs = torch.linalg.eigh(0.5 * (G + G.T))
    keep = evals > 1e-12 * max(1.0, float(evals.max()))
    if not keep.any():
        return None
    return M @ (evecs[:, keep] / torch.sqrt(evals[keep]))


def run_expB1():
    X_tr, Y1_tr, Y2_tr = make_regime_data(n_pts=256, seed=42)
    X_te, Y1_te, Y2_te = make_regime_data(n_pts=256, seed=99)

    torch.manual_seed(0)
    base_model = SmoothMLP()
    theta_init = flatten_params(base_model).clone()
    d = len(theta_init)
    k_cap = 12
    tau_cert = 0.12  # certified orthogonal gradient energy threshold (retain >=88% steepest descent energy!)
    shift_step = 150
    total_steps = 300
    wd = 1e-4

    print(f'[B1] Nonlinear MLP d={d} params, k_cap={k_cap} ({d/k_cap:.0f}x compression), shift at step {shift_step}', flush=True)

    methods = ['Full-Adam', 'Static-LowRank', 'Blind-LowRank', 'Certified-Limitator-GN']
    trace_rows = []
    summary_rows = []

    for meth in methods:
        model = SmoothMLP()
        set_params_from_flat(model, theta_init.clone())
        opt_adam = torch.optim.AdamW(model.parameters(), lr=1.5e-2, weight_decay=wd)

        pool = []
        B_frozen = None
        reuse_cnt = 0
        reuse_r1 = 0
        reuse_r2 = 0
        escalations_after_shift = 0
        t0 = perf_counter()

        for step in range(total_steps):
            Y_cur = Y1_tr if step < shift_step else Y2_tr
            Y_val = Y1_te if step < shift_step else Y2_te

            loss_val, mse_val, g = loss_and_grad(model, X_tr, Y_cur, wd=wd)
            gnorm2 = float(g @ g)
            eta = 1.0
            used_sub = False

            if meth == 'Full-Adam':
                opt_adam.step()
            elif meth == 'Static-LowRank':
                if step < k_cap:
                    opt_adam.step()
                    pool.append(g.clone())
                    if len(pool) == k_cap:
                        B_frozen = orthonormalize_cols(pool)
                else:
                    proj = B_frozen @ (B_frozen.T @ g)
                    eta = float(((g - proj) @ (g - proj)) / max(gnorm2, 1e-30))
                    # Project Adam-like / Gauss-Newton step inside frozen subspace!
                    subspace_gauss_newton_step(model, flatten_params(model), X_tr, Y_cur, B_frozen, g, wd=wd)
                    used_sub = True
            elif meth == 'Blind-LowRank':
                # Refreshes blindly only once every 25 steps without checking eta_t!
                if len(pool) < k_cap or (step % 25 == 0):
                    opt_adam.step()
                    pool.append(g.clone())
                    pool = pool[-k_cap:]
                else:
                    B = orthonormalize_cols(pool)
                    proj = B @ (B.T @ g)
                    eta = float(((g - proj) @ (g - proj)) / max(gnorm2, 1e-30))
                    subspace_gauss_newton_step(model, flatten_params(model), X_tr, Y_cur, B, g, wd=wd)
                    used_sub = True
            elif meth == 'Certified-Limitator-GN':
                B = orthonormalize_cols(pool) if len(pool) >= 2 else None
                if B is not None:
                    g_sub = B.T @ g
                    g_perp = g - B @ g_sub
                    eta = float((g_perp @ g_perp) / max(gnorm2, 1e-30))
                if B is not None and eta <= tau_cert:
                    # Certified inside k-dim subspace -> exact k x k Gauss-Newton step!
                    subspace_gauss_newton_step(model, flatten_params(model), X_tr, Y_cur, B, g, wd=wd)
                    used_sub = True
                else:
                    # Event-triggered escalation -> full Adam step + append orthogonal direction!
                    opt_adam.step()
                    pool.append(g.clone())
                    pool = pool[-k_cap:]
                    if step >= shift_step:
                        escalations_after_shift += 1

            if used_sub:
                reuse_cnt += 1
                if step < shift_step:
                    reuse_r1 += 1
                else:
                    reuse_r2 += 1

            if step % 5 == 0 or step in (shift_step - 1, shift_step, shift_step + 1, total_steps - 1):
                with torch.no_grad():
                    val_mse = float(F.mse_loss(model(X_te), Y_val))
                trace_rows.append(dict(
                    method=meth, step=step, regime=1 if step < shift_step else 2,
                    train_mse=round(mse_val, 6), val_mse=round(val_mse, 6),
                    orth_energy_eta=round(eta, 5), used_subspace=int(used_sub),
                ))

        elapsed_ms = (perf_counter() - t0) * 1e3
        # Extract end-of-Regime-1 and end-of-Regime-2 val MSE
        r1_val = [r['val_mse'] for r in trace_rows if r['method'] == meth and r['step'] == shift_step - 1][0]
        r2_val = [r['val_mse'] for r in trace_rows if r['method'] == meth and r['step'] == total_steps - 1][0]
        rec = dict(
            method=meth, d_params=d, k_cap=k_cap if meth != 'Full-Adam' else d,
            reuse_total_pct=round(100.0 * reuse_cnt / total_steps, 1),
            reuse_r1_pct=round(100.0 * reuse_r1 / shift_step, 1),
            reuse_r2_pct=round(100.0 * reuse_r2 / (total_steps - shift_step), 1),
            r1_end_val_mse=r1_val, r2_end_val_mse=r2_val,
            escalations_r2=escalations_after_shift,
            total_ms=round(elapsed_ms, 1),
        )
        summary_rows.append(rec)
        print(
            f"[B1] {meth:24s}: reuse={rec['reuse_total_pct']:5.1f}% (R1={rec['reuse_r1_pct']:4.1f}%, R2={rec['reuse_r2_pct']:4.1f}%) | "
            f"R1_valMSE={r1_val:.5f} | R2_valMSE={r2_val:.5f} | time={elapsed_ms:6.1f}ms",
            flush=True,
        )

    write_csv('expB1_subspace_train_trace.csv', trace_rows)
    write_csv('expB1_subspace_train_summary.csv', summary_rows)
    return summary_rows


def run_expB2_noisy_boundary():
    """Honest failure boundary: what happens to Certified-Limitator-GN when
    gradients are corrupted by small mini-batch sampling variance & label noise?
    """
    X_tr, Y1_tr, _ = make_regime_data(n_pts=256, seed=42)
    X_te, Y1_te, _ = make_regime_data(n_pts=256, seed=99)
    torch.manual_seed(0)
    theta_init = flatten_params(SmoothMLP()).clone()

    rows = []
    steps = 120
    k_cap = 12
    tau_cert = 0.12
    wd = 1e-4

    for bs, noise_std in [(256, 0.0), (64, 0.0), (16, 0.0), (16, 0.15), (8, 0.25)]:
        rng = np.random.default_rng(123)
        model = SmoothMLP()
        set_params_from_flat(model, theta_init.clone())
        opt = torch.optim.AdamW(model.parameters(), lr=1.5e-2, weight_decay=wd)
        pool = []
        etas = []
        reuse_cnt = 0

        for step in range(steps):
            idx = rng.choice(len(X_tr), size=bs, replace=False) if bs < len(X_tr) else np.arange(len(X_tr))
            Xb = X_tr[idx]
            Yb = Y1_tr[idx]
            if noise_std > 0:
                Yb = Yb + torch.tensor(rng.normal(0.0, noise_std, size=Yb.shape).astype(np.float32))
            _, _, g = loss_and_grad(model, Xb, Yb, wd=wd)
            gnorm2 = float(g @ g)
            B = orthonormalize_cols(pool) if len(pool) >= 2 else None
            eta = 1.0
            if B is not None:
                g_perp = g - B @ (B.T @ g)
                eta = float((g_perp @ g_perp) / max(gnorm2, 1e-30))
                etas.append(eta)
            if B is not None and eta <= tau_cert:
                subspace_gauss_newton_step(model, flatten_params(model), Xb, Yb, B, g, wd=wd)
                reuse_cnt += 1
            else:
                opt.step()
                pool.append(g.clone())
                pool = pool[-k_cap:]

        with torch.no_grad():
            val_mse = float(F.mse_loss(model(X_te), Y1_te))
        rec = dict(
            batch_size=bs, label_noise=noise_std,
            reuse_pct=round(100.0 * reuse_cnt / steps, 1),
            mean_orth_eta=round(float(np.mean(etas)), 4),
            median_orth_eta=round(float(np.median(etas)), 4),
            final_val_mse=round(val_mse, 5),
        )
        rows.append(rec)
        print(
            f"[B2 boundary] batch={bs:3d} noise={noise_std:.2f}: "
            f"reuse={rec['reuse_pct']:5.1f}% | mean_eta={rec['mean_orth_eta']:.3f} | valMSE={val_mse:.5f}",
            flush=True,
        )
    write_csv('expB2_noisy_sgd_boundary.csv', rows)
    return rows


if __name__ == '__main__':
    print('=== Small-Model Pilot Exp B1: Certified Dynamic-Rank Subspace NN Training ===', flush=True)
    run_expB1()
    print('\n=== Small-Model Pilot Exp B2: Honest Noisy Mini-Batch Boundary ===', flush=True)
    run_expB2_noisy_boundary()
    print('\n[DONE] Exp B complete.', flush=True)
