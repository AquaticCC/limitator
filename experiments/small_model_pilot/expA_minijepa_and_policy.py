"""Small-Model Pilot — Experiment A (Zero-Confound Verified Version):
  A1. Passive mini-JEPA (hand-only 1D obs vs full 65D obs) vs Active Limitator
      mini-JEPA (2D port obs) on 64-DOF full-nonlinear bifurcation arm (gamma=400).
      Samples P in [0.35, 1.65] so BOTH passive and active datasets contain genuine
      feasible AND infeasible boundaries (zero trivial all-feasible shortcut!).
      Reports balanced accuracy, false-safe rate, and continuous F2_MAE.
  A2. Closed-loop tiny MLP policy on 64-DOF dynamic 4-obstacle nonlinear arm:
        - Direct-64 (5,568 params, raw 64D output)
        - Filter-64 (5,568 params, 64D output + post-hoc linear safety projection)
        - Static-Quad-4 (1,507 params, canonical 3D nullspace in quadratic basis)
        - Limitator-Pure-ML (1,507 params, canonical 3D nullspace in nonlinear
          Limitator basis, ZERO online solver optimization!)
        - Limitator-Cert (same MLP + 70us dual certificate + event-triggered fallback)
        - Limitator-Cert-CE (after 1 round of counterexample-driven fine-tuning)

Outputs:
  - expA1_minijepa_worldmodel.csv
  - expA2_tiny_policy.csv
"""
import csv
import sys
from pathlib import Path
from time import perf_counter
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from scipy.sparse.linalg import splu

torch.set_num_threads(1)

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / 'coupled'))
sys.path.insert(0, str(ROOT / 'nonlinear'))
sys.path.insert(0, str(ROOT / 'active'))
sys.path.insert(0, str(ROOT / 'audit_patches'))
sys.path.insert(0, str(ROOT / 'bifurcation'))
sys.path.insert(0, str(ROOT / 'solver_opt'))

from model8 import Scene8, run_phase1, run_phase2, points, budget
from model9 import GraphArm, make_arm, circles, contacts, ALPHA, reuse_step, certificate_fast


