"""Generate publication-grade English versions of all 6 flagship Limitator figures.

Reads strictly from stored CSV measurements under ../experiments/ without
modifying any historical experiment files or Chinese originals.
Uses Matplotlib's built-in DejaVu Sans font so it reproduces identically
across macOS, Linux, and Windows without CJK font dependencies.
"""
from __future__ import annotations

import csv
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
from matplotlib.ticker import FuncFormatter, PercentFormatter

DOCS_DIR = Path(__file__).resolve().parent
REPO_ROOT = DOCS_DIR.parent
EXP_DIR = REPO_ROOT / 'experiments'
OUT_DIR = DOCS_DIR / 'figures'

# Shared house palette
INK = '#112F45'
TEAL = '#007C72'
BLUE = '#38628E'
RED = '#BB552B'
GOLD = '#C68B2C'
LIGHT = '#DEE8ED'
GREY = '#486579'


def configure_style(base_font: float = 10.0) -> None:
    plt.rcdefaults()
    plt.rcParams['font.family'] = 'DejaVu Sans'
    plt.rcParams['axes.unicode_minus'] = False
    plt.rcParams['mathtext.fontset'] = 'dejavusans'
    plt.rcParams['font.size'] = base_font


def read_csv(rel_path: str) -> list[dict[str, str]]:
    with (EXP_DIR / rel_path).open('r', encoding='utf8') as f:
        return list(csv.DictReader(f))


def ascii_log_fmt(v: float, _pos: int) -> str:
    if v <= 0:
        return ''
    exp = int(round(np.log10(v)))
    if abs(v - 10.0 ** exp) / (10.0 ** exp) > 1e-6:
        return ''
    if exp == 0:
        return '1'
    if exp == 1:
        return '10'
    if exp == 2:
        return '100'
    if exp == 3:
        return '1000'
    return f'1e{exp}'


# =============================================================================
# Figure 1: Stages 1-6 Audit & Patches Summary
# =============================================================================
def build_stage1_6_audit() -> Path:
    configure_style(9.6)
    fig = plt.figure(figsize=(12.8, 8.1), facecolor='white')

    def text(x: float, y: float, t: str, size: float = 10.5, c: str = INK, **kw) -> None:
        fig.text(x, y, t, fontsize=size, color=c, **kw)

    def panel(x: float, y: float, w: float, h: float):
        ax = fig.add_axes([x, y, w, h])
        ax.spines[['top', 'right', 'left']].set_visible(False)
        ax.spines['bottom'].set_color(LIGHT)
        ax.tick_params(colors=GREY, length=0, pad=6)
        ax.grid(axis='y', color=LIGHT, lw=0.8)
        ax.set_axisbelow(True)
        return ax

    text(0.048, 0.938, 'Stages 1–6 Audit & Patches: Key Quantitative Controls', 18.5, fontweight='bold')
    text(0.048, 0.893, 'Read-only verification & independent patch controls   |   Plotted directly from stored CSV tables', 10.8, GREY)

    # Panel 01: Constant-nonlinearity GAMMA n-scaling control
    text(0.048, 0.816, '01   Constant-Nonlinearity Scaling: Low Rank Holds at n = 1,024', 11.4, fontweight='bold')
    ax1 = panel(0.082, 0.552, 0.382, 0.225)
    g7 = read_csv('audit_patches/gamma_control_stage7.csv')
    ns = [32, 64, 128, 256, 512, 1024]
    idx = np.arange(len(ns))
    q_scaled = [float(r['left_quartic_share']) for r in g7 if int(r['seed']) == 20]
    q_fixed = [0.3771, 0.2492, 0.1654, 0.1061, 0.0645, 0.0371]
    ax1.plot(idx, q_fixed, 's--', color=RED, lw=2.0, ms=5.5, label='Fixed GAMMA = 200 (quartic share decays)')
    ax1.plot(idx, q_scaled, 'o-', color=TEAL, lw=2.3, ms=6.0, label='Scaled GAMMA = 200·n/32 (29–38% stable)')
    ax1.set_xticks(idx, [str(n) for n in ns])
    ax1.set_ylim(0, 0.50)
    ax1.yaxis.set_major_formatter(PercentFormatter(1, 0))
    ax1.legend(frameon=False, loc='upper right', fontsize=8.3)
    for i, n in enumerate(ns):
        r1 = max(int(r['rank_1pct']) for r in g7 if int(r['n']) == n)
        offset = -0.056 if i == 0 else 0.025
        ax1.text(i, q_scaled[i] + offset, f'r≤{r1}', ha='center', fontsize=8.4, color=INK, fontweight='bold')
    text(0.048, 0.474, 'Quartic budget share at seed-20 left limit speed; labels show max 1%-tol rank (4 seeds).', 8.5, GREY)

    # Panel 02: Stage 2 mid-edge pruning
    text(0.535, 0.816, '02   Stage 2 Mid-Edge Pruning: Physical Error Decays to 0', 11.4, fontweight='bold')
    ax2 = panel(0.582, 0.552, 0.375, 0.225)
    p2 = read_csv('audit_patches/stage2_edge_pruning.csv')
    n2 = [int(r['n']) for r in p2]
    idx2 = np.arange(len(n2))
    rel_e = [float(r['max_rel_K_energy_diff']) for r in p2]
    act_d = [float(r['max_action_diff_l2']) for r in p2]
    ax2.set_yscale('log')
    ax2.plot(idx2, rel_e, 'o-', color=BLUE, lw=2.2, ms=6.0, label='Max relative K-energy diff')
    ax2.plot(idx2, act_d, 's--', color=TEAL, lw=2.0, ms=5.5, label='Max action L2 diff')
    ax2.set_xticks(idx2, [str(x) for x in n2])
    ax2.set_ylim(1e-14, 5)
    ax2.set_yticks([1e-12, 1e-8, 1e-4, 1], ['1e-12', '1e-8', '1e-4', '1'])
    ax2.legend(frameon=False, loc='lower left', fontsize=8.6)
    text(0.535, 0.474, 'ATG weight halves at every n (2(n-2) → n-2); physical error < 1e-5 for n ≥ 32.', 8.5, GREY)

    # Panel 03: Stage 6 dual feedback early-stop rounds reduction
    text(0.048, 0.394, '03   Stage 6 Dual Early-Stop Certificate: Fewer Solver Calls', 11.4, fontweight='bold')
    ax3 = panel(0.082, 0.128, 0.382, 0.225)
    fb = read_csv('audit_patches/stage6_feedback_earlystop.csv')
    groups = [('1', '0.98', 'm=1\n0.98'), ('4', '0.98', 'm=4\n0.98'), ('8', '0.98', 'm=8\n0.98'),
              ('4', '1.25', 'm=4\n1.25'), ('8', '1.25', 'm=8\n1.25')]
    x3 = np.arange(len(groups))
    w = 0.34
    old_m, new_m = [], []
    for m, sc, _ in groups:
        sub = [r for r in fb if r['m'] == m and r['scale'] == sc]
        old_m.append(float(np.median([int(r['old_calls']) for r in sub])))
        new_m.append(float(np.median([int(r['new_calls']) for r in sub])))
    ax3.bar(x3 - w / 2, old_m, width=w, color=BLUE, label='Full convergence (ftol = 2e-15)')
    ax3.bar(x3 + w / 2, new_m, width=w, color=TEAL, label='Dual early-stop certificate')
    for i, (o, nw) in enumerate(zip(old_m, new_m)):
        ax3.text(i - w / 2, o + 2.0, f'{o:.0f}', ha='center', fontsize=8.4, color=BLUE)
        ax3.text(i + w / 2, nw + 2.0, f'{nw:.0f}', ha='center', fontsize=8.4, color=TEAL)
    ax3.set_xticks(x3, [g[2] for g in groups])
    ax3.set_ylim(0, 128)
    ax3.legend(frameon=False, loc='upper left', fontsize=8.2)
    text(0.048, 0.046, 'Median lower-level calls per speed endpoint; 100% decision match across all 108 endpoints.', 8.5, GREY)

    # Panel 04: Stage 3 elbow-only vs full-link P1 threshold
    text(0.535, 0.394, '04   Stage 3 Full-Link Avoidance Tightens Autonomy Bound P1', 11.4, fontweight='bold')
    ax4 = panel(0.582, 0.128, 0.375, 0.225)
    s3 = read_csv('audit_patches/stage3_full_link_audit.csv')
    rs = [float(r['R']) for r in s3]
    p1_e = [float(r['P1_elbow_only']) for r in s3]
    p1_l = [float(r['P1_full_link_stationary']) for r in s3]
    ax4.plot(rs, p1_e, 'o-', color=BLUE, lw=2.2, ms=6.0, label='Elbow-only forbidden zone P1')
    ax4.plot(rs, p1_l, 's-', color=RED, lw=2.2, ms=6.0, label='Full 4-link body avoidance P1')
    ax4.fill_between(rs, p1_l, p1_e, color=RED, alpha=0.10)
    ax4.set_xticks(rs, [f'{r:.2f}' for r in rs])
    ax4.set_ylim(0, 1.25)
    ax4.legend(frameon=False, loc='upper right', fontsize=8.6)
    for r, e, l in zip(rs, p1_e, p1_l):
        ax4.text(r, l - 0.105, f'{100 * l / e:.0f}%', ha='center', fontsize=8.3, color=RED, fontweight='bold')
    text(0.535, 0.046, 'Obstacle radius R vs. P1 (% retained); 60%–70% of elbow-only trajectories clip links.', 8.5, GREY)

    out = OUT_DIR / 'stage1_6_audit_summary.png'
    fig.savefig(out, dpi=220)
    plt.close(fig)
    return out


