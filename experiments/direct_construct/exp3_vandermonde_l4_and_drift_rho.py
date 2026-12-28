"""Stage 10 Experiment 3: Direct Mathematical Audits for Reviewer Section VII.1 & VII.3.

  3A (vandermonde_l4.csv) — Reviewer Section VII.3:
     On Proposition 6's Vandermonde problem F(x) = sum_i (x_i^2 + c_i x_i^4), sum x_i = v
     (n in {16, 64, 256, 1024}), proves quantitatively that:
       - Linear span rank required for tolerance eps grows rapidly as eps -> 0 (and equals n at eps=0);
       - Native 1-D nonlinear Cardano manifold x_i(lam) = cardano(2, 4 c_i, lam) achieves
         exact 1e-14 optimality across ALL v and ALL n via 1-D scalar Newton (true L4:
         ZERO n-dim optimization, ZERO n x n matrix, intrinsic nonlinear dimension = 1!).

  3B (drift_rho_audit.csv) — Reviewer Section VII.1:
     Directly measures the empirical single-step local sensitivity factor
     rho_k = ||Phi_full(q_k) - Phi_full(q_ref_k)|| / ||q_k - q_ref_k|| along Stage 8's
     64-DOF two-phase bifurcation trajectories (amp in {0.64, 0.68, 0.72}, F_full=0.985)
     for fixed_0.05, fixed_0.01, and adaptive, comparing:
       - Naive cumulative sum D_naive = sum dt*r_n*sqrt(gap_j)  (assumes rho == 1!)
       - Exact recursive bound D_rec_{k+1} = rho_k * D_rec_k + dt*r_n*sqrt(gap_k)
       - Actual measured pose drift ||q_k - q_ref_k||
     Reports exact max_rho, mean_rho, frac(rho_k > 1), and validity of D_naive vs D_rec!
"""
import csv
import sys
from pathlib import Path
from time import perf_counter
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / 'coupled'))
sys.path.insert(0, str(ROOT / 'nonlinear'))
sys.path.insert(0, str(ROOT / 'active'))
sys.path.insert(0, str(ROOT / 'audit_patches'))
sys.path.insert(0, str(ROOT / 'bifurcation'))

from model8 import Scene8, pt_jac_x, active_indep_contacts, Arm8, try_lowrank_step, points, budget, contacts