def write_csv(name, rows):
    with (HERE / name).open('w', newline='', encoding='utf8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


# =============================================================================
# Experiment A1: Passive mini-JEPA vs Active Limitator Latent World Model
# =============================================================================
class MiniJEPA(nn.Module):
    """Compact JEPA-style latent predictor (NO 64D state reconstruction)."""
    def __init__(self, in_dim, act_dim=2, lat_dim=8, hid=32):
        super().__init__()
        self.enc = nn.Sequential(
            nn.Linear(in_dim, hid), nn.Tanh(),
            nn.Linear(hid, lat_dim),
        )
        self.pred = nn.Sequential(
            nn.Linear(lat_dim + act_dim, hid), nn.Tanh(),
            nn.Linear(hid, lat_dim),
        )
        self.head = nn.Sequential(
            nn.Linear(lat_dim, 16), nn.Tanh(),
            nn.Linear(16, 2),
        )

    def forward(self, obs, act):
        z = self.enc(obs)
        z_next = self.pred(torch.cat([z, act], dim=-1))
        out = self.head(z_next)
        return z, z_next, out[:, 0], out[:, 1]


def generate_bifurcation_dataset(n_samples=260, seed=7):
    """Generate 64-DOF two-phase bifurcation data with P in [0.35, 1.65] so BOTH
    passive and active sets have real feasible (~45-70%) AND infeasible (~30-55%) zones!
    """
    rng = np.random.default_rng(seed)
    amps = [0.64, 0.66, 0.68, 0.70, 0.72]
    x_targets_passive = [0.65, 0.69, 0.72]

    p1_cache = {}
    valid_xt = {}
    for amp in amps:
        sc = Scene8(n=64, amp=amp)
        for side in (-1.0, +1.0):
            valid_xt[(amp, side)] = []
            for xt in x_targets_passive:
                res1 = run_phase1(sc, side=side, x_target=xt, mode='full')
                if res1['ok']:
                    p1_cache[(amp, side, xt)] = (sc, res1['q_end'], res1['min_gap_end'])
                    valid_xt[(amp, side)].append(xt)
            assert 0.72 in valid_xt[(amp, side)]

    def make_split(regime, count):
        recs = []
        for _ in range(count):
            amp = float(rng.choice(amps))
            # Wide P range: includes 0-bit (<0.55), 1-bit (0.55..1.40), AND infeasible (>1.40)!
            P = float(rng.uniform(0.35, 1.65))
            br = float(rng.choice([-1.0, +1.0]))
            if regime == 'passive':
                side = float(rng.choice([-1.0, +1.0]))
                xt = float(rng.choice(valid_xt[(amp, side)]))
            else:
                # Active Limitator: canonical wide prep x_target=0.72;
                # 0-bit default (+1) if P <= 0.48, 1-bit aligned side if P > 0.48
                xt = 0.72
                side = br if P > 0.48 else +1.0
            sc, q_prep, g1 = p1_cache[(amp, side, xt)]
            res2 = run_phase2(sc, q_prep, P, br, mode='full')
            ok = 1.0 if res2['ok'] else 0.0
            f2_cap = float(min(res2['max_cost'], 1.5)) if np.isfinite(res2['max_cost']) else 1.5
            # Hand-only coarse obs (1D): NO internal elbow clearance or side leak!
            obs_coarse = np.array([sc.yH - 3.6], dtype=np.float32)
            # Active Limitator port obs (2D): (yH, side_bit)
            obs_active_port = np.array([sc.yH - 3.6, side], dtype=np.float32)
            # Full 64D joint state + yH (65D)
            obs_full64 = np.concatenate(([sc.yH - 3.6], q_prep)).astype(np.float32)
            act = np.array([P, br], dtype=np.float32)
            fut_y = np.array([ok, f2_cap, max(-0.2, min(0.3, res2['min_gap']))], dtype=np.float32)
            recs.append((obs_coarse, obs_active_port, obs_full64, act, ok, f2_cap, fut_y))
        return recs

    t0 = perf_counter()
    data_passive = make_split('passive', n_samples)
    data_active = make_split('active', n_samples)
    print(
        f'[A1] Generated {n_samples} passive (ok={np.mean([r[4] for r in data_passive])*100:.1f}%) '
        f'+ {n_samples} active (ok={np.mean([r[4] for r in data_active])*100:.1f}%) in {perf_counter()-t0:.1f}s',
        flush=True,
    )
    return data_passive, data_active


def train_eval_minijepa(train_recs, test_recs, obs_idx, seed=0, epochs=240):
    torch.manual_seed(seed)
    np.random.seed(seed)
    X_tr = torch.tensor(np.stack([r[obs_idx] for r in train_recs]))
    A_tr = torch.tensor(np.stack([r[3] for r in train_recs]))
    OK_tr = torch.tensor(np.array([r[4] for r in train_recs], dtype=np.float32))
    F2_tr = torch.tensor(np.array([r[5] for r in train_recs], dtype=np.float32))
    Y_tr = torch.tensor(np.stack([r[6] for r in train_recs]))

    X_te = torch.tensor(np.stack([r[obs_idx] for r in test_recs]))
    A_te = torch.tensor(np.stack([r[3] for r in test_recs]))
    OK_te = torch.tensor(np.array([r[4] for r in test_recs], dtype=np.float32))
    F2_te = torch.tensor(np.array([r[5] for r in test_recs], dtype=np.float32))

    mu = X_tr.mean(dim=0, keepdim=True)
    sd = X_tr.std(dim=0, keepdim=True).clamp(min=1e-4)
    X_tr = (X_tr - mu) / sd
    X_te = (X_te - mu) / sd

    model = MiniJEPA(in_dim=X_tr.shape[1], act_dim=2, lat_dim=8, hid=32)
    tgt_proj = nn.Linear(3, 8, bias=False)
    for p in tgt_proj.parameters():
        p.requires_grad_(False)
    opt = torch.optim.AdamW(model.parameters(), lr=8e-3, weight_decay=1e-3)

    for _ in range(epochs):
        opt.zero_grad()
        _, z_next, logit_ok, pred_f2 = model(X_tr, A_tr)
        z_tgt = F.normalize(tgt_proj(Y_tr), dim=-1)
        z_prd = F.normalize(z_next, dim=-1)
        jepa_loss = (1.0 - (z_prd * z_tgt).sum(dim=-1)).mean()
        bce_loss = F.binary_cross_entropy_with_logits(logit_ok, OK_tr)
        f2_loss = F.smooth_l1_loss(pred_f2, F2_tr)
        loss = bce_loss + 0.5 * f2_loss + 0.3 * jepa_loss
        loss.backward()
        opt.step()

    with torch.no_grad():
        _, _, logit_te, f2_te = model(X_te, A_te)
        pred_ok = (torch.sigmoid(logit_te) >= 0.5).float()
        acc = float((pred_ok == OK_te).float().mean())
        pos = (OK_te > 0.5)
        neg = (OK_te < 0.5)
        tpr = float(pred_ok[pos].mean()) if pos.any() else 1.0
        tnr = float((1.0 - pred_ok[neg]).mean()) if neg.any() else 1.0
        bal_acc = 0.5 * (tpr + tnr)
        false_safe = float(pred_ok[neg].mean()) if neg.any() else 0.0
        f2_mae = float((f2_te - F2_te).abs().mean())
        n_params = sum(p.numel() for p in model.parameters())
    return dict(n_params=n_params, acc=acc, bal_acc=bal_acc, false_safe=false_safe, f2_mae=f2_mae)


def run_expA1():
    data_passive, data_active = generate_bifurcation_dataset(n_samples=260, seed=7)
    test_passive = data_passive[160:]
    test_active = data_active[160:]
    rows = []

    configs = [
        ('Passive-HandOnly-JEPA', data_passive, test_passive, 0),
        ('Passive-Full64-JEPA', data_passive, test_passive, 2),
        ('Active-Limitator-JEPA', data_active, test_active, 1),
    ]
    for n_tr in (30, 80, 160):
        for name, d_tr_all, d_te, obs_idx in configs:
            metrics = [train_eval_minijepa(d_tr_all[:n_tr], d_te, obs_idx, seed=10 + s) for s in range(3)]
            rec = dict(
                n_train=n_tr, method=name, n_params=metrics[0]['n_params'],
                obs_dim=len(d_tr_all[0][obs_idx]),
                test_ok_rate=round(float(np.mean([r[4] for r in d_te])), 3),
                acc_mean=round(float(np.mean([m['acc'] for m in metrics])), 4),
                bal_acc_mean=round(float(np.mean([m['bal_acc'] for m in metrics])), 4),
                bal_acc_std=round(float(np.std([m['bal_acc'] for m in metrics])), 4),
                false_safe_mean=round(float(np.mean([m['false_safe'] for m in metrics])), 4),
                f2_mae_mean=round(float(np.mean([m['f2_mae'] for m in metrics])), 4),
            )
            rows.append(rec)
            print(
                f"[A1] N={n_tr:3d} {name:22s} (dim={rec['obs_dim']:2d}, p={rec['n_params']:4d}, ok%={rec['test_ok_rate']*100:4.1f}%): "
                f"bal_acc={rec['bal_acc_mean']*100:5.1f}%+-{rec['bal_acc_std']*100:3.1f}% | "
                f"false_safe={rec['false_safe_mean']*100:5.1f}% | F2_MAE={rec['f2_mae_mean']:.4f}",
                flush=True,
            )
    write_csv('expA1_minijepa_worldmodel.csv', rows)
    return rows


# =============================================================================
# Experiment A2: 4-Way Tiny Closed-Loop Policy (Sign-Canonical Nullspace!)
# =============================================================================
class TinyPolicyMLP(nn.Module):
    def __init__(self, in_dim, out_dim, hid=32):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(in_dim, hid), nn.Tanh(),
            nn.Linear(hid, hid), nn.Tanh(),
            nn.Linear(hid, out_dim),
        )

    def forward(self, x):
        return self.net(x)