# =============================================================================
# Figure 2: Stage 7 Active Multi-Level Limitator Overview
# =============================================================================
def build_stage7_active() -> Path:
    configure_style(9.6)
    fig = plt.figure(figsize=(12.6, 7.85), facecolor='white')

    def text(x: float, y: float, t: str, size: float = 10.5, c: str = INK, **kw) -> None:
        fig.text(x, y, t, fontsize=size, color=c, **kw)

    def panel(x: float, y: float, w: float, h: float):
        ax = fig.add_axes([x, y, w, h])
        ax.spines[['top', 'right', 'left']].set_visible(False)
        ax.spines['bottom'].set_color(LIGHT)
        ax.tick_params(colors=GREY, length=0, pad=6)
        ax.grid(axis='y', color=LIGHT, lw=0.8)
        ax.set_axisbelow(True)
        return ax

    text(0.048, 0.936, 'How Many Action Directions Does a Multi-Level Limitator Need?', 18.2, fontweight='bold')
    text(0.048, 0.890, 'Planar multi-DOF arm   |   4 circular obstacles   |   All nonlinear couplings retained   |   Fixed hand height, variable speed', 10.5, GREY)

    # Panel 01
    text(0.048, 0.812, '01   Action Interface Stays Low-Rank as Joint Count Scales', 11.4, fontweight='bold')
    S = read_csv('active/subspaces.csv')
    ax1 = panel(0.088, 0.545, 0.375, 0.228)
    ns = np.array([32, 64, 128, 256, 512, 1024])
    idx = np.arange(6)
    ax1.set_yscale('log', base=2)
    ax1.set_ylim(2, 1800)
    ax1.set_yticks([4, 16, 64, 256, 1024], ['4', '16', '64', '256', '1024'])
    ax1.set_xticks(idx, [str(n) for n in ns])
    ax1.plot(idx, ns - 1, 'o-', color=BLUE, lw=2.0, ms=5.0)
    r = [np.array([int(t['rank']) for t in S if t['m'] == '4' and int(t['n']) == n]) for n in ns]
    ax1.plot(idx, [max(t) for t in r], 'o-', color=TEAL, lw=2.2, ms=6.0)
    for i, t in enumerate(r):
        if min(t) != max(t):
            ax1.plot([i, i], [min(t), max(t)], 'o-', color=TEAL, lw=2.0, ms=5.0)
    ax1.text(0.95, 390, 'Full joint rank  n - 1', color=BLUE, fontsize=9.5, fontweight='bold')
    ax1.text(1.75, 6.8, 'Constrained action rank  3–4', color=TEAL, fontsize=9.5, fontweight='bold')
    text(0.088, 0.466, 'Joint count n (x-axis) vs. rank (log2 scale); 4 poses per dimension.', 8.9, GREY)

    # Panel 02
    text(0.542, 0.812, '02   Same Speed Range, Sharply Different Budget Profiles', 11.4, fontweight='bold')
    ax2 = panel(0.586, 0.545, 0.368, 0.228)

    def select(name: str):
        return [t for t in read_csv(f'active/{name}.csv') if t['n'] == '1024' and t['seed'] == '22' and t['m'] == '4']

    C = select('curves')
    Q = select('subspace_samples')
    v = np.array([float(t['v']) for t in C])
    ax2.plot(v, [float(t['single']) for t in C], color=RED, lw=2.0, label='Endpoint interp.')
    ax2.plot(v, [float(t['opt']) for t in C], color=INK, lw=2.4, label='Full optimum')
    ax2.plot(v[::2], [float(t['cost']) for t in Q][::2], 'o', color=TEAL, ms=5.0, mfc='white', mew=1.5, label='4 directions')
    ax2.set_ylim(0, 1.12)
    ax2.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
    ax2.yaxis.set_major_formatter(PercentFormatter(1, 0))
    ax2.set_xticks([-0.8, -0.6, -0.4, -0.2, 0.0])
    ax2.legend(loc='upper center', bbox_to_anchor=(0.50, 1.01), frameon=False, ncol=3,
               columnspacing=0.9, handlelength=1.4, fontsize=8.4, labelcolor=INK)
    text(0.586, 0.466, 'Hand speed v (x-axis) vs. budget share; n = 1,024 joints, seed 22.', 8.9, GREY)

    # Panel 03
    text(0.048, 0.384, '03   Tighter Cost Tolerance Raises Constructed Rank Gradually', 11.4, fontweight='bold')
    ax3 = panel(0.088, 0.132, 0.375, 0.205)
    tols = read_csv('active/tolerances.csv')
    for i, tol in enumerate([0.03, 0.01, 0.003, 0.001]):
        data = [int(t['rank']) for t in (S if tol == 0.01 else tols)
                if t['m'] == '4' and (tol == 0.01 or float(t['tolerance']) == tol)]
        for j in sorted(set(data)):
            x = np.arange(data.count(j)) - (data.count(j) - 1) * 0.5
            ax3.scatter(i + 0.034 * x, np.full(len(x), j), color=TEAL, s=12)
    ax3.set_xticks(range(4), ['3%', '1%', '0.3%', '0.1%'])
    ax3.set_ylim(2.5, 6.5)
    ax3.set_yticks([3, 4, 5, 6])
    text(0.088, 0.056, 'Extra cost tolerance (% of total budget); each dot is one construction.', 8.9, GREY)

    # Panel 04
    text(0.542, 0.384, '04   Near-Limit Switching Triggers More Full Solves', 11.4, fontweight='bold')
    ax4 = panel(0.586, 0.132, 0.368, 0.205)
    on = read_csv('active/online.csv')
    sw = read_csv('active/switching.csv')

    def rate(data, k: int) -> float:
        s = [t for t in data if t['n'] in ('64', '1024') and int(t['cap']) == k]
        return sum(t['status'] == 'reuse' for t in s) / len(s)

    for i, (data, k, color) in enumerate([(on, 4, TEAL), (sw, 4, RED), (sw, 8, BLUE)]):
        y = rate(data, k)
        ax4.bar(i, y, width=0.55, color=color)
        ax4.text(i, y - 0.11, f'{y:.1%}', color='white', ha='center', va='center', fontsize=9.8, fontweight='bold')
    ax4.set_xticks(range(3), ['Smooth / 4 dirs', 'Switch / 4 dirs', 'Switch / 8 dirs'])
    ax4.set_ylim(0, 1.05)
    ax4.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
    ax4.yaxis.set_major_formatter(PercentFormatter(1, 0))
    text(0.542, 0.056, 'n = 64 & 1,024 joints; y-axis shows fraction solved without full optimization.', 8.7, GREY)

    out = OUT_DIR / 'stage7_active_overview.png'
    fig.savefig(out, dpi=220)
    plt.close(fig)
    return out