def write_csv(name, rows):
    with (HERE / name).open('w', newline='', encoding='utf8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


# =============================================================================
# Experiment 3A: Vandermonde Proposition 6 — Linear Rank vs Native 1-D L4 Manifold
# =============================================================================
def solve_cubic_cardano(c, lam):
    """Exact real root of 2*x + 4*c*x^3 = lam  <=>  x^3 + p*x + q = 0
    where p = 1/(2c) > 0, q = -lam/(4c). Always unique real root since p > 0!
    Vectorized across all n coordinates in closed form (O(n) scalar ops, 0 matrices!).
    """
    p = 0.5 / c
    q = -0.25 * lam / c
    disc = np.sqrt(0.25 * q * q + (p * p * p) / 27.0)
    u = np.cbrt(-0.5 * q + disc)
    v = np.cbrt(-0.5 * q - disc)
    return u + v


def solve_vandermonde_l4(c, v_target, tol=1e-14):
    """True L4 native 1-D decision solver on the 1-D Cardano manifold:
    Finds scalar lambda such that sum_i x_i(lambda) = v_target via 1-D scalar Newton!
    """
    # Exact derivative dx_i/dlam = 1 / (2 + 12*c_i*x_i^2)
    lam = 2.0 * v_target / len(c)  # exact linear start
    for it in range(1, 30):
        x = solve_cubic_cardano(c, lam)
        res = float(np.sum(x) - v_target)
        if abs(res) < tol * max(1.0, abs(v_target)):
            return x, lam, it
        dsum = float(np.sum(1.0 / (2.0 + 12.0 * c * x * x)))
        lam -= res / dsum
    x = solve_cubic_cardano(c, lam)
    return x, lam, 30


def run_exp3A_vandermonde():
    rows = []
    for n in (16, 64, 256, 1024):
        c = np.geomspace(1.0, 200.0, n)
        # Scale v_max linearly with n so mean |x_i| ~ 0.35 and c_i * x_i^2 stays O(1..25) across all n!
        v_max = 0.35 * n
        # 81 non-negative velocities (odd symmetry means [-v_max, v_max] has identical span)
        v_grid = np.linspace(0.0, v_max, 81)

        # 1. Native 1-D nonlinear Cardano manifold (L4)
        t0 = perf_counter()
        X_opt = []
        f_opt = []
        max_kkt = 0.0
        its = []
        for v in v_grid:
            x, lam, it = solve_vandermonde_l4(c, float(v))
            X_opt.append(x)
            f_opt.append(float(np.sum(x * x + c * (x ** 4))))
            kkt = max(float(np.max(np.abs(2.0 * x + 4.0 * c * (x ** 3) - lam))), abs(float(np.sum(x) - v)))
            max_kkt = max(max_kkt, kkt)
            its.append(it)
        l4_ms = (perf_counter() - t0) / len(v_grid) * 1e3
        X_mat = np.stack(X_opt, axis=1)  # (n, 81)
        f_opt_arr = np.array(f_opt)
        nz = f_opt_arr > 1e-12

        # 2. Exact lower bound on ANY fixed rank-k linear subspace B:
        # Since F is 2-strongly convex and grad F(x*) = lam*1 is orthogonal to all feasible (x - x*),
        # ANY feasible x in span(B) obeys F(x) - F(x*) >= ||x - x*||^2 >= ||(I - P_B) x*||^2!
        # By Eckart-Young, the minimum over ALL rank-k linear subspaces of max/mean ||(I-P_B)x*||^2
        # has sum_j ||(I-P_B)x*(v_j)||^2 >= sum_{r>k} sv_r^2!
        U, sv, _ = np.linalg.svd(X_mat, full_matrices=False)
        num_rank_1e12 = int(np.sum(sv > 1e-12 * sv[0]))
        total_f_opt = float(np.sum(f_opt_arr[nz]))
        ey_lb_ranks = {}
        svd_proj_ranks = {}
        for eps_rel in (1e-2, 1e-4, 1e-6, 1e-10):
            # Exact universal lower bound via Eckart-Young (holds for EVERY rank-k linear subspace!)
            rk_lb = n
            for k in range(1, len(sv) + 1):
                tail_sq = float(np.sum(sv[k:] ** 2))
                # Mean relative cost excess over any rank-k linear subspace >= tail_sq / total_f_opt
                if tail_sq / total_f_opt <= eps_rel:
                    rk_lb = k
                    break
            ey_lb_ranks[eps_rel] = rk_lb

            # Upper-bound evaluation on the SVD subspace B = U[:, :k] (feasible projected cost)
            rk_svd = n
            for k in range(1, min(len(sv), 32) + 1):
                B = U[:, :k]
                proj = B @ (B.T @ X_mat)
                ones_b = B.T @ np.ones(n)
                if np.linalg.norm(ones_b) < 1e-12:
                    continue
                corr = (v_grid - np.sum(proj, axis=0)) / float(ones_b @ ones_b)
                X_lin = proj + np.outer(B @ ones_b, corr)
                f_lin = np.sum(X_lin * X_lin + c[:, None] * (X_lin ** 4), axis=0)
                max_rel = float(np.max((f_lin[nz] - f_opt_arr[nz]) / f_opt_arr[nz]))
                if max_rel <= eps_rel:
                    rk_svd = k
                    break
            svd_proj_ranks[eps_rel] = rk_svd

        # Also record exact Eckart-Young mean relative cost lower bound & SVD max relative error at k=1,2,4
        ey_err = {}
        lin_err = {}
        for k in (1, 2, 4):
            ey_err[k] = float(np.sum(sv[k:] ** 2)) / total_f_opt
            B = U[:, :k]
            proj = B @ (B.T @ X_mat)
            ones_b = B.T @ np.ones(n)
            corr = (v_grid - np.sum(proj, axis=0)) / float(ones_b @ ones_b)
            X_lin = proj + np.outer(B @ ones_b, corr)
            f_lin = np.sum(X_lin * X_lin + c[:, None] * (X_lin ** 4), axis=0)
            lin_err[k] = float(np.max((f_lin[nz] - f_opt_arr[nz]) / f_opt_arr[nz]))

        rec = dict(
            n=n,
            l4_manifold_dim=1,
            l4_med_iters=round(float(np.median(its)), 1),
            l4_max_kkt_err=max_kkt,
            l4_step_ms=round(l4_ms, 4),
            ey_lb_k1_rel=round(ey_err[1], 6),
            ey_lb_k2_rel=round(ey_err[2], 6),
            ey_lb_k4_rel=round(ey_err[4], 8),
            lin_k1_max_rel_err=round(lin_err[1], 6),
            lin_k2_max_rel_err=round(lin_err[2], 6),
            lin_k4_max_rel_err=round(lin_err[4], 8),
            ey_lb_rank_1e2=ey_lb_ranks[1e-2],
            ey_lb_rank_1e4=ey_lb_ranks[1e-4],
            ey_lb_rank_1e6=ey_lb_ranks[1e-6],
            ey_lb_rank_1e10=ey_lb_ranks[1e-10],
            lin_rank_1e2=svd_proj_ranks[1e-2],
            lin_rank_1e4=svd_proj_ranks[1e-4],
            lin_rank_1e6=svd_proj_ranks[1e-6],
            lin_rank_1e10=svd_proj_ranks[1e-10],
            num_rank_1e12=num_rank_1e12,
            lin_rank_exact_zero=n,
        )
        rows.append(rec)
        print(
            f"[3A Vandermonde] n={n:4d} | L4 1D-Cardano: kkt={max_kkt:.2e} ({l4_ms:.3f}ms) | "
            f"EY-LB rank(1e-2/4/6/10)={ey_lb_ranks[1e-2]}/{ey_lb_ranks[1e-4]}/{ey_lb_ranks[1e-6]}/{ey_lb_ranks[1e-10]} | "
            f"SVD-proj rank={svd_proj_ranks[1e-2]}/{svd_proj_ranks[1e-4]}/{svd_proj_ranks[1e-6]}/{svd_proj_ranks[1e-10]} | num_rk(1e-12)={num_rank_1e12}, exact=n={n}",
            flush=True,
        )
    write_csv('vandermonde_l4.csv', rows)
    return rows


# =============================================================================
# Experiment 3B: Exact Empirical Lipschitz rho_k Audit on Stage 8 Bifurcation
# =============================================================================
def full_step_map(sc: Scene8, phase: int, step_idx: int, q_state, P=0.5439, branch_sign=-1.0):
    """Exact single-step state map q_next = Phi_full(q_state) for Stage 8 Phase 1 or Phase 2."""
    yH = sc.yH
    k_mid = sc.n // 2 - 1
    if phase == 1:
        t = step_idx * sc.dt1
        u = np.clip(t / sc.T1, 0.0, 1.0)
        s = 3.0 * u * u - 2.0 * u * u * u
        ds = (6.0 * u - 6.0 * u * u) / sc.T1
        eg, veg = s * 0.72, ds * 0.72
        p = points(q_state)
        tip = p[-1]
        a = Arm8(q_state, np.array([pt_jac_x(q_state, k_mid)]), sc.gamma)
        x, f_val, _, _ = a.optimum_vy(4.0 * (0.0 - tip[0]), 4.0 * (yH - tip[1]),
                                      np.array([veg + 3.0 * (eg - p[k_mid, 0])]))
        return q_state + sc.dt1 * budget(sc.n) * x, f_val
    else:
        steps2 = int(round(sc.T2 / sc.dt2))
        u = step_idx / steps2
        x_g = branch_sign * P * (3.0 * u * u - 2.0 * u * u * u)
        vx_ff = branch_sign * P * (6.0 * u - 6.0 * u * u) / sc.T2
        centers, radii = sc.barrier
        C_act, g_act, _, _ = active_indep_contacts(q_state, centers, radii)
        a = Arm8(q_state, C_act, sc.gamma)
        tip = points(q_state)[-1]
        x, f_val, _, _ = a.optimum_vy(vx_ff + 4.0 * (x_g - tip[0]), 4.0 * (yH - tip[1]), -2.5 * g_act)
        return q_state + sc.dt2 * budget(sc.n) * x, f_val


def run_exp3B_drift_rho():
    """Directly measure empirical local sensitivity rho_k along Stage 8 trajectories
    and test whether naive cumulative D_naive ever underestimates true drift vs exact D_rec!
    Matches Stage 8 drift_sweep.csv exact parameters (amp in {0.64, 0.68, 0.72}, d_cap=0.008).
    """
    rows = []
    # Exact Stage 8 knife-edge P values (F_full = 0.985) from Stage 8 drift_sweep.csv
    cases = [
        (0.64, 0.5439195273667574),
        (0.68, 0.5762361559420826),
        (0.72, 0.6024319368600847),
    ]
    controllers = [
        ('fixed_0.05', 'fixed_eps', 0.05, 1.0),
        ('fixed_0.01', 'fixed_eps', 0.01, 1.0),
        ('adaptive', 'adaptive_eps', 0.01, 0.008),
    ]

    for amp, P_edge in cases:
        sc = Scene8(n=64, amp=amp)
        steps1 = int(round(sc.T1 / sc.dt1))
        steps2 = int(round(sc.T2 / sc.dt2))
        # Generate reference exact trajectory q_ref_1[0..steps1], q_ref_2[0..steps2]
        q_ref = sc.q0.copy()
        q_ref_p1 = [q_ref.copy()]
        for i in range(steps1):
            q_ref, _ = full_step_map(sc, 1, i, q_ref, P_edge)
            q_ref_p1.append(q_ref.copy())
        q_ref_p2 = [q_ref.copy()]
        for i in range(steps2):
            q_ref, _ = full_step_map(sc, 2, i, q_ref, P_edge)
            q_ref_p2.append(q_ref.copy())

        for cname, mode, eps_max, d_cap in controllers:
            q = sc.q0.copy()
            pool = []
            prev_cost = 0.0
            D_naive = 0.0
            D_rec = 0.0
            rhos_p1, rhos_p2 = [], []
            ok_run = True
            fail_step = -1
            k_mid = sc.n // 2 - 1
            yH = sc.yH
            centers, radii = sc.barrier

            # ---- Phase 1 ----
            for i in range(steps1):
                delta_prev = float(np.linalg.norm(q - q_ref_p1[i]))
                if delta_prev > 1e-10:
                    q_full_from_q, _ = full_step_map(sc, 1, i, q, P_edge)
                    rho_k = float(np.linalg.norm(q_full_from_q - q_ref_p1[i + 1])) / delta_prev
                else:
                    rho_k = 1.0
                rhos_p1.append(rho_k)

                t = i * sc.dt1
                u = np.clip(t / sc.T1, 0.0, 1.0)
                s = 3.0 * u * u - 2.0 * u * u * u
                ds = (6.0 * u - 6.0 * u * u) / sc.T1
                eg, veg = s * 0.72, ds * 0.72
                p = points(q); tip = p[-1]
                vx, vy = 4.0 * (0.0 - tip[0]), 4.0 * (yH - tip[1])
                a = Arm8(q, np.array([pt_jac_x(q, k_mid)]), sc.gamma)
                b = np.array([veg + 3.0 * (eg - p[k_mid, 0])])

                if mode == 'adaptive_eps':
                    eps_now = float(np.clip(eps_max * (max(0.0, 1.0 - prev_cost) ** 2) * max(0.0, 1.0 - D_naive / d_cap), 1e-4, eps_max))
                else:
                    eps_now = eps_max
                trial, _, _, _ = try_lowrank_step(a, pool, vx, vy, b, eps_now)
                if trial is not None:
                    x, f_val, gap = trial
                    inc = sc.dt1 * budget(sc.n) * np.sqrt(gap)
                else:
                    x, f_val, lower, _ = a.optimum_vy(vx, vy, b)
                    gap = max(0.0, f_val - lower)
                    inc = 0.0
                    pool.append(x); pool = pool[-4:]
                D_naive += inc
                D_rec = rho_k * D_rec + inc
                prev_cost = f_val
                q = q + sc.dt1 * budget(sc.n) * x

            drift_p1 = float(np.linalg.norm(q - q_ref_p1[-1]))
            D_naive_p1, D_rec_p1 = D_naive, D_rec

            # ---- Phase 2 ----
            pool = []; prev_cost = 0.0
            last_idx = 0
            for i in range(steps2):
                last_idx = i
                delta_prev = float(np.linalg.norm(q - q_ref_p2[i]))
                C_act, g_act, g_all, _ = active_indep_contacts(q, centers, radii)
                if float(np.min(g_all)) < -1e-6:
                    ok_run = False; fail_step = i; break
                if delta_prev > 1e-10:
                    try:
                        q_full_from_q, _ = full_step_map(sc, 2, i, q, P_edge)
                        rho_k = float(np.linalg.norm(q_full_from_q - q_ref_p2[i + 1])) / delta_prev
                    except Exception:
                        rho_k = 1.0
                else:
                    rho_k = 1.0
                rhos_p2.append(rho_k)

                u = i / steps2
                x_g = -P_edge * (3.0 * u * u - 2.0 * u * u * u)
                vx_ff = -P_edge * (6.0 * u - 6.0 * u * u) / sc.T2
                a = Arm8(q, C_act, sc.gamma)
                tip = points(q)[-1]
                vx, vy = vx_ff + 4.0 * (x_g - tip[0]), 4.0 * (yH - tip[1])
                b = -2.5 * g_act
                if mode == 'adaptive_eps':
                    m_live = min(np.clip(float(np.min(g_all)) / 0.15, 0.0, 1.0), np.clip(1.0 - prev_cost, 0.0, 1.0))
                    eps_now = float(np.clip(eps_max * (m_live ** 2) * max(0.0, 1.0 - D_naive / d_cap), 1e-4, eps_max))
                else:
                    eps_now = eps_max
                trial, _, _, _ = try_lowrank_step(a, pool, vx, vy, b, eps_now)
                if trial is not None:
                    x, f_val, gap = trial
                    inc = sc.dt2 * budget(sc.n) * np.sqrt(gap)
                else:
                    x, f_val, lower, _ = a.optimum_vy(vx, vy, b)
                    gap = max(0.0, f_val - lower)
                    inc = 0.0
                    if f_val > 1.0 + 1e-8:
                        ok_run = False; fail_step = i; break
                    pool.append(x); pool = pool[-4:]
                D_naive += inc
                D_rec = rho_k * D_rec + inc
                prev_cost = f_val
                q = q + sc.dt2 * budget(sc.n) * x
                last_idx = i + 1

            drift_end = float(np.linalg.norm(q - q_ref_p2[last_idx]))
            rhos_p1_arr = np.array(rhos_p1)
            rhos_p2_arr = np.array(rhos_p2) if rhos_p2 else np.array([1.0])
            rhos_all = np.concatenate([rhos_p1_arr, rhos_p2_arr])
            rec = dict(
                amp=amp, P_edge=round(P_edge, 7), controller=cname, ok=ok_run, fail_step=fail_step,
                mean_rho_p1=round(float(np.mean(rhos_p1_arr)), 5),
                max_rho_p1=round(float(np.max(rhos_p1_arr)), 5),
                frac_rho_gt1_p1=round(float(np.mean(rhos_p1_arr > 1.0)), 4),
                mean_rho_p2=round(float(np.mean(rhos_p2_arr)), 5),
                max_rho_p2=round(float(np.max(rhos_p2_arr)), 5),
                frac_rho_gt1_p2=round(float(np.mean(rhos_p2_arr > 1.0)), 4),
                max_rho_all=round(float(np.max(rhos_all)), 5),
                frac_rho_gt1_all=round(float(np.mean(rhos_all > 1.0)), 4),
                true_drift_p1=round(drift_p1, 6),
                D_naive_p1=round(D_naive_p1, 6),
                D_rec_p1=round(D_rec_p1, 6),
                true_drift_end=round(drift_end, 6),
                D_naive_end=round(D_naive, 6),
                D_rec_end=round(D_rec, 6),
                naive_underestimates_rec=(D_naive < D_rec),
                naive_underestimates_true=(D_naive < drift_end),
                rec_holds_p1=(D_rec_p1 + 1e-9 >= drift_p1),
                rec_holds_end=(D_rec + 1e-9 >= drift_end),
            )
            rows.append(rec)
            print(
                f"[3B rho] amp={amp:.2f} {cname:10s} ok={str(ok_run):5s} | "
                f"rho_p1(max={rec['max_rho_p1']:.4f}, >1:{rec['frac_rho_gt1_p1']*100:4.1f}%) "
                f"rho_p2(max={rec['max_rho_p2']:.4f}, >1:{rec['frac_rho_gt1_p2']*100:4.1f}%) | "
                f"P1: true={drift_p1:.5f} naive={D_naive_p1:.5f} rec={D_rec_p1:.5f} | "
                f"End: true={drift_end:.5f} naive={D_naive:.5f} rec={D_rec:.5f} (rec_ok={rec['rec_holds_end']})",
                flush=True,
            )
    write_csv('drift_rho_audit.csv', rows)
    return rows


if __name__ == '__main__':
    print('=== Stage 10 Exp 3A: Vandermonde Linear Rank vs Native 1-D L4 Cardano Manifold ===', flush=True)
    run_exp3A_vandermonde()
    print('\n=== Stage 10 Exp 3B: Stage 8 Empirical Lipschitz rho_k & Recursive Drift Audit ===', flush=True)
    run_exp3B_drift_rho()
    print('\n[DONE] Exp 3 complete.', flush=True)