def canonical_qr_basis(cols, y_proj):
    """Sign-canonical QR orthonormalization in y^perp (diag(R) > 0 guarantees
    smooth, flip-free coordinate frame for neural network regression!).
    """
    X = np.column_stack(cols)
    X = X - np.outer(y_proj, y_proj @ X)
    Q, R = np.linalg.qr(X, mode='reduced')
    signs = np.where(np.diag(R) >= 0.0, 1.0, -1.0)
    Q = Q * signs[None, :]
    keep = np.abs(np.diag(R)) > 1e-8
    return Q[:, keep]


def canonical_nullspace_frame(a: GraphArm, B):
    """Return (a_sub, N_can) where a_sub = A[0] @ B (1 x k) and N_can (k x (k-1))
    is a sign-canonical orthonormal basis of ker(a_sub) so z = wp(v) + N_can @ u
    satisfies A[0] @ (B @ z) == v identically to 1e-15!
    """
    a_sub = a.A[0] @ B
    k = len(a_sub)
    nrm = float(np.linalg.norm(a_sub))
    e1 = a_sub / nrm
    # Householder reflection mapping e1 -> [1, 0, ..., 0] gives smooth canonical nullspace!
    # Choose sign so reflector never cancels near e1 = [1, 0, ...]
    v_h = e1.copy()
    s = 1.0 if e1[0] >= 0.0 else -1.0
    v_h[0] += s
    H = np.eye(k) - 2.0 * np.outer(v_h, v_h) / float(v_h @ v_h)
    # Columns 1..k-1 of H span ker(a_sub) smoothly with no random sign flips!
    N_can = H[:, 1:]
    return a_sub, N_can