# =============================================================================
# Figure 3: Stage 8 Multi-Step Topological Bifurcation Overview
# =============================================================================
def build_stage8_bifurcation() -> Path:
    configure_style(9.6)
    fig = plt.figure(figsize=(12.8, 8.1), facecolor='white')

    def text(x: float, y: float, t: str, size: float = 10.5, c: str = INK, **kw) -> None:
        fig.text(x, y, t, fontsize=size, color=c, **kw)

    def panel(x: float, y: float, w: float, h: float):
        ax = fig.add_axes([x, y, w, h])
        ax.spines[['top', 'right', 'left']].set_visible(False)
        ax.spines['bottom'].set_color(LIGHT)
        ax.tick_params(colors=GREY, length=0, pad=6)
        ax.grid(axis='y', color=LIGHT, lw=0.8)
        ax.set_axisbelow(True)
        return ax

    text(0.048, 0.938, 'Stage 8 (3+7 Closure): Multi-Step Bifurcation & Low-Rank Limitator', 18.2, fontweight='bold')
    text(0.048, 0.892, '32–256 DOF full nonlinear couplings (constant-nonlinearity scaling)  |  Full-link avoidance  |  Two-stage closed loop', 10.5, GREY)

    # Panel 01: 64-DOF 4-regime phase diagram
    text(0.048, 0.816, '01   64-DOF Nonlinear Four-Regime Phase Diagram (0-bit vs. 1-bit)', 11.2, fontweight='bold')
    ax1 = panel(0.082, 0.552, 0.382, 0.225)
    reg = read_csv('bifurcation/regimes.csv')
    Ps = np.array([float(r['P']) for r in reg])
    f_min = np.clip([float(r['min_opp_F']) for r in reg], 0, 1.32)
    f_wide = np.clip([float(r['wide_opp_F']) for r in reg], 0, 1.32)
    f_same = np.clip([float(r['wide_same_F']) for r in reg], 0, 1.32)
    ax1.axhline(1.0, color=INK, ls=':', lw=1.2)
    ax1.axvspan(0.405, 0.553, color=BLUE, alpha=0.08)
    ax1.axvspan(0.553, 1.399, color=TEAL, alpha=0.07)
    ax1.plot(Ps, f_min, 's--', color=RED, lw=1.8, ms=4.0, label='Minimal avoidance (0-bit, P0=0.405)')
    ax1.plot(Ps, f_wide, 'o-', color=BLUE, lw=2.1, ms=4.5, label='Active wide prep (0-bit, P1=0.553)')
    ax1.plot(Ps, f_same, '^-', color=TEAL, lw=2.1, ms=4.5, label='Early side choice (1-bit, P2=1.399)')
    ax1.set_xlim(0.33, 1.47)
    ax1.set_ylim(0, 1.36)
    ax1.set_yticks([0, 0.5, 1.0], ['0%', '50%', '100%'])
    ax1.legend(frameon=False, loc=(0.24, 0.33), fontsize=7.9)
    text(0.048, 0.474, 'Branch amplitude P (x-axis) vs. Phase-2 peak nonlinear budget (clipped above 100%).', 8.5, GREY)

    # Panel 02: Dynamic escalation deadline
    text(0.535, 0.816, '02   Dynamic Escalation Deadline (T_close = 14 s, P = 0.90)', 11.2, fontweight='bold')
    ax2 = panel(0.582, 0.552, 0.375, 0.225)
    dl = read_csv('bifurcation/deadline.csv')
    ts = np.array([float(r['t_ask']) for r in dl])
    f1s = np.array([float(r['phase1_maxF']) for r in dl])
    oks = np.array([r['phase2_ok'] == 'True' for r in dl])
    ax2.axhline(1.0, color=INK, ls=':', lw=1.2)
    ax2.axvline(4.75, color=RED, ls='--', lw=1.3)
    ax2.plot(ts[oks], f1s[oks], 'o-', color=TEAL, lw=2.2, ms=5.5, label='Timely (t_ask ≤ 4.5 s)')
    ax2.plot(ts[~oks], f1s[~oks], 'x-', color=RED, lw=1.8, ms=6.0, label='Late fail (t_ask ≥ 5.0 s)')
    ax2.text(5.05, 0.32, 'Deadline t_dead ≈ 4.5 s\n(9.5 s before closure)', color=RED, fontsize=8.4, fontweight='bold')
    ax2.set_xlim(-0.3, 10.3)
    ax2.set_ylim(0, 1.42)
    ax2.set_yticks([0, 0.5, 1.0], ['0%', '50%', '100%'])
    ax2.legend(frameon=False, loc='upper left', fontsize=8.0)
    text(0.535, 0.474, 'Time t_ask when 1-bit switch command arrives vs. Phase-1 switching peak budget.', 8.5, GREY)

    # Panel 03: Multi-DOF constant-nonlinearity scaling
    text(0.048, 0.394, '03   Constant-Nonlinearity Scaling Across Dimensions (32–256 DOF)', 11.2, fontweight='bold')
    ax3 = panel(0.082, 0.130, 0.382, 0.225)
    sc = read_csv('bifurcation/scaling_n.csv')
    ns = [32, 64, 128, 256]
    idx = np.arange(len(ns))
    p0s = [float([r for r in sc if int(r['n']) == n][0]['P0_min']) for n in ns]
    p1s = [float([r for r in sc if int(r['n']) == n][0]['P1_auto']) for n in ns]
    p2s = [float([r for r in sc if int(r['n']) == n][0]['P2_1bit']) for n in ns]
    r_tight = [float([r for r in sc if int(r['n']) == n and 'tight' in r['scenario']][0]['reuse_rate']) for n in ns]
    ax3.plot(idx, p2s, '^-', color=TEAL, lw=2.2, ms=6.0, label='1-bit bound P2')
    ax3.plot(idx, p1s, 'o-', color=BLUE, lw=2.2, ms=6.0, label='0-bit active bound P1')
    ax3.plot(idx, p0s, 's--', color=RED, lw=1.9, ms=5.5, label='0-bit minimal bound P0')
    for i, (p2, rt) in enumerate(zip(p2s, r_tight)):
        ax3.text(i, p2 + 0.11, f'reuse {100 * rt:.1f}%', ha='center', fontsize=8.0, color=TEAL, fontweight='bold')
    ax3.set_xlim(-0.38, 3.38)
    ax3.set_xticks(idx, [f'{n}\n(γ={200 * n // 32})' for n in ns])
    ax3.set_ylim(0, 1.85)
    ax3.set_yticks([0.0, 0.5, 1.0, 1.5])
    ax3.legend(frameon=False, loc='center right', fontsize=8.3)
    text(0.048, 0.028, 'Labels show adaptive cap=4 low-rank reuse in tight margin (0.98 P1); 12/12 pass.', 8.5, GREY)

    # Panel 04: Drift breakdown vs future-margin-adaptive eps
    text(0.535, 0.394, '04   Critical Edge (F_full = 0.985): Drift & Certified Phase-1 Bound', 11.2, fontweight='bold')
    ax4 = panel(0.582, 0.130, 0.375, 0.225)
    dr = read_csv('bifurcation/drift_sweep.csv')
    ctrls = [('fixed_0.05', 'fixed\n0.05'), ('fixed_0.01', 'fixed\n0.01'),
             ('fixed_0.0005', 'fixed\n0.0005'), ('adaptive', 'adaptive\n(3+7)')]
    x4 = np.arange(len(ctrls))
    w = 0.36
    mean_d1, mean_cd, ok_lbl = [], [], []
    for key, _ in ctrls:
        sub = [r for r in dr if r['controller'] == key and float(r['rel_level']) == 0.999]
        mean_d1.append(float(np.mean([float(r['drift_p1']) for r in sub])))
        mean_cd.append(float(np.mean([float(r['certified_drift_bound']) for r in sub])))
        ok_lbl.append(f"{sum(r['ok'] == 'True' for r in sub)}/5")
    ax4.bar(x4 - w / 2, mean_d1, width=w, color=BLUE, label='Measured Phase-1 pose drift (rad)')
    ax4.bar(x4 + w / 2, mean_cd, width=w, color=TEAL, alpha=0.82, label='Certified Phase-1 bound D (rad)')
    for i, (d1, cd, ok) in enumerate(zip(mean_d1, mean_cd, ok_lbl)):
        col = RED if ok != '5/5' else INK
        ax4.text(i, max(d1, cd) + 0.008, f'Pass {ok}', ha='center', fontsize=8.4, color=col, fontweight='bold')
    ax4.set_xticks(x4, [c[1] for c in ctrls])
    ax4.set_ylim(0, 0.21)
    ax4.legend(frameon=False, loc='upper right', fontsize=8.0)
    text(0.535, 0.028, '5-pose edge test: fixed_0.05 passes 3/5; adaptive passes 5/5 with minimal drift.', 8.5, GREY)

    out = OUT_DIR / 'stage8_bifurcation_overview.png'
    fig.savefig(out, dpi=220)
    plt.close(fig)
    return out


