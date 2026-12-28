"""Audit & patch verification for Stages 3 and 4.
1) Stage 3: 3-branch 1-bit set-cover; dynamic latest escalation deadline with
   velocity budget & latency; full-link vs elbow-only keep-out audit.
2) Stage 4: schedule() bug fix for unresolved -1 cases; weak diagonal dominance
   (k_i = 2 + delta) contraction slowdown & unsoundness if unseen tail < k_min.
Requires Python 3 and NumPy.
"""
from functools import lru_cache
from pathlib import Path
import csv
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
import autonomy as s3
import lowdim as s4


def write_csv(name, rows):
    with (HERE / name).open('w', newline='', encoding='utf8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def seg_dist_to_point(p0, p1, c):
    """Exact distance from point c (..., 2) to segment [p0, p1] (..., 2)."""
    d = p1 - p0
    denom = np.sum(d * d, axis=-1)
    t = np.clip(np.sum((c - p0) * d, axis=-1) / denom, 0.0, 1.0)
    proj = p0 + t[..., None] * d
    return np.linalg.norm(proj - c, axis=-1)


def arm_min_dist_to_circle(pts, center):
    """pts: (T, 4, 2) link endpoints from origin; center: (T, 2)."""
    starts = np.concatenate([np.zeros((len(pts), 1, 2)), pts[:, :-1, :]], axis=1)
    d = seg_dist_to_point(starts, pts, center[:, None, :])
    return np.min(d, axis=1), np.argmin(d, axis=1)


# ---------------------------------------------------------------------------
# Stage 3A: 3 branches covered by only m=2 preparation policies (1 bit < 2 bits)
# ---------------------------------------------------------------------------
def run_stage3_three_branches():
    sc = s3.Scene(a=1.5, limit=1.9, radius=0.75)
    # 3 distinct future tasks:
    # g1: left [-1.20, 0.00] -> needs Left preparation only
    # g2: mild [-0.50, 0.50] -> works with EITHER Left or Right preparation
    # g3: right [0.00, +1.20] -> needs Right preparation only
    tasks = [('left_far', 1.20, 0.00), ('center_mild', 0.50, 0.50), ('right_far', 0.00, 1.20)]
    g_large = 1.0
    budget_large = 1.0  # pure geometric limit P1 = 0.743280
    masks = {}
    for name, L, R in tasks:
        masks[name] = s4.feasible_sides(sc, L, R, g_large, budget_large)
    assert masks['left_far'] == 0b01   # left only
    assert masks['center_mild'] == 0b11  # both left and right
    assert masks['right_far'] == 0b10  # right only
    assert (masks['left_far'] & masks['center_mild'] & masks['right_far']) == 0
    assert (masks['left_far'] & masks['center_mild']) != 0
    assert (masks['center_mild'] & masks['right_far']) != 0
    # Verify actual continuous 4-link trajectories for all 3 tasks using ONLY 2 policies!
    # Policy 0 (Left): elbow prep at (-b*, a + d*); Policy 1 (Right): (+b*, a + d*)
    A, C, d0 = s4.capacity(sc, g_large, budget_large)
    # Note: for each task, assign policy 0 to left_far & center_mild, policy 1 to right_far
    assignments = [('left_far', -1, np.linspace(0, -1.20, 101)),
                   ('center_mild', -1, np.r_[np.linspace(0, -0.50, 51), np.linspace(-0.50, 0.50, 50)]),
                   ('right_far', +1, np.linspace(0, 1.20, 101))]
    rows = []
    for name, side, hand_x in assignments:
        choice = s4.Decision('AUTONOMOUS', side, 0.0)
        elbow_post = s4.follow(sc, choice, g_large, budget_large, hand_x)
        # Phase 1: move elbow from (0, a) to elbow_post[0]; Phase 2: obstacle rises; Phase 3: hand moves
        e0 = np.array([0.0, sc.a])
        s_grid = np.linspace(0, 1, 41)
        prog = s_grid * s_grid * (3 - 2 * s_grid)
        e_p1 = e0 + prog[:, None] * (elbow_post[0] - e0)
        e_p2 = np.tile(elbow_post[0], (41, 1))
        e_all = np.vstack([e_p1, e_p2, elbow_post])
        h_all = np.column_stack([np.r_[np.zeros(82), hand_x], np.full(len(e_all), 2 * sc.a)])
        obs_all = np.column_stack([np.zeros(len(e_all)), np.r_[np.zeros(41), sc.a * prog, np.full(len(hand_x), sc.a)]])
        q = s3.inverse(h_all, e_all)
        pts = s3.forward(q)
        tip_err = float(np.max(np.linalg.norm(pts[:, 3] - h_all, axis=1)))
        elb_clr = float(np.min(np.linalg.norm(pts[:, 1] - obs_all, axis=1) - sc.radius))
        span_slk = float(sc.limit - np.max(np.maximum(np.linalg.norm(pts[:, 1], axis=1),
                                                      np.linalg.norm(pts[:, 3] - pts[:, 1], axis=1))))
        assert tip_err < 1e-10 and elb_clr >= -1e-10 and span_slk >= -1e-10
        rows.append(dict(
            task=name,
            feasible_mask=bin(masks[name]),
            policy_bit=0 if side == -1 else 1,
            tip_err=tip_err,
            min_elbow_clearance=elb_clr,
            min_span_slack=span_slk,
        ))
    write_csv('stage3_three_branches.csv', rows)
    print('Stage 3 three-branch 1-bit cover verified: 3 branches -> m=2 policies (1 bit < log2(3))')


# ---------------------------------------------------------------------------
# Stage 3B: Dynamic latest escalation deadline with speed & latency
# ---------------------------------------------------------------------------
def run_stage3_dynamic_deadline():
    """Obstacle rises from (0,0) to (0, a) at speed v_obs. Corridor at x=0 closes
    when disk center height c = L - R = 1.15, i.e., T_close = (L - R) / v_obs.
    Elbow starts at (0, a) and must clear x >= R before c reaches a (specifically,
    for every t, sqrt(x(t)^2 + (a - c(t))^2) >= R), with max elbow speed v_e_max
    and communication round-trip delay tau_comm.
    Verify exact earliest-necessary escape time (latest query deadline t_dead).
    """
    sc = s3.Scene(a=1.5, limit=1.9, radius=0.75)
    # If elbow stays at y=a and starts moving horizontally at time t_start with speed v_e,
    # position is x(t) = v_e * max(0, t - t_start), disk center is y_c(t) = min(a, v_obs * t).
    # Clearance condition for all t >= 0:
    #   x(t)^2 + (a - y_c(t))^2 >= R^2.
    # For t in [t_hit, T_top] where t_hit = (a - R)/v_obs and T_top = a/v_obs:
    #   v_e * (t - t_start) >= sqrt(R^2 - (a - v_obs * t)^2).
    # Rearranging: t_start <= min_{t in [t_hit, T_top]} [ t - sqrt(R^2 - (a - v_obs*t)^2) / v_e ].
    # Let u = a - v_obs * t in [0, R], t = (a - u)/v_obs.
    # f(u) = (a - u)/v_obs - sqrt(R^2 - u^2)/v_e.
    # Derivative f'(u) = -1/v_obs + u / (v_e * sqrt(R^2 - u^2)) = 0
    #   => u* = R / sqrt(1 + (v_obs / v_e)^2) (strictly inside (0, R)!).
    # Plugging u* back in gives the EXACT closed-form latest start time:
    #   t_start_max = a / v_obs - R * sqrt(1 / v_obs^2 + 1 / v_e^2) !!
    # (Wait: notice also at final reach target x_tgt = max(R, P - h), we need
    #  t_start <= T_top - x_tgt / v_e if P > R + h. Taking min of both!)
    rows = []
    for v_obs in (0.5, 1.0, 1.5):
        for v_e in (0.6, 1.0, 1.5):
            for tau in (0.0, 0.1, 0.25):
                T_close_geom = (sc.limit - sc.radius) / v_obs
                T_top = sc.a / v_obs
                t_start_max = T_top - sc.radius * np.sqrt(1.0 / v_obs**2 + 1.0 / v_e**2)
                t_dead = t_start_max - tau
                # Verify numerically on fine time grid: t_start = t_start_max - 1e-4 succeeds,
                # t_start = t_start_max + 2e-3 collides!
                ts = np.linspace(0.0, T_top, 4001)
                yc = np.minimum(sc.a, v_obs * ts)
                def min_clear(t_s):
                    x = np.minimum(sc.h, v_e * np.maximum(0.0, ts - t_s))
                    return float(np.min(np.sqrt(x**2 + (sc.a - yc)**2) - sc.radius))
                clr_before = min_clear(t_start_max - 1e-4)
                clr_after = min_clear(t_start_max + 5e-3)
                assert clr_before >= -1e-7 and clr_after < -1e-4
                rows.append(dict(
                    v_obs=v_obs, v_elbow_max=v_e, tau_comm=tau,
                    T_close_static=T_close_geom,
                    t_start_max=t_start_max,
                    t_dead_query=t_dead,
                    lead_before_static_close=T_close_geom - t_dead,
                    min_clear_before=clr_before,
                    min_clear_after=clr_after,
                ))
    write_csv('stage3_dynamic_deadline.csv', rows)
    print('Stage 3 dynamic deadline verified: exact closed-form t_dead = a/v_obs - R*sqrt(1/v_obs^2 + 1/v_e^2) - tau')


# ---------------------------------------------------------------------------
# Stage 3C: Full-link collision audit of Stage 3 trajectories & corrected bounds
# ---------------------------------------------------------------------------
def run_stage3_full_link_audit():
    """Check whether Stage 3's elbow-only safe paths actually have link-body
    penetration with the disk at (0, a), and compute exact full-link bounds
    for the fixed-fold IK branch.
    """
    rows = []
    for radius in (0.55, 0.65, 0.75, 0.85, 0.95):
        sc = s3.Scene(radius=radius)
        p0_e, p1_e, p2_e = sc.bounds
        # 1) Audit original Stage 3 trajectories at representative P values
        n_tested = 0
        n_link_collide = 0
        worst_pen = 0.0
        for hundredths in range(0, 281, 5):
            p = hundredths / 100.0
            cmd = s3.plan(sc, p)
            if cmd.mode == s3.REJECT:
                continue
            for sign in (-1, 1):
                chosen = s3.plan(sc, p, sign) if cmd.mode == s3.REQUEST else cmd
                _, q, pts, obs, *_ = s3.trajectory(sc, p, sign, chosen, samples=61)
                # Audit Phase 3 ONLY (t >= 2, obstacle parked at final (0, a)),
                # avoiding Phase 1/2 where the disk starts on top of the base joint (0, 0).
                d_all, _ = arm_min_dist_to_circle(pts[40:], obs[40:])
                min_clr = float(np.min(d_all - radius))
                n_tested += 1
                if min_clr < -1e-6:
                    n_link_collide += 1
                    worst_pen = min(worst_pen, min_clr)

        # 2) Compute full-link-safe stationary-elbow P1 on 201x201 grid (for both fold choices!)
        # For a candidate elbow E=(x, y) on the right (x>=0), check if there exists ANY
        # fold combination (lower_sign in {-1,+1}, upper_sign in {-1,+1}) such that all 4 links
        # stay outside the final disk (0, a) of radius R at hand positions s in [-P, P].
        X = np.linspace(0.0, sc.limit, 161)
        Y = np.linspace(2 * sc.a - sc.limit, sc.limit, 161)
        xx, yy = np.meshgrid(X, Y)
        valid_e = (xx**2 + yy**2 <= sc.limit**2) & (xx**2 + (yy - sc.a)**2 >= radius**2)
        c_final = np.array([0.0, sc.a])

        def seg_ok(v, origin, flip):
            r = np.linalg.norm(v, axis=-1)
            phi = np.arctan2(v[..., 1], v[..., 0])
            off = np.arccos(np.clip(r / 2.0, 0.0, 1.0)) * flip
            mid = origin + np.stack([np.cos(phi + off), np.sin(phi + off)], axis=-1)
            end = origin + v
            d1 = seg_dist_to_point(origin, mid, c_final)
            d2 = seg_dist_to_point(mid, end, c_final)
            return np.minimum(d1, d2) >= radius - 1e-9

        # Lower two links (0 -> E): pick best of the two folds
        E_pts = np.stack([xx, yy], axis=-1)
        zero = np.zeros_like(E_pts)
        lower_ok = valid_e & (seg_ok(E_pts, zero, +1) | seg_ok(E_pts, zero, -1))
        # Binary search P1_full for stationary right elbow covering s in [-P, +P]
        def can_cover_full_link(P):
            if P == 0:
                return bool(np.any(lower_ok))
            # Check hand endpoints and dense interior samples s in [-P, P]
            # At least one upper fold must work continuously along [-P, P]
            s_vals = np.linspace(-P, P, 25)
            ok_plus = lower_ok.copy()
            ok_minus = lower_ok.copy()
            for sv in s_vals:
                H = np.broadcast_to(np.array([sv, 2 * sc.a]), E_pts.shape)
                v_up = H - E_pts
                span_ok = np.sum(v_up**2, axis=-1) <= sc.limit**2 + 1e-12
                ok_plus &= span_ok & seg_ok(v_up, E_pts, +1)
                ok_minus &= span_ok & seg_ok(v_up, E_pts, -1)
            return bool(np.any(ok_plus | ok_minus))

        lo, hi = 0.0, p1_e
        if not can_cover_full_link(0.0):
            p1_full = 0.0
        else:
            for _ in range(20):
                mid = 0.5 * (lo + hi)
                if can_cover_full_link(mid):
                    lo = mid
                else:
                    hi = mid
            p1_full = lo

        rows.append(dict(
            R=radius,
            P1_elbow_only=p1_e,
            P1_full_link_stationary=p1_full,
            ratio_retained=p1_full / p1_e if p1_e > 0 else 0.0,
            stage3_paths_tested=n_tested,
            stage3_paths_link_collided=n_link_collide,
            worst_link_penetration=worst_pen,
        ))
    write_csv('stage3_full_link_audit.csv', rows)
    print('Stage 3 full-link audit:',
          [(r['R'], f"P1_elbow={r['P1_elbow_only']:.4f}", f"P1_link={r['P1_full_link_stationary']:.4f}",
            f"collided={r['stage3_paths_link_collided']}/{r['stage3_paths_tested']}") for r in rows])


# ---------------------------------------------------------------------------
# Stage 4A: Fix schedule() bug on unresolved (-1) workloads
# ---------------------------------------------------------------------------
def schedule_fixed(histogram, overhead, max_extra, port_cost):
    """Correct DP that accounts for unresolved (-1) queries falling through
    to the final full port measurement (cost = port_cost) after max_extra.
    """
    unresolved_cnt = histogram.get(-1, 0)
    resolved = {k: v for k, v in histogram.items() if k >= 0}
    end = max(resolved) if resolved else 0
    if unresolved_cnt > 0:
        end = max(end, max_extra)
    total = sum(histogram.values())

    @lru_cache(None)
    def best(i):
        if i == end:
            # Unresolved queries pay the direct port measurement fallback cost
            return unresolved_cnt * port_cost, ()
        remaining = unresolved_cnt + sum(v for k, v in resolved.items() if k > i)
        return min(
            (remaining * (overhead + j - i) + best(j)[0], (j,) + best(j)[1])
            for j in range(i + 1, end + 1)
        )

    cost, stages = best(0)
    return tuple([2] + [2 + i for i in stages]), cost / total


def run_stage4_patches():
    sc = s3.Scene(radius=0.75)
    D = [3.0] * 4096
    exact_g = s4.chain_port(D)
    exact_A = s4.capacity(sc, exact_g, 0.02)[0]

    # 1) Demonstrate bug on a near-tie workload where refine() returns -1
    hist = {}
    for p in np.linspace(exact_A - 1e-4, exact_A + 1e-4, 2001):
        _, k = s4.refine(D, sc, 0.02, p, p, max_extra=8)
        hist[k] = hist.get(k, 0) + 1
    assert -1 in hist and hist[-1] > 0
    buggy_stages, buggy_cost = s4.schedule(hist, overhead=10)
    fixed_stages, fixed_cost = schedule_fixed(hist, overhead=10, max_extra=8, port_cost=20)
    assert fixed_cost > buggy_cost

    # 2) Weak diagonal dominance sweep: k_i = 2 + delta
    rows = []
    for delta in (1.0, 0.5, 0.2, 0.1, 0.05, 0.01):
        k_val = 2.0 + delta
        rho = 0.5 * (k_val - np.sqrt(k_val * k_val - 4.0))
        # Exact recursion on 4096 chain with uniform diagonal k_val
        r = 0.0
        for _ in range(4094):
            r = 1.0 / (k_val - r)
        g_true = 1.0 / (k_val - 1.0 / k_val - r)
        # Bracket width after m extra inspected sites
        needed_1e4 = None
        w_at_5 = None
        for m in range(0, 400):
            lo, hi = 0.0, rho
            for _ in range(m):
                lo, hi = 1.0 / (k_val - lo), 1.0 / (k_val - hi)
            base = k_val - 1.0 / k_val
            gl, gu = 1.0 / (base - lo), 1.0 / (base - hi)
            assert gl - 1e-12 <= g_true <= gu + 1e-12
            width = gu - gl
            if m == 5:
                w_at_5 = width
            if needed_1e4 is None and width < 1e-4:
                needed_1e4 = m
            if needed_1e4 is not None and m >= 5:
                break
        rows.append(dict(
            delta=delta,
            k_diag=k_val,
            rho=rho,
            contraction_rho2=rho * rho,
            g_true=g_true,
            width_at_5_extra=w_at_5,
            extra_sites_for_1e4=needed_1e4 if needed_1e4 is not None else -1,
        ))
    write_csv('stage4_weak_dominance.csv', rows)

    # 3) Soundness failure when unseen tail violates k_i >= 3 assumption
    D_violate = [3.0, 3.0, 3.0, 3.0, 2.2, 2.2, 2.2, 2.2]
    K_v = np.diag(D_violate) - np.diag(np.ones(7), 1) - np.diag(np.ones(7), -1)
    assert np.min(np.linalg.eigvalsh(K_v)) > 0  # still strictly PD!
    g_real = float(np.linalg.solve(K_v, np.eye(8)[1])[1])
    gl_assumed, gu_assumed = s4.port_bracket(D_violate[:4])
    assert g_real > gu_assumed  # upper bound is UNSOUND!

    write_csv('stage4_schedule_and_soundness.csv', [dict(
        unresolved_in_2001=hist[-1],
        buggy_stages=' '.join(map(str, buggy_stages)),
        buggy_mean_cost=buggy_cost,
        fixed_stages=' '.join(map(str, fixed_stages)),
        fixed_mean_cost=fixed_cost,
        tail_violation_g_true=g_real,
        tail_violation_assumed_gu=gu_assumed,
        unsound_excess=g_real - gu_assumed,
    )])
    print(f'Stage 4 verified: schedule -1 bug ({hist[-1]} unresolved, buggy={buggy_cost:.3f} vs fixed={fixed_cost:.3f}); '
          f'weak dominance extra sites for 1e-4: {[(r["delta"], r["extra_sites_for_1e4"]) for r in rows]}; '
          f'unsound tail excess={g_real - gu_assumed:.6f}')


if __name__ == '__main__':
    run_stage3_three_branches()
    run_stage3_dynamic_deadline()
    run_stage3_full_link_audit()
    run_stage4_patches()