def static_quad_canonical_basis(arm: GraphArm):
    """Sign-canonical 4D pure-quadratic task basis K(q)^{-1} A[0:4]^T in y^perp."""
    H0, _ = arm._assemble_sparse_H(np.zeros(arm.n), fmt='csc')
    lu = splu(H0)
    cols = lu.solve(arm.R[:5].T)
    return canonical_qr_basis([cols[:, j] for j in range(1, 5)], arm.y)


def collect_policy_demos(n_trajs, seed_base, steps=180, dt=0.015):
    q0 = make_arm(64, 100)
    c0 = circles(q0, 4, 375)
    tip0 = points(q0)[-1]
    norm0 = contacts(q0, c0)[2]

    # Canonical 4 nonlinear anchor actions (spanning both speeds & obstacle push)
    arm0 = GraphArm(q0, c0, topo='paired_ring')
    anchor_pool = [
        arm0.optimum(v_a, b_a, backend='band').x
        for v_a, b_a in [
            (0.065, np.full(4, 0.002)),
            (-0.065, np.full(4, 0.002)),
            (0.010, np.array([0.015, 0.002, 0.015, 0.002])),
            (-0.010, np.array([0.002, 0.015, 0.002, 0.015])),
        ]
    ]

    rng = np.random.default_rng(seed_base)
    trajs = []
    for _ in range(n_trajs):
        amp_x = float(rng.uniform(0.018, 0.036))
        omega = float(rng.uniform(1.0, 1.8))
        phase = float(rng.uniform(0.0, 2.0 * np.pi))
        obs_amp = float(rng.uniform(0.030, 0.047))
        q = q0.copy()
        feats_full, feats_port, targets_x, targets_u_lim, targets_u_quad = [], [], [], [], []
        for i in range(steps):
            t = i * dt
            centers = c0 + obs_amp * (1.0 - np.cos(omega * 0.7 * t)) * 0.5 * norm0
            dc = obs_amp * (omega * 0.7) * np.sin(omega * 0.7 * t) * 0.5 * norm0
            goal = tip0 + np.array([amp_x * (np.sin(omega * t + phase) - np.sin(phase)), 0.0])
            v_ff = amp_x * omega * np.cos(omega * t + phase)
            a = GraphArm(q, centers, topo='paired_ring')
            tip = points(q)[-1]
            v = v_ff + 4.0 * (goal[0] - tip[0])
            b = (a.normal * dc).sum(axis=1) - ALPHA * a.gap
            sol = a.optimum(v, b, backend='band')
            x = sol.x

            # Sign-canonical 4D Limitator basis & 3D nullspace coordinates u_lim!
            B_lim = canonical_qr_basis(anchor_pool, a.y)
            a_sub_l, N_l = canonical_nullspace_frame(a, B_lim)
            wp_l = a_sub_l * (v / float(a_sub_l @ a_sub_l))
            u_lim = N_l.T @ (B_lim.T @ x - wp_l)

            # Sign-canonical 4D static quadratic basis & 3D nullspace coordinates u_q!
            B_q = static_quad_canonical_basis(a)
            a_sub_q, N_q = canonical_nullspace_frame(a, B_q)
            wp_q = a_sub_q * (v / float(a_sub_q @ a_sub_q))
            u_q = N_q.T @ (B_q.T @ x - wp_q)

            f_port = np.concatenate(([v, tip[0] - tip0[0]], b, a.gap)).astype(np.float32)
            f_full = np.concatenate((f_port, (q - q0).astype(np.float32)))
            feats_port.append(f_port)
            feats_full.append(f_full)
            targets_x.append(x.astype(np.float32))
            targets_u_lim.append(u_lim.astype(np.float32))
            targets_u_quad.append(u_q.astype(np.float32))
            q = q + dt * budget(64) * x
        trajs.append(dict(
            amp_x=amp_x, omega=omega, phase=phase, obs_amp=obs_amp,
            feats_full=np.stack(feats_full), feats_port=np.stack(feats_port),
            targets_x=np.stack(targets_x), targets_u_lim=np.stack(targets_u_lim),
            targets_u_quad=np.stack(targets_u_quad),
        ))
    return q0, c0, tip0, norm0, anchor_pool, trajs