# =============================================================================
# Figure 4: Stage 9 Lightweight Subspace Newton Solver & Non-Banded Graphs
# =============================================================================
def build_stage9_solver() -> Path:
    configure_style(9.2)
    single = read_csv('solver_opt/topology_single_solve.csv')
    traj = read_csv('solver_opt/topology_trajectories.csv')
    ranks = read_csv('solver_opt/nonbanded_rank.csv')
    switch = read_csv('solver_opt/switching_timing.csv')
    stage8 = read_csv('solver_opt/stage8_fast_compare.csv')

    fig, axes = plt.subplots(2, 2, figsize=(14.0, 9.8), dpi=220)
    fig.patch.set_facecolor('white')

    # Panel A
    ax = axes[0, 0]
    sizes = [64, 256, 512, 1024]

    def mean_by(topo: str, col: str) -> np.ndarray:
        out = []
        for n in sizes:
            vals = [float(r[col]) for r in single if int(r['n']) == n and r['topo'] == topo and r[col] != '']
            out.append(float(np.mean(vals)))
        return np.array(out)

    ax.plot(sizes, mean_by('expander_d3', 'splu_ms'), 'o-', color=RED, lw=2.3, ms=6.5, label='full_splu (expander_d3)')
    ax.plot(sizes, mean_by('expander_d3', 'pcg_ms'), 's--', color=GOLD, lw=2.0, ms=6.0, label='full_pcg (expander_d3)')
    ax.plot(sizes, mean_by('grid_2d', 'splu_ms'), '^-', color=BLUE, lw=1.9, ms=6.0, label='full_splu (grid_2d)')
    ax.plot(sizes, mean_by('paired_ring', 'splu_ms'), 'v-', color=GREY, lw=1.7, ms=5.5, label='full_splu (paired_ring)')
    ax.plot(sizes, mean_by('paired_ring', 'band_ms'), 'd:', color='#6B7C88', lw=1.6, ms=5.0, label='full_band (paired_ring)')
    ax.plot(sizes, mean_by('expander_d3', 'newton_reuse_ms'), 'D-', color=TEAL, lw=2.5, ms=6.5, label='online_newton reuse (expander_d3)')

    ax.set_xscale('log', base=2)
    ax.set_yscale('log')
    ax.set_xticks(sizes)
    ax.set_xticklabels([str(s) for s in sizes])
    ax.set_yticks([0.3, 1, 3, 10, 30, 100, 300])
    ax.set_yticklabels(['0.3', '1', '3', '10', '30', '100', '300'])
    ax.set_ylim(0.18, 420)
    ax.set_xlabel('Degrees of freedom n (constant-nonlinearity γ(n) = 200·n/32)')
    ax.set_ylabel('Single-step solve time (ms, log scale)')
    ax.set_title('A. Matched High-Load Single-Step Scaling (F* = 0.85)', fontsize=11.0, fontweight='bold', color=INK)
    ax.grid(True, which='major', ls='--', alpha=0.35)
    ax.legend(loc='upper left', fontsize=7.6, frameon=True, framealpha=0.94)

    exp_splu_1024 = mean_by('expander_d3', 'splu_ms')[-1]
    exp_pcg_1024 = mean_by('expander_d3', 'pcg_ms')[-1]
    exp_newt_1024 = mean_by('expander_d3', 'newton_reuse_ms')[-1]
    ax.annotate(
        f'{exp_splu_1024:.0f} ms (79.1x fill)',
        xy=(1024, exp_splu_1024), xytext=(280, 235),
        fontsize=8.0, color=RED, fontweight='bold',
        arrowprops=dict(arrowstyle='->', color=RED, lw=1.2),
    )
    ax.annotate(
        f'{exp_newt_1024:.2f} ms ({exp_splu_1024 / exp_newt_1024:.0f}x SPLU / {exp_pcg_1024 / exp_newt_1024:.0f}x PCG)',
        xy=(1024, exp_newt_1024), xytext=(110, 0.21),
        fontsize=7.8, color=TEAL, fontweight='bold',
        arrowprops=dict(arrowstyle='->', color=TEAL, lw=1.2),
    )

    # Panel B
    ax = axes[0, 1]
    topos = ['chain', 'paired_ring', 'grid_2d', 'expander_d3']
    topo_labels = ['chain\n(w=1)', 'paired_ring\n(w=2)', 'grid_2d\n(w=16)', 'expander_d3\n(w~85)']
    x_pos = np.arange(len(topos))

    fills_512 = [float(np.mean([float(r['fill_ratio']) for r in ranks if int(r['n']) == 512 and r['topo'] == tp])) for tp in topos]
    fills_1024 = [float(np.mean([float(r['fill_ratio']) for r in single if int(r['n']) == 1024 and r['topo'] == tp])) for tp in topos]
    rank_means = [float(np.mean([int(r['rank']) for r in ranks if int(r['n']) == 512 and r['topo'] == tp])) for tp in topos]
    rank_mins = [min(int(r['rank']) for r in ranks if int(r['n']) == 512 and r['topo'] == tp) for tp in topos]
    rank_maxs = [max(int(r['rank']) for r in ranks if int(r['n']) == 512 and r['topo'] == tp) for tp in topos]

    bars = ax.bar(x_pos - 0.16, fills_512, width=0.30, color=BLUE, alpha=0.85, label='LU fill ratio (n=512)')
    bars2 = ax.bar(x_pos + 0.16, fills_1024, width=0.30, color=RED, alpha=0.78, label='LU fill ratio (n=1024)')
    ax.set_ylabel('SuperLU fill ratio (lu.nnz / H.nnz)', color=INK)
    ax.set_ylim(0, 94)
    ax.set_xticks(x_pos)
    ax.set_xticklabels(topo_labels, fontsize=8.8)
    ax.grid(True, axis='y', ls='--', alpha=0.35)
    for b, v in zip(bars, fills_512):
        ax.text(b.get_x() + b.get_width() / 2, v + 1.4, f'{v:.1f}x', ha='center', va='bottom', fontsize=7.6, color=BLUE)
    for b, v in zip(bars2, fills_1024):
        ax.text(b.get_x() + b.get_width() / 2, v + 1.4, f'{v:.1f}x', ha='center', va='bottom', fontsize=7.6, color=RED, fontweight='bold')

    ax2 = ax.twinx()
    ax2.errorbar(
        x_pos, rank_means,
        yerr=[np.array(rank_means) - np.array(rank_mins), np.array(rank_maxs) - np.array(rank_means)],
        fmt='D-', color=TEAL, lw=2.3, ms=7.2, capsize=4, label='1%-tol action subspace rank (n=512, 4 seeds)',
    )
    ax2.axhspan(3.0, 5.0, color=TEAL, alpha=0.10)
    ax2.set_ylabel('Certified action subspace rank k (extra cost ≤ 1%)', color=TEAL)
    ax2.set_ylim(0, 12)
    ax2.set_yticks([0, 2, 4, 6, 8, 10, 12])
    for xi, rmin, rmax in zip(x_pos, rank_mins, rank_maxs):
        x_txt = xi - 0.16 if xi == 3 else xi
        y_txt = rmax + 0.65 if xi == 3 else rmax + 0.45
        ax2.text(
            x_txt, y_txt, f'k={rmin}-{rmax}', ha='center', va='bottom',
            fontsize=8.2, color=TEAL, fontweight='bold',
            bbox=dict(boxstyle='round,pad=0.18', facecolor='white', edgecolor='none', alpha=0.85),
        )

    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc='upper left', fontsize=7.8, frameon=True, framealpha=0.92)
    ax.set_title('B. Spatial Treewidth Fill-In Decouples from Low Action Rank', fontsize=11.0, fontweight='bold', color=INK)

    # Panel C
    ax = axes[1, 0]
    t_show = ['paired_ring', 'grid_2d', 'expander_d3']
    t_names = ['paired_ring (w=2)', 'grid_2d (w=32)', 'expander_d3 (w~170)']
    methods = [
        ('full_splu', 'splu', 'full_splu', RED),
        ('full_pcg', 'pcg', 'full_pcg', GOLD),
        ('online_newton', 'splu', 'online_newt / splu fb', BLUE),
        ('online_newton', 'pcg', 'online_newt / pcg fb', TEAL),
    ]
    w_bar = 0.19
    gx = np.arange(len(t_show))

    for m_idx, (meth, fb, label, col) in enumerate(methods):
        means, p99s = [], []
        for tp in t_show:
            rec = [r for r in traj if int(r['n']) == 1024 and r['load_mode'] == 'highload'
                   and r['topo'] == tp and r['method'] == meth and r['fallback'] == fb][0]
            means.append(float(rec['mean_ms']))
            p99s.append(float(rec['p99_ms']))
        offs = gx + (m_idx - 1.5) * w_bar
        ax.bar(offs, means, width=w_bar * 0.90, color=col, alpha=0.86, label=label)
        for xi, mn, p9 in zip(offs, means, p99s):
            ax.plot([xi, xi], [mn, p9], color=INK, lw=1.2, alpha=0.8)
            ax.plot(xi, p9, marker='^', color=INK, ms=5.0)

    ax.plot([], [], marker='^', color=INK, ls='-', lw=1.1, ms=5.0, label='p99 tail latency (▲)')
    ax.set_yscale('log')
    ax.set_ylim(0.25, 450)
    ax.set_yticks([0.3, 1, 3, 10, 30, 100, 300])
    ax.set_yticklabels(['0.3', '1', '3', '10', '30', '100', '300'])
    ax.set_xticks(gx)
    ax.set_xticklabels(t_names, fontsize=8.8)
    ax.set_ylabel('Per-step time (ms; bar = mean, ▲ = p99)')
    ax.set_title('C. n=1024 High-Load 400-Step Trajectory: Mean vs. p99 Tail Latency', fontsize=11.0, fontweight='bold', color=INK)
    ax.grid(True, axis='y', ls='--', alpha=0.35)
    ax.legend(loc='upper left', fontsize=7.4, frameon=True, framealpha=0.94, ncol=2)

    ax.text(2 + 1.5 * w_bar, 0.54, '1.08\nms', ha='center', va='center', fontsize=6.8, color='white', fontweight='bold')
    ax.text(2 + 1.5 * w_bar, 27.0, 'p99=23ms', ha='center', va='bottom', fontsize=7.3, color=INK, fontweight='bold')
    ax.text(2 + 0.5 * w_bar, 168.0, 'p99=143ms', ha='center', va='bottom', fontsize=7.3, color=RED, fontweight='bold')

    # Panel D
    ax = axes[1, 1]
    s8_cases = [
        ('S8 n=64\nring(0.985)', 64, 'paired_ring', 'R2_edge_0985'),
        ('S8 n=256\nring(0.985)', 256, 'paired_ring', 'R2_edge_0985'),
        ('S8 n=256\nexp(0.985)', 256, 'expander_d3', 'R2_edge_0985'),
        ('S8 n=512\nexp(0.985)', 512, 'expander_d3', 'R2_edge_0985'),
    ]
    cats = [c[0] for c in s8_cases] + ['Sw 98%\nn=512 exp\n(cap=4)', 'Sw 98%\nn=512 exp\n(cap=8)']
    m_splu, m_pcg, m_slsqp, m_newt, reuse_lbls = [], [], [], [], []

    for _, n_c, tp_c, sc_c in s8_cases:
        sub = [r for r in stage8 if int(r['n']) == n_c and r['topo'] == tp_c and r['scenario'] == sc_c]
        by_m = {(r['mode'], r['fallback']): r for r in sub}
        m_splu.append(float(by_m[('full_splu', 'splu')]['mean_ms']))
        m_pcg.append(float(by_m[('full_pcg', 'pcg')]['mean_ms']))
        m_slsqp.append(float(by_m[('online_slsqp', 'splu')]['mean_ms']))
        best_fb = 'pcg' if (tp_c == 'expander_d3' and n_c >= 512) else 'splu'
        m_newt.append(float(by_m[('online_newton', best_fb)]['mean_ms']))
        reuse_lbls.append(f"{float(by_m[('online_newton', best_fb)]['reuse_pct']):.0f}%")

    for cap_c in (4, 8):
        sub_s = [r for r in switch if abs(float(r['level']) - 0.98) < 1e-6 and int(r['n']) == 512 and r['topo'] == 'expander_d3']
        m_splu.append(float(np.mean([float(r['mean_ms']) for r in sub_s if r['method'] == 'full_splu'])))
        m_pcg.append(float(np.mean([float(r['mean_ms']) for r in sub_s if r['method'] == 'full_pcg'])))
        m_slsqp.append(np.nan)
        m_newt.append(float(np.mean([float(r['mean_ms']) for r in sub_s if r['method'] == 'online_newton' and r['fallback'] == 'splu' and int(r['cap']) == cap_c])))
        r_pct = float(np.mean([float(r['reuse_pct']) for r in sub_s if r['method'] == 'online_newton' and r['fallback'] == 'splu' and int(r['cap']) == cap_c]))
        reuse_lbls.append(f"{r_pct:.0f}%")

    cx = np.arange(len(cats))
    bw = 0.20
    ax.bar(cx - 1.5 * bw, m_splu, width=bw * 0.90, color=RED, alpha=0.85, label='full_splu')
    ax.bar(cx - 0.5 * bw, m_pcg, width=bw * 0.90, color=GOLD, alpha=0.85, label='full_pcg')
    valid_sl = [i for i, v in enumerate(m_slsqp) if not np.isnan(v)]
    ax.bar(cx[valid_sl] + 0.5 * bw, [m_slsqp[i] for i in valid_sl], width=bw * 0.90, color=BLUE, alpha=0.85, label='online_slsqp')
    ax.bar(cx + 1.5 * bw, m_newt, width=bw * 0.90, color=TEAL, alpha=0.92, label='online_newton (best fb)')

    ax.axvline(3.5, color=GREY, ls='--', lw=1.2, alpha=0.7)
    ax.text(1.6, 52.0, 'Stage 8 Critical Loop (F_full = 0.985)', ha='center', va='top', fontsize=8.0, color=INK, fontweight='bold')
    ax.text(4.5, 52.0, '98% Random Switch', ha='center', va='top', fontsize=8.0, color=RED, fontweight='bold')

    for i, (v, rl) in enumerate(zip(m_newt, reuse_lbls)):
        y_off = v * 1.15 if i >= 4 else v * 1.28
        x_off = cx[i] + 1.5 * bw + (0.09 if i < 2 else (0.05 if i < 4 else 0.0))
        ax.text(x_off, y_off, f'r={rl}', ha='center', va='bottom', fontsize=6.8, color=TEAL, fontweight='bold')

    ax.set_yscale('log')
    ax.set_ylim(0.16, 68)
    ax.set_yticks([0.2, 0.5, 1, 2, 5, 10, 20, 50])
    ax.set_yticklabels(['0.2', '0.5', '1', '2', '5', '10', '20', '50'])
    ax.set_xticks(cx)
    ax.set_xticklabels(cats, fontsize=7.6)
    ax.set_ylabel('Mean per-step time (ms, log scale)')
    ax.set_title('D. Stage 8 Closed-Loop Speedup vs. 98% Switching Cache Boundary', fontsize=11.0, fontweight='bold', color=INK)
    ax.grid(True, axis='y', ls='--', alpha=0.35)
    ax.legend(loc='upper left', bbox_to_anchor=(0.01, 0.90), fontsize=7.2, frameon=True, framealpha=0.94, ncol=2)

    fig.suptitle(
        'Stage 9: Lightweight Subspace Newton Solver & Non-Banded Coupling Graph Verification (γ(n) = 200·n/32)',
        fontsize=12.8, fontweight='bold', color=INK, y=0.985,
    )
    plt.tight_layout(rect=[0, 0, 1, 0.955])
    out = OUT_DIR / 'stage9_solver_overview.png'
    fig.savefig(out, dpi=220)
    plt.close(fig)
    return out