def fit_tiny_policy(X_np, Y_np, hid=32, epochs=280, seed=0, lr=6e-3):
    torch.manual_seed(seed)
    X = torch.tensor(X_np, dtype=torch.float32)
    Y = torch.tensor(Y_np, dtype=torch.float32)
    mu = X.mean(dim=0, keepdim=True)
    sd = X.std(dim=0, keepdim=True).clamp(min=1e-4)
    Xn = (X - mu) / sd
    model = TinyPolicyMLP(X.shape[1], Y.shape[1], hid=hid)
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-4)
    for _ in range(epochs):
        opt.zero_grad()
        loss = F.mse_loss(model(Xn), Y)
        loss.backward()
        opt.step()
    return model, mu.numpy()[0], sd.numpy()[0]


def safety_project_linear(a: GraphArm, x_hat, v, b):
    from scipy.optimize import nnls
    M = a.rows
    t = np.r_[0.0, v, b] / a.scale
    G = M @ M.T
    r = t - M @ x_hat
    Z = np.linalg.solve(G[:2, :2], np.column_stack((r[:2], G[:2, 2:])))
    S = G[2:, 2:] - G[2:, :2] @ Z[:, 1:]
    L = np.linalg.cholesky(0.5 * (S + S.T))
    mu = nnls(L.T, np.linalg.solve(L, r[2:] - G[2:, :2] @ Z[:, 0]))[0]
    lam = np.r_[Z[:, 0] - Z[:, 1:] @ mu, mu]
    return x_hat + M.T @ lam


def eval_policy_rollout(mode, model, mu, sd, q0, c0, tip0, norm0, anchor_pool, test_specs,
                        steps=180, dt=0.015, cert_tol=0.02, collect_ce=False):
    pass_cnt = 0
    max_track_all, min_gap_all, max_F_all = [], [], []
    budget_viol_steps = coll_steps = fallback_steps = full_fb_steps = total_steps = 0
    times_ms = []
    ce_X, ce_Y = [], []

    for spec in test_specs:
        amp_x, omega, phase, obs_amp = spec['amp_x'], spec['omega'], spec['phase'], spec['obs_amp']
        q = q0.copy()
        pool = [p.copy() for p in anchor_pool]
        x_prev = None
        max_tr, min_g, max_f = 0.0, np.inf, 0.0
        traj_ok = True

        for i in range(steps):
            t = i * dt
            centers = c0 + obs_amp * (1.0 - np.cos(omega * 0.7 * t)) * 0.5 * norm0
            dc = obs_amp * (omega * 0.7) * np.sin(omega * 0.7 * t) * 0.5 * norm0
            goal = tip0 + np.array([amp_x * (np.sin(omega * t + phase) - np.sin(phase)), 0.0])
            v_ff = amp_x * omega * np.cos(omega * t + phase)
            a = GraphArm(q, centers, topo='paired_ring')
            tip = points(q)[-1]
            v = v_ff + 4.0 * (goal[0] - tip[0])
            b = (a.normal * dc).sum(axis=1) - ALPHA * a.gap
            f_port = np.concatenate(([v, tip[0] - tip0[0]], b, a.gap)).astype(np.float32)
            f_full = np.concatenate((f_port, (q - q0).astype(np.float32)))

            t0 = perf_counter()
            if mode in ('Direct-64', 'Filter-64'):
                inp = torch.tensor((f_full - mu) / sd, dtype=torch.float32)
                with torch.no_grad():
                    x_hat = model(inp).numpy().astype(np.float64)
                x = x_hat if mode == 'Direct-64' else safety_project_linear(a, x_hat, v, b)
            elif mode == 'Static-Quad-4':
                B_q = static_quad_canonical_basis(a)
                a_sub_q, N_q = canonical_nullspace_frame(a, B_q)
                wp_q = a_sub_q * (v / float(a_sub_q @ a_sub_q))
                inp = torch.tensor((f_port - mu) / sd, dtype=torch.float32)
                with torch.no_grad():
                    u_hat = model(inp).numpy().astype(np.float64)
                x = B_q @ (wp_q + N_q @ u_hat)
            elif mode in ('Limitator-Pure-ML', 'Limitator-Cert', 'Limitator-Cert-CE'):
                # Always infer in the canonical 4-anchor Limitator coordinate frame!
                B_lim = canonical_qr_basis(anchor_pool, a.y)
                a_sub_l, N_l = canonical_nullspace_frame(a, B_lim)
                wp_l = a_sub_l * (v / float(a_sub_l @ a_sub_l))
                inp = torch.tensor((f_port - mu) / sd, dtype=torch.float32)
                with torch.no_grad():
                    u_hat = model(inp).numpy().astype(np.float64)
                x_ml = B_lim @ (wp_l + N_l @ u_hat)
                if mode == 'Limitator-Pure-ML':
                    x = x_ml
                else:
                    # Exact y@x=0 and A[0]@x=v already hold to 1e-15! Check obstacles, budget & dual cert:
                    in_viol = float(np.max(b - a.A[1:] @ x_ml))
                    f_ml = a.cost(x_ml)
                    accepted = False
                    if in_viol <= 1e-7 and f_ml <= 1.0:
                        gap = certificate_fast(a, x_ml, v, b)
                        if gap <= cert_tol:
                            x = x_ml
                            accepted = True
                    if not accepted:
                        fallback_steps += 1
                        trial, _, _ = reuse_step(a, pool, v, b, cert_tol, solver='newton', x_prev=x_prev)
                        if trial is not None:
                            x = trial[0]
                        else:
                            full_fb_steps += 1
                            sol = a.optimum(v, b, backend='band')
                            x = sol.x
                            pool.append(x)
                            pool = pool[-4:]
                        if collect_ce:
                            u_true = N_l.T @ (B_lim.T @ x - wp_l)
                            ce_X.append(f_port)
                            ce_Y.append(u_true.astype(np.float32))
            times_ms.append((perf_counter() - t0) * 1e3)
            x_prev = x
            total_steps += 1

            f_val = a.cost(x)
            max_f = max(max_f, f_val)
            if f_val > 1.0 + 1e-6:
                budget_viol_steps += 1
                traj_ok = False
            q = q + dt * budget(64) * x
            t_next = (i + 1) * dt
            goal_next = tip0 + np.array([amp_x * (np.sin(omega * t_next + phase) - np.sin(phase)), 0.0])
            tr_err = float(np.linalg.norm(points(q)[-1] - goal_next))
            max_tr = max(max_tr, tr_err)
            centers_next = c0 + obs_amp * (1.0 - np.cos(omega * 0.7 * t_next)) * 0.5 * norm0
            g_next = float(np.min(contacts(q, centers_next)[1]))
            min_g = min(min_g, g_next)
            if g_next < -1e-5:
                coll_steps += 1
                traj_ok = False
        if max_tr > 0.015:
            traj_ok = False
        if traj_ok:
            pass_cnt += 1
        max_track_all.append(max_tr)
        min_gap_all.append(min_g)
        max_F_all.append(max_f)

    arr = np.array(times_ms)
    res = dict(
        method=mode,
        n_params=sum(p.numel() for p in model.parameters()),
        pass_trajs=f'{pass_cnt}/{len(test_specs)}',
        pass_rate=round(pass_cnt / len(test_specs), 4),
        max_track_err=round(float(np.max(max_track_all)), 5),
        min_gap=round(float(np.min(min_gap_all)), 5),
        max_budget_F=round(float(np.max(max_F_all)), 4),
        budget_viol_pct=round(100.0 * budget_viol_steps / total_steps, 2),
        coll_pct=round(100.0 * coll_steps / total_steps, 2),
        ml_accept_pct=round(100.0 * (total_steps - fallback_steps) / total_steps, 1),
        full_fb_pct=round(100.0 * full_fb_steps / total_steps, 2),
        mean_ms=round(float(arr.mean()), 4),
        p99_ms=round(float(np.percentile(arr, 99)), 4),
    )
    return res, ce_X, ce_Y