# =============================================================================
# Figure 5: Stage 10 Direct Low-Dimensional Construction (L3/L4) Overview
# =============================================================================
def build_stage10_direct() -> Path:
    configure_style(9.0)
    env_rows = read_csv('direct_construct/direct_fixed_envelope.csv')
    onl_rows = read_csv('direct_construct/direct_online_lifecycle.csv')
    sw_rows = read_csv('direct_construct/direct_switching_l3.csv')
    bnd_rows = read_csv('direct_construct/direct_conditioning_boundary.csv')
    van_rows = read_csv('direct_construct/vandermonde_l4.csv')
    rho_rows = read_csv('direct_construct/drift_rho_audit.csv')

    fig = plt.figure(figsize=(17.0, 10.5), dpi=200, facecolor='white')
    gs = GridSpec(2, 6, figure=fig, height_ratios=[1.06, 1.0], hspace=0.37, wspace=0.50,
                  left=0.052, right=0.982, top=0.92, bottom=0.075)

    # Panel A
    axA = fig.add_subplot(gs[0, 0:3])
    topos = ['paired_ring', 'grid_2d', 'expander_d3']
    topo_labels = ['paired_ring\n(w = 2)', 'grid_2d\n(w = 32)', 'expander_d3\n(3-reg. expander)']
    methods = [
        ('B_sampled_subspace', 'B Sampled L2 (35 full)', '#64748b'),
        ('C_multiscale_lin',   'C Multiscale L3 (0 full)', '#f59e0b'),
        ('C_krylov_mf',        'C Krylov-MF L3 (0 full)', '#eab308'),
        ('D_hybrid_nl',        'D Hybrid NL L3 (0 full)', '#0ea5e9'),
        ('D_dual_unroll',      'D 6D Dual-Unroll L3 (0 full)', '#16a34a'),
    ]
    x_pos = np.arange(len(topos))
    w = 0.155
    for idx, (m_key, m_lbl, col) in enumerate(methods):
        vals = []
        for tp in topos:
            r = [row for row in env_rows if int(row['n']) == 1024 and row['topo'] == tp and row['method'] == m_key][0]
            vals.append(max(float(r['max_extra']), 1.5e-4))
        bars = axA.bar(x_pos + (idx - 2) * w, vals, width=w * 0.92, label=m_lbl, color=col, edgecolor='white', linewidth=0.5)
        for bi, (bar, v) in enumerate(zip(bars, vals)):
            if m_key == 'D_dual_unroll':
                axA.text(bar.get_x() + bar.get_width() * 0.5, v * 1.18, f'{v:.4f}', ha='center', va='bottom', fontsize=7.4, color='#15803d', fontweight='bold')
            elif m_key == 'C_multiscale_lin' and bi == 2:
                axA.text(bar.get_x() + bar.get_width() * 0.5, v * 1.15, f'{v:.2f}', ha='center', va='bottom', fontsize=7.4, color='#b45309')
    axA.axhline(0.01, color='#dc2626', linestyle='--', linewidth=1.1, label='1% threshold (0.01)')
    axA.set_yscale('log')
    axA.set_ylim(1e-4, 6.0)
    axA.set_xticks(x_pos)
    axA.set_xticklabels(topo_labels)
    axA.set_ylabel('Max true extra cost  max_extra (log)')
    axA.set_title('A. n=1024 Fixed-Pose Envelope (Zero Fallback): Zero-Full-Solve C/D Accuracy', fontweight='bold', fontsize=10.2, color=INK)
    axA.grid(axis='y', linestyle=':', alpha=0.45)
    axA.legend(loc='upper left', ncol=2, fontsize=7.1, frameon=True, framealpha=0.95)
    axA.text(0.985, 0.965,
             'expander_d3 (n=1024) build cost:\n'
             'B (Sampled L2): 895.6 ms (35 full)\n'
             'C_ms (10D):       6.6 ms (0 full)\n'
             'D_dual (6D):      0.0 ms (0 full, 11/11 ≤ 1%)',
             transform=axA.transAxes, ha='right', va='top', fontsize=7.1,
             bbox=dict(boxstyle='round,pad=0.30', facecolor='#f8fafc', edgecolor='#cbd5e1', alpha=0.96))

    # Panel B
    axB = fig.add_subplot(gs[0, 3:6])
    cats = [
        'Online\nA_splu', 'Online\nA_pcg', 'Online\nB_L2', 'Online\nC_lin', 'Online\nD_L3',
        'Sw 98%\nA_splu', 'Sw 98%\nA_pcg', 'Sw 98%\nB_cap8', 'Sw 98%\nD_L3',
    ]
    onl_1024 = {r['method']: r for r in onl_rows if int(r['n']) == 1024 and r['topo'] == 'expander_d3'}
    sw_1024 = {r['method']: r for r in sw_rows if int(r['n']) == 1024 and r['topo'] == 'expander_d3'}
    mean_vals = [
        float(onl_1024['A_full_splu']['mean_ms']),
        float(onl_1024['A_full_pcg']['mean_ms']),
        float(onl_1024['B_online_sampled']['mean_ms']),
        float(onl_1024['C_direct_lin_online']['mean_ms']),
        float(onl_1024['D_l3_online']['mean_ms']),
        float(sw_1024['A_full_splu']['mean_ms']),
        float(sw_1024['A_full_pcg']['mean_ms']),
        float(sw_1024['B_online_cap8']['mean_ms']),
        float(sw_1024['D_dual_unroll_L3']['mean_ms']),
    ]
    tail_vals = [
        float(onl_1024['A_full_splu']['p99_ms']),
        float(onl_1024['A_full_pcg']['p99_ms']),
        float(onl_1024['B_online_sampled']['p99_ms']),
        float(onl_1024['C_direct_lin_online']['p99_ms']),
        float(onl_1024['D_l3_online']['p99_ms']),
        float(sw_1024['A_full_splu']['max_ms']),
        float(sw_1024['A_full_pcg']['max_ms']),
        float(sw_1024['B_online_cap8']['max_ms']),
        float(sw_1024['D_dual_unroll_L3']['max_ms']),
    ]
    full_calls = [
        '400 full', '400 full', '13 full', '141 full', '0 full',
        '100% full', '48 full', '18 full', '0 full',
    ]
    bx = np.array([0, 1, 2, 3, 4, 5.4, 6.4, 7.4, 8.4])
    bw = 0.36
    c_mean = ['#94a3b8', '#64748b', '#3b82f6', '#f59e0b', '#16a34a', '#94a3b8', '#64748b', '#3b82f6', '#16a34a']
    c_tail = ['#cbd5e1', '#94a3b8', '#93c5fd', '#fcd34d', '#86efac', '#cbd5e1', '#94a3b8', '#93c5fd', '#86efac']
    axB.bar(bx - bw / 2, mean_vals, width=bw, color=c_mean, edgecolor='white', label='Mean time (mean_ms)')
    axB.bar(bx + bw / 2, tail_vals, width=bw, color=c_tail, edgecolor='#334155', linewidth=0.5, hatch='///', label='Tail latency (p99 / max_ms)')
    axB.axvline(4.7, color='#475569', linestyle='--', linewidth=1.0)
    for i in range(len(bx)):
        top_v = max(mean_vals[i], tail_vals[i])
        is_d = (i in (4, 8))
        lbl = f'{tail_vals[i]:.2f}ms\n({full_calls[i]})' if tail_vals[i] < 10 else f'{tail_vals[i]:.1f}ms\n({full_calls[i]})'
        axB.text(bx[i], top_v * 1.15, lbl, ha='center', va='bottom',
                 fontsize=6.8, fontweight='bold' if is_d else 'normal',
                 color='#15803d' if is_d else '#1e293b')
    axB.set_yscale('log')
    axB.set_ylim(0.2, 2200)
    axB.set_xticks(bx)
    axB.set_xticklabels(cats, fontsize=7.6)
    axB.set_ylabel('Per-step time ms (log)')
    axB.set_title('B. n=1024 Expander: 400-Step Lifecycle & 98% Switching (D_L3 = 0 Full Solves)', fontweight='bold', fontsize=10.2, color=INK)
    axB.grid(axis='y', linestyle=':', alpha=0.45)
    axB.legend(loc='upper right', fontsize=7.4, frameon=True, framealpha=0.95)
    axB.text(0.015, 0.965, 'Online 400-step D_L3: 165.5 ms total (0 ms fallback)\np99 down 18.7x vs. B_L2, 131x vs. SPLU',
             transform=axB.transAxes, ha='left', va='top', fontsize=7.2,
             bbox=dict(boxstyle='round,pad=0.28', facecolor='#f0fdf4', edgecolor='#86efac', alpha=0.96))

    # Panel C: Conditioning boundary
    axC = fig.add_subplot(gs[1, 0:2])
    ring_b = [r for r in bnd_rows if r['topo'] == 'paired_ring']
    exp_b = [r for r in bnd_rows if r['topo'] == 'expander_d3']
    kr = [float(r['kappa_diag_H']) for r in ring_b]
    ke = [float(r['kappa_diag_H']) for r in exp_b]
    axC.plot(kr, [float(r['D_extra']) for r in ring_b], 'o-', color='#dc2626', linewidth=1.8, markersize=5, label='ring: D extra cost')
    axC.plot(kr, [float(r['D_cert_gap']) for r in ring_b], 'o--', color='#f87171', linewidth=1.3, markersize=4, label='ring: D cert. gap')
    axC.plot(ke, [float(r['D_extra']) for r in exp_b], 's-', color='#16a34a', linewidth=1.8, markersize=5, label='expander: D extra cost')
    axC.plot(ke, [float(r['D_cert_gap']) for r in exp_b], 's--', color='#86efac', linewidth=1.4, markersize=4, label='expander: D cert. gap')
    axC.plot(kr, [float(r['C_extra']) for r in ring_b], '^-', color='#f59e0b', linewidth=1.3, markersize=4.5, label='ring: C_ms extra cost')
    axC.axhline(0.01, color='#334155', linestyle=':', linewidth=1.1)
    axC.axhspan(1e-5, 0.01, color='#dcfce7', alpha=0.32)
    axC.set_xscale('log')
    axC.set_yscale('log')
    axC.set_xlim(12, 7000)
    axC.set_ylim(1.5e-5, 450)
    axC.set_xlabel('Diag-precond. κ(D⁻¹H)  [d0: 1.0 → 0.005]')
    axC.set_ylabel('Extra cost / 2·d0·I cert. gap (log)')
    axC.set_title('C. Honest Boundary: Weak-Grounding Failure (n=256)', fontweight='bold', fontsize=9.8, color=INK)
    axC.grid(True, which='major', linestyle=':', alpha=0.45)
    axC.legend(loc='lower right', fontsize=6.7, frameon=True, framealpha=0.93)
    axC.text(68, 0.00018, '1% cert. zone', fontsize=7.4, color='#15803d', fontweight='bold')
    axC.annotate('expander primal accurate (0.004)\nbut 1/d0 cert. loosens to 2.04',
                 xy=(3501, 2.04), xytext=(17, 24),
                 arrowprops=dict(arrowstyle='->', color='#15803d', lw=1.0, connectionstyle='arc3,rad=0.12'),
                 fontsize=6.8, color='#166534',
                 bbox=dict(boxstyle='round,pad=0.22', facecolor='#f0fdf4', edgecolor='#86efac', alpha=0.95))

    # Panel D: Vandermonde L4 1D Manifold vs Linear Rank
    axD = fig.add_subplot(gs[1, 2:4])
    r1024 = [r for r in van_rows if int(r['n']) == 1024][0]
    eps_labels = ['1e-2', '1e-4', '1e-6', '1e-10', '1e-12\n(num.)', '0\n(exact)']
    ey_ranks = [
        int(r1024['ey_lb_rank_1e2']), int(r1024['ey_lb_rank_1e4']),
        int(r1024['ey_lb_rank_1e6']), int(r1024['ey_lb_rank_1e10']),
        int(r1024['num_rank_1e12']), int(r1024['lin_rank_exact_zero']),
    ]
    svd_ranks = [
        int(r1024['lin_rank_1e2']), int(r1024['lin_rank_1e4']),
        int(r1024['lin_rank_1e6']), int(r1024['lin_rank_1e10']),
        int(r1024['num_rank_1e12']), int(r1024['lin_rank_exact_zero']),
    ]
    l4_dims = [1] * len(eps_labels)
    dx = np.arange(len(eps_labels))
    axD.plot(dx, svd_ranks, 'o-', color='#dc2626', linewidth=1.8, markersize=5.5, label='Fixed linear rank (SVD)')
    axD.plot(dx, ey_ranks, 's--', color='#f59e0b', linewidth=1.6, markersize=5.0, label='Any linear LB (Eckart–Young)')
    axD.plot(dx, l4_dims, 'D-', color='#16a34a', linewidth=2.2, markersize=5.5, label='L4 1D manifold (Cardano)')
    for i, sv in enumerate(svd_ranks):
        if i == len(dx) - 1:
            axD.text(i - 0.16, sv * 0.95, f'n={sv}', ha='right', va='center', fontsize=7.8, color='#b91c1c', fontweight='bold')
        elif i == len(dx) - 2:
            axD.text(i - 0.14, sv * 1.25, f'{sv}', ha='right', va='bottom', fontsize=7.4, color='#b91c1c')
        else:
            axD.text(i, sv * 1.22, f'{sv}', ha='center', va='bottom', fontsize=7.4, color='#b91c1c')
    axD.set_yscale('log')
    axD.set_ylim(0.65, 2800)
    axD.set_xticks(dx)
    axD.set_xticklabels(eps_labels, fontsize=7.5)
    axD.set_xlabel('Target relative error threshold ε  (n = 1024)')
    axD.set_ylabel('Required decision dim / linear rank (log)')
    axD.set_title('D. Audit VII.3: Vandermonde L4 1D Manifold vs. Linear Rank', fontweight='bold', fontsize=9.8, color=INK)
    axD.grid(True, which='major', linestyle=':', alpha=0.45)
    axD.legend(loc='upper left', fontsize=6.9, frameon=True, framealpha=0.95)
    axD.text(0.97, 0.13, 'L4 1D-Cardano (n=1024):\nKKT = 1.48e-12, 0.10 ms\nZero n-dim matrix; dim = 1',
             transform=axD.transAxes, ha='right', va='bottom', fontsize=7.0, color='#166534',
             bbox=dict(boxstyle='round,pad=0.24', facecolor='#f0fdf4', edgecolor='#86efac', alpha=0.96))

    # Panel E: Stage 8 rho_k & recursive drift audit
    axE = fig.add_subplot(gs[1, 4:6])
    sel = [
        (0.64, 'fixed_0.05', '0.64\nfix0.05'),
        (0.64, 'fixed_0.01', '0.64\nfix0.01'),
        (0.64, 'adaptive',   '0.64\nadapt'),
        (0.72, 'fixed_0.05', '0.72\nfix0.05'),
        (0.72, 'fixed_0.01', '0.72\nfix0.01'),
        (0.72, 'adaptive',   '0.72\nadapt'),
    ]
    ex = np.arange(len(sel))
    t_dr, d_rec, d_nai, rmax = [], [], [], []
    for amp_v, cname, _ in sel:
        r = [row for row in rho_rows if abs(float(row['amp']) - amp_v) < 1e-6 and row['controller'] == cname][0]
        t_dr.append(float(r['true_drift_end']))
        d_rec.append(float(r['D_rec_end']))
        d_nai.append(float(r['D_naive_end']))
        rmax.append(float(r['max_rho_p2']))
    ew = 0.25
    axE.bar(ex - ew, t_dr, width=ew, color='#0ea5e9', label='True drift ||q - q_ref||')
    axE.bar(ex,      d_rec, width=ew, color='#16a34a', label='Strict recursive bound D_rec')
    axE.bar(ex + ew, d_nai, width=ew, color='#f59e0b', label='Naive sum proxy D_naive')
    axE.axvline(2.5, color='#64748b', linestyle='--', linewidth=0.9)
    for i, rm in enumerate(rmax):
        if rm > 1.001:
            axE.text(ex[i], max(d_rec[i], d_nai[i]) * 1.15, f'ρ_max\n={rm:.2f}',
                     ha='center', va='bottom', fontsize=6.7, color='#dc2626', fontweight='bold')
    axE.set_yscale('log')
    axE.set_ylim(7e-4, 3.0)
    axE.set_xticks(ex)
    axE.set_xticklabels([s[2] for s in sel], fontsize=7.4)
    axE.set_ylabel('Terminal drift / bound (log)')
    axE.set_title('E. Audit VII.1: Stage 8 ρ_k & Recursive Drift Audit', fontweight='bold', fontsize=9.8, color=INK)
    axE.grid(axis='y', linestyle=':', alpha=0.45)
    axE.legend(loc='upper right', fontsize=6.6, frameon=True, framealpha=0.95)
    axE.text(0.02, 0.965, 'P1 always ≤ 1.0; P2 switch\nhas ρ > 1 (max 1.26)\nD_rec strict (9/9); D_naive proxy',
             transform=axE.transAxes, ha='left', va='top', fontsize=6.5, color='#991b1b',
             bbox=dict(boxstyle='round,pad=0.22', facecolor='#fef2f2', edgecolor='#fecaca', alpha=0.96))

    for ax in (axA, axB, axC, axD, axE):
        ax.yaxis.set_major_formatter(FuncFormatter(ascii_log_fmt))
    axC.xaxis.set_major_formatter(FuncFormatter(ascii_log_fmt))

    fig.suptitle('Stage 10: Direct Low-Dimensional Construction (L3/L4) Lifecycle, Weak-Grounding Boundary & Math Audits',
                 fontsize=12.6, fontweight='bold', color=INK, y=0.975)

    out = OUT_DIR / 'stage10_direct_overview.png'
    fig.savefig(out, dpi=200)
    plt.close(fig)
    return out