def run_expA2():
    print('\n[A2] Collecting 64-DOF nonlinear demos (8 train, 4 val, 6 unseen test)...', flush=True)
    t0 = perf_counter()
    q0, c0, tip0, norm0, anchor_pool, train_trajs = collect_policy_demos(8, seed_base=100, steps=180)
    _, _, _, _, _, val_trajs = collect_policy_demos(4, seed_base=200, steps=180)
    _, _, _, _, _, test_trajs = collect_policy_demos(6, seed_base=300, steps=180)
    print(f'[A2] Demo collection done in {perf_counter()-t0:.1f}s', flush=True)

    X_full_tr = np.concatenate([tr['feats_full'] for tr in train_trajs], axis=0)
    X_port_tr = np.concatenate([tr['feats_port'] for tr in train_trajs], axis=0)
    Y_x_tr = np.concatenate([tr['targets_x'] for tr in train_trajs], axis=0)
    Y_ulim_tr = np.concatenate([tr['targets_u_lim'] for tr in train_trajs], axis=0)
    Y_uquad_tr = np.concatenate([tr['targets_u_quad'] for tr in train_trajs], axis=0)

    seeds = (1, 2, 3)
    seed_rows = []
    method_order = [
        'Direct-64', 'Filter-64', 'Static-Quad-4',
        'Limitator-Pure-ML', 'Limitator-Cert', 'Limitator-Cert-CE',
    ]

    for sd_id in seeds:
        m_full, mu_f, sd_f = fit_tiny_policy(X_full_tr, Y_x_tr, hid=32, epochs=280, seed=sd_id)
        m_quad, mu_q, sd_q = fit_tiny_policy(X_port_tr, Y_uquad_tr, hid=32, epochs=280, seed=sd_id)
        m_lim, mu_l, sd_l = fit_tiny_policy(X_port_tr, Y_ulim_tr, hid=32, epochs=280, seed=sd_id)

        for mode, mod, mu, sd in [
            ('Direct-64', m_full, mu_f, sd_f),
            ('Filter-64', m_full, mu_f, sd_f),
            ('Static-Quad-4', m_quad, mu_q, sd_q),
            ('Limitator-Pure-ML', m_lim, mu_l, sd_l),
            ('Limitator-Cert', m_lim, mu_l, sd_l),
        ]:
            rec, _, _ = eval_policy_rollout(mode, mod, mu, sd, q0, c0, tip0, norm0, anchor_pool, test_trajs)
            rec['seed'] = sd_id
            seed_rows.append(rec)

        # Counterexample-driven 1-round fine-tuning (v1 Section 8 loop!) on val_trajs
        _, ce_X, ce_Y = eval_policy_rollout(
            'Limitator-Cert', m_lim, mu_l, sd_l, q0, c0, tip0, norm0, anchor_pool, val_trajs, collect_ce=True,
        )
        X_aug = np.concatenate([X_port_tr, np.stack(ce_X)], axis=0)
        Y_aug = np.concatenate([Y_ulim_tr, np.stack(ce_Y)], axis=0)
        m_lim_ce, mu_ce, sd_ce = fit_tiny_policy(X_aug, Y_aug, hid=32, epochs=280, seed=100 + sd_id)
        rec_ce, _, _ = eval_policy_rollout(
            'Limitator-Cert-CE', m_lim_ce, mu_ce, sd_ce, q0, c0, tip0, norm0, anchor_pool, test_trajs,
        )
        rec_ce['seed'] = sd_id
        seed_rows.append(rec_ce)

    write_csv('expA2_tiny_policy_seeds.csv', seed_rows)

    # Aggregate across all 3 seeds (18 test trajectory evaluations per method)
    agg_rows = []
    for mode in method_order:
        sub = [r for r in seed_rows if r['method'] == mode]
        tot_pass = sum(int(r['pass_trajs'].split('/')[0]) for r in sub)
        tot_eval = sum(int(r['pass_trajs'].split('/')[1]) for r in sub)
        rec = dict(
            method=mode,
            n_params=sub[0]['n_params'],
            seeds=len(sub),
            pass_trajs=f'{tot_pass}/{tot_eval}',
            pass_rate=round(tot_pass / tot_eval, 4),
            max_track_err=round(float(np.mean([r['max_track_err'] for r in sub])), 5),
            min_gap=round(float(np.min([r['min_gap'] for r in sub])), 5),
            max_budget_F=round(float(np.mean([r['max_budget_F'] for r in sub])), 4),
            budget_viol_pct=round(float(np.mean([r['budget_viol_pct'] for r in sub])), 2),
            coll_pct=round(float(np.mean([r['coll_pct'] for r in sub])), 2),
            ml_accept_pct=round(float(np.mean([r['ml_accept_pct'] for r in sub])), 1),
            ml_accept_std=round(float(np.std([r['ml_accept_pct'] for r in sub])), 1),
            full_fb_pct=round(float(np.mean([r['full_fb_pct'] for r in sub])), 2),
            mean_ms=round(float(np.mean([r['mean_ms'] for r in sub])), 4),
            p99_ms=round(float(np.mean([r['p99_ms'] for r in sub])), 4),
        )
        agg_rows.append(rec)
        print(
            f"[A2 3-seed] {mode:18s} (p={rec['n_params']:4d}): pass={rec['pass_trajs']:>5s} ({rec['pass_rate']*100:5.1f}%) | "
            f"track={rec['max_track_err']:.4f} gap={rec['min_gap']:.4f} maxF={rec['max_budget_F']:.3f} "
            f"viol={rec['budget_viol_pct']:4.1f}% coll={rec['coll_pct']:4.1f}% "
            f"ml_ok={rec['ml_accept_pct']:5.1f}%+-{rec['ml_accept_std']:3.1f}% full_fb={rec['full_fb_pct']:4.1f}% | "
            f"mean={rec['mean_ms']:.3f}ms p99={rec['p99_ms']:.3f}ms",
            flush=True,
        )

    write_csv('expA2_tiny_policy.csv', agg_rows)
    return agg_rows


if __name__ == '__main__':
    print('=== Small-Model Pilot Exp A1: Zero-Confound Passive mini-JEPA vs Active Limitator ===', flush=True)
    run_expA1()
    print('\n=== Small-Model Pilot Exp A2: Canonical Nullspace 4-Way Tiny Policy (64-DOF) ===', flush=True)
    run_expA2()
    print('\n[DONE] Exp A complete.', flush=True)