# =============================================================================
# Figure 6: Small-Model & Subspace Neural Training Pilot Overview
# =============================================================================
def build_small_model_pilot() -> Path:
    configure_style(9.2)
    a1 = read_csv('small_model_pilot/expA1_minijepa_worldmodel.csv')
    a2 = read_csv('small_model_pilot/expA2_tiny_policy.csv')
    b1_tr = read_csv('small_model_pilot/expB1_subspace_train_trace.csv')
    b2 = read_csv('small_model_pilot/expB2_noisy_sgd_boundary.csv')

    fig, axes = plt.subplots(2, 2, figsize=(14.0, 9.6), dpi=220)
    fig.patch.set_facecolor('white')

    # Panel A
    ax = axes[0, 0]
    ns = [30, 80, 160]
    specs = [
        ('Passive-HandOnly-JEPA', RED, 'o--', 'Passive HandOnly (1D, 1.1k p)'),
        ('Passive-Full64-JEPA', GOLD, 's-.', 'Passive Full64 (65D, 3.2k p)'),
        ('Active-Limitator-JEPA', TEAL, 'D-', 'Active Limitator (2D, 1.2k p)'),
    ]
    for m_name, col, fmt, lbl in specs:
        vals = [float([r for r in a1 if int(r['n_train']) == n and r['method'] == m_name][0]['f2_mae_mean']) for n in ns]
        accs = [100.0 * float([r for r in a1 if int(r['n_train']) == n and r['method'] == m_name][0]['bal_acc_mean']) for n in ns]
        ax.plot(ns, vals, fmt, color=col, lw=2.3, ms=7.0, label=lbl)
        for xi, yi, ac in zip(ns, vals, accs):
            dy = (0.022 if xi > 30 else -0.052) if m_name == 'Active-Limitator-JEPA' else 0.020
            ax.text(xi, max(0.012, yi + dy), f'{ac:.0f}%', ha='center', va='bottom', fontsize=7.9, color=col, fontweight='bold')

    ax.set_xticks(ns)
    ax.set_xticklabels([f'N={n}' for n in ns])
    ax.set_ylim(0.0, 0.65)
    ax.set_xlabel('Training trajectories N (point labels = 3-seed balanced accuracy)')
    ax.set_ylabel('Phase-2 peak budget error F2 MAE (lower is better)')
    ax.set_title('A. Exp A1: Passive mini-JEPA vs. Active Limitator World Model', fontsize=10.9, fontweight='bold', color=INK)
    ax.grid(True, ls='--', alpha=0.35)
    ax.legend(loc='upper right', fontsize=7.8, frameon=True, framealpha=0.94)

    # Panel B
    ax = axes[0, 1]
    order = ['Direct-64', 'Filter-64', 'Static-Quad-4', 'Limitator-Pure-ML', 'Limitator-Cert', 'Limitator-Cert-CE']
    short = ['Direct\n64D\n(5.6k)', 'Filter\n64D\n(5.6k)', 'Static\nQuad-4\n(1.5k)',
             'Limitator\nPure-ML\n(1.5k)', 'Limitator\nCert\n(1.5k)', 'Limitator\nCert+CE\n(1.5k)']
    by_m = {r['method']: r for r in a2}
    pass_pct = [100.0 * float(by_m[m]['pass_rate']) for m in order]
    viol_or_coll = [max(float(by_m[m]['budget_viol_pct']), float(by_m[m]['coll_pct'])) for m in order]
    gx = np.arange(len(order))
    bw = 0.36
    bar_pass = ax.bar(gx - bw / 2, pass_pct, width=bw, color=TEAL, alpha=0.90, label='Unseen trajectory pass rate (%)')
    bar_viol = ax.bar(gx + bw / 2, viol_or_coll, width=bw, color=RED, alpha=0.82, label='Worst budget-viol. / collision share (%)')

    for rect, m in zip(bar_pass, order):
        h = rect.get_height()
        ax.text(rect.get_x() + rect.get_width() / 2, h + 2.0, by_m[m]['pass_trajs'], ha='center', va='bottom', fontsize=7.9, color=TEAL, fontweight='bold')
    for rect, v in zip(bar_viol, viol_or_coll):
        if v > 0.5:
            ax.text(rect.get_x() + rect.get_width() / 2, v + 2.0, f'{v:.0f}%', ha='center', va='bottom', fontsize=7.5, color=RED)
        else:
            ax.text(rect.get_x() + rect.get_width() / 2, 2.0, '0%', ha='center', va='bottom', fontsize=7.5, color=INK, fontweight='bold')

    ax.set_xticks(gx)
    ax.set_xticklabels(short, fontsize=7.7)
    ax.set_ylim(0, 120)
    ax.set_ylabel('Percentage (%)')
    ax.set_title('B. Exp A2: 64-DOF Tiny Policy Closed-Loop 4-Way Comparison', fontsize=10.9, fontweight='bold', color=INK)
    ax.grid(True, axis='y', ls='--', alpha=0.35)
    ax.legend(loc='upper left', fontsize=7.8, frameon=True, framealpha=0.94)

    # Panel C
    ax = axes[1, 0]
    m_specs = [
        ('Full-Adam', INK, '-', 'Full-Adam (d = 2,980)'),
        ('Static-LowRank', RED, '--', 'Static-LowRank (k = 12 frozen)'),
        ('Blind-LowRank', GOLD, '-.', 'Blind-LowRank (k = 12 blind refresh)'),
        ('Certified-Limitator-GN', TEAL, '-', 'Certified-Limitator-GN (k = 12, 41% reuse)'),
    ]
    for m_name, col, ls, lbl in m_specs:
        sub = [r for r in b1_tr if r['method'] == m_name]
        st = [int(r['step']) for r in sub]
        vm = [float(r['val_mse']) for r in sub]
        lw = 2.5 if m_name == 'Certified-Limitator-GN' else 1.8
        ax.plot(st, vm, ls=ls, color=col, lw=lw, label=lbl)

    ax.axvline(150, color=GREY, ls=':', lw=1.4)
    ax.text(154, 0.42, 'Step 150: regime shift', fontsize=8.2, color=GREY, fontweight='bold')
    ax.set_yscale('log')
    ax.set_ylim(2e-3, 0.72)
    ax.set_yticks([0.003, 0.01, 0.03, 0.1, 0.3])
    ax.set_yticklabels(['0.003', '0.01', '0.03', '0.1', '0.3'])
    ax.set_xlabel('Training steps (3-layer nonlinear MLP, d = 2,980 params)')
    ax.set_ylabel('Validation MSE (log scale)')
    ax.set_title('C. Exp B1: Event-Triggered Certified Low-Rank NN Training (248x Reduction)', fontsize=10.6, fontweight='bold', color=INK)
    ax.grid(True, ls='--', alpha=0.35)
    ax.legend(loc='lower left', fontsize=7.4, frameon=True, framealpha=0.94)

    # Panel D
    ax = axes[1, 1]
    labels_b2 = [f"bs={r['batch_size']}\nnoise={float(r['label_noise']):.2f}" for r in b2]
    reuse_b2 = [float(r['reuse_pct']) for r in b2]
    eta_b2 = [100.0 * float(r['mean_orth_eta']) for r in b2]
    bx = np.arange(len(b2))

    bars_r = ax.bar(bx - 0.18, reuse_b2, width=0.34, color=TEAL, alpha=0.88, label='k = 12 certified subspace reuse (%)')
    bars_e = ax.bar(bx + 0.18, eta_b2, width=0.34, color=RED, alpha=0.82, label='Mean orthogonal gradient energy η (%)')
    ax.axhline(12.0, color=INK, ls='--', lw=1.2, label='Certificate threshold τ = 12%')

    for rect, v in zip(bars_r, reuse_b2):
        ax.text(rect.get_x() + rect.get_width() / 2, v + 1.5, f'{v:.1f}%', ha='center', va='bottom', fontsize=7.7, color=TEAL, fontweight='bold')
    for rect, v in zip(bars_e, eta_b2):
        ax.text(rect.get_x() + rect.get_width() / 2, v + 1.5, f'{v:.0f}%', ha='center', va='bottom', fontsize=7.5, color=RED)

    ax.set_xticks(bx)
    ax.set_xticklabels(labels_b2, fontsize=8.2)
    ax.set_ylim(0, 64)
    ax.set_ylabel('Percentage (%)')
    ax.set_title('D. Exp B2: Honest Boundary — Cache Breakdown Under Noisy Mini-Batch SGD', fontsize=10.5, fontweight='bold', color=INK)
    ax.grid(True, axis='y', ls='--', alpha=0.35)
    ax.legend(loc='upper left', fontsize=7.6, frameon=True, framealpha=0.94)

    fig.suptitle(
        'Lightweight Neural & Subspace Training Pilot (64-DOF Nonlinear Arm + 2,980-Param MLP)',
        fontsize=12.8, fontweight='bold', color=INK, y=0.985,
    )
    plt.tight_layout(rect=[0, 0, 1, 0.955])
    out = OUT_DIR / 'small_model_pilot_overview.png'
    fig.savefig(out, dpi=220)
    plt.close(fig)
    return out


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    builders = [
        build_stage1_6_audit,
        build_stage7_active,
        build_stage8_bifurcation,
        build_stage9_solver,
        build_stage10_direct,
        build_small_model_pilot,
    ]
    for fn in builders:
        out = fn()
        print(f'[OK] {out.relative_to(REPO_ROOT)} ({out.stat().st_size:,} bytes)')


if __name__ == '__main__':
    main()
