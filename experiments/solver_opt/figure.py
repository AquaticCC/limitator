"""Generate Stage 9 overview figure (solver_overview.png) from verified CSV tables.
Uses Hiragino Sans GB.ttc with ASCII ticks/symbols to avoid missing glyphs on macOS.
"""
from pathlib import Path
import csv
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager

HERE = Path(__file__).resolve().parent

# Match Stage 6-8 house visual style
FONT_PATH = '/System/Library/Fonts/Hiragino Sans GB.ttc'
if Path(FONT_PATH).exists():
    font_manager.fontManager.addfont(FONT_PATH)
    prop = font_manager.FontProperties(fname=FONT_PATH)
    plt.rcParams['font.family'] = prop.get_name()
plt.rcParams['axes.unicode_minus'] = False

C_NAVY = '#112F45'
C_TEAL = '#007C72'
C_BLUE = '#38628E'
C_RUST = '#BB552B'
C_SLATE = '#486579'
C_PALE = '#DEE8ED'
C_GOLD = '#C68B2C'


def load_csv(name):
    with (HERE / name).open('r', encoding='utf8') as f:
        return list(csv.DictReader(f))


def main():
    single = load_csv('topology_single_solve.csv')
    traj = load_csv('topology_trajectories.csv')
    ranks = load_csv('nonbanded_rank.csv')
    switch = load_csv('switching_timing.csv')
    stage8 = load_csv('stage8_fast_compare.csv')

    fig, axes = plt.subplots(2, 2, figsize=(13.6, 9.6), dpi=220)
    fig.patch.set_facecolor('white')

    # =========================================================================
    # Panel A: Matched-load single-pose solve scaling (F*=0.85, n=64..1024)
    # =========================================================================
    ax = axes[0, 0]
    sizes = [64, 256, 512, 1024]

    def mean_by(topo, col):
        out = []
        for n in sizes:
            vals = [float(r[col]) for r in single if int(r['n']) == n and r['topo'] == topo and r[col] != '']
            out.append(float(np.mean(vals)))
        return np.array(out)

    ax.plot(sizes, mean_by('expander_d3', 'splu_ms'), 'o-', color=C_RUST, lw=2.3, ms=6.5, label='full_splu (expander_d3)')
    ax.plot(sizes, mean_by('expander_d3', 'pcg_ms'), 's--', color=C_GOLD, lw=2.0, ms=6.0, label='full_pcg (expander_d3)')
    ax.plot(sizes, mean_by('grid_2d', 'splu_ms'), '^-', color=C_BLUE, lw=1.9, ms=6.0, label='full_splu (grid_2d)')
    ax.plot(sizes, mean_by('paired_ring', 'splu_ms'), 'v-', color=C_SLATE, lw=1.7, ms=5.5, label='full_splu (paired_ring)')
    ax.plot(sizes, mean_by('paired_ring', 'band_ms'), 'd:', color='#6B7C88', lw=1.6, ms=5.0, label='full_band (paired_ring)')
    ax.plot(sizes, mean_by('expander_d3', 'newton_reuse_ms'), 'D-', color=C_TEAL, lw=2.5, ms=6.5, label='online_newton reuse (expander_d3)')

    ax.set_xscale('log', base=2)
    ax.set_yscale('log')
    ax.set_xticks(sizes)
    ax.set_xticklabels([str(s) for s in sizes])
    ax.set_yticks([0.3, 1, 3, 10, 30, 100, 300])
    ax.set_yticklabels(['0.3', '1', '3', '10', '30', '100', '300'])
    ax.set_ylim(0.18, 420)
    ax.set_xlabel('自由度 n (等非线性缩放 gamma(n) = 200 * n/32)')
    ax.set_ylabel('单步求解耗时 (ms, 对数坐标)')
    ax.set_title('A. 匹配高负载单步扩展性 (F* = 0.85)', fontsize=11.5, fontweight='bold', color=C_NAVY)
    ax.grid(True, which='major', ls='--', alpha=0.35)
    ax.legend(loc='upper left', fontsize=7.9, frameon=True, framealpha=0.94)

    exp_splu_1024 = mean_by('expander_d3', 'splu_ms')[-1]
    exp_pcg_1024 = mean_by('expander_d3', 'pcg_ms')[-1]
    exp_newt_1024 = mean_by('expander_d3', 'newton_reuse_ms')[-1]
    ax.annotate(
        f'{exp_splu_1024:.0f} ms (79.1x fill)',
        xy=(1024, exp_splu_1024), xytext=(300, 230),
        fontsize=8.2, color=C_RUST, fontweight='bold',
        arrowprops=dict(arrowstyle='->', color=C_RUST, lw=1.2),
    )
    ax.annotate(
        f'{exp_newt_1024:.2f} ms ({exp_splu_1024/exp_newt_1024:.0f}x SPLU / {exp_pcg_1024/exp_newt_1024:.0f}x PCG)',
        xy=(1024, exp_newt_1024), xytext=(120, 0.21),
        fontsize=8.0, color=C_TEAL, fontweight='bold',
        arrowprops=dict(arrowstyle='->', color=C_TEAL, lw=1.2),
    )

    # =========================================================================
    # Panel B: Spatial fill-in (treewidth) vs certified 1%-tol action rank (n=512)
    # =========================================================================
    ax = axes[0, 1]
    topos = ['chain', 'paired_ring', 'grid_2d', 'expander_d3']
    topo_labels = ['chain\n(w=1)', 'paired_ring\n(w=2)', 'grid_2d\n(w=16)', 'expander_d3\n(w~85)']
    x_pos = np.arange(len(topos))

    fills_512 = [float(np.mean([float(r['fill_ratio']) for r in ranks if int(r['n']) == 512 and r['topo'] == tp])) for tp in topos]
    fills_1024 = [float(np.mean([float(r['fill_ratio']) for r in single if int(r['n']) == 1024 and r['topo'] == tp])) for tp in topos]
    rank_means = [float(np.mean([int(r['rank']) for r in ranks if int(r['n']) == 512 and r['topo'] == tp])) for tp in topos]
    rank_mins = [min(int(r['rank']) for r in ranks if int(r['n']) == 512 and r['topo'] == tp) for tp in topos]
    rank_maxs = [max(int(r['rank']) for r in ranks if int(r['n']) == 512 and r['topo'] == tp) for tp in topos]

    bars = ax.bar(x_pos - 0.16, fills_512, width=0.30, color=C_BLUE, alpha=0.85, label='LU 填充率 n=512')
    bars2 = ax.bar(x_pos + 0.16, fills_1024, width=0.30, color=C_RUST, alpha=0.78, label='LU 填充率 n=1024')
    ax.set_ylabel('SuperLU 填充倍率 (lu.nnz / H.nnz)', color=C_NAVY)
    ax.set_ylim(0, 92)
    ax.set_xticks(x_pos)
    ax.set_xticklabels(topo_labels, fontsize=9.0)
    ax.grid(True, axis='y', ls='--', alpha=0.35)
    for b, v in zip(bars, fills_512):
        ax.text(b.get_x() + b.get_width() / 2, v + 1.4, f'{v:.1f}x', ha='center', va='bottom', fontsize=7.8, color=C_BLUE)
    for b, v in zip(bars2, fills_1024):
        ax.text(b.get_x() + b.get_width() / 2, v + 1.4, f'{v:.1f}x', ha='center', va='bottom', fontsize=7.8, color=C_RUST, fontweight='bold')

    ax2 = ax.twinx()
    ax2.errorbar(
        x_pos, rank_means,
        yerr=[np.array(rank_means) - np.array(rank_mins), np.array(rank_maxs) - np.array(rank_means)],
        fmt='D-', color=C_TEAL, lw=2.3, ms=7.5, capsize=4, label='1% 容差动作子空间秩 (n=512, 4 seeds)',
    )
    ax2.axhspan(3.0, 5.0, color=C_TEAL, alpha=0.10)
    ax2.set_ylabel('认证动作子空间秩 k (目标容差 <= 1%)', color=C_TEAL)
    ax2.set_ylim(0, 12)
    ax2.set_yticks([0, 2, 4, 6, 8, 10, 12])
    for xi, rmin, rmax in zip(x_pos, rank_mins, rank_maxs):
        x_txt = xi - 0.16 if xi == 3 else xi
        y_txt = rmax + 0.65 if xi == 3 else rmax + 0.45
        ax2.text(
            x_txt, y_txt, f'k={rmin}-{rmax}', ha='center', va='bottom',
            fontsize=8.3, color=C_TEAL, fontweight='bold',
            bbox=dict(boxstyle='round,pad=0.18', facecolor='white', edgecolor='none', alpha=0.85),
        )

    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc='upper left', fontsize=8.0, frameon=True, framealpha=0.92)
    ax.set_title('B. 空间割宽膨胀与任务动作低秩性解耦', fontsize=11.5, fontweight='bold', color=C_NAVY)

    # =========================================================================
    # Panel C: n=1024 highload 400-step trajectory mean vs p99 tail latency
    # =========================================================================
    ax = axes[1, 0]
    t_show = ['paired_ring', 'grid_2d', 'expander_d3']
    t_names = ['paired_ring (w=2)', 'grid_2d (w=32)', 'expander_d3 (w~170)']
    methods = [
        ('full_splu', 'splu', 'full_splu', C_RUST),
        ('full_pcg', 'pcg', 'full_pcg', C_GOLD),
        ('online_newton', 'splu', 'online_newt / splu回退', C_BLUE),
        ('online_newton', 'pcg', 'online_newt / pcg回退', C_TEAL),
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
        # Overlay p99 tail latency marker with vertical stem from mean to p99
        for xi, mn, p9 in zip(offs, means, p99s):
            ax.plot([xi, xi], [mn, p9], color=C_NAVY, lw=1.2, alpha=0.8)
            ax.plot(xi, p9, marker='^', color=C_NAVY, ms=5.0)

    # Add dummy legend handle for p99 marker
    ax.plot([], [], marker='^', color=C_NAVY, ls='-', lw=1.1, ms=5.0, label='p99 尾延迟 (三角顶)')
    ax.set_yscale('log')
    ax.set_ylim(0.25, 420)
    ax.set_yticks([0.3, 1, 3, 10, 30, 100, 300])
    ax.set_yticklabels(['0.3', '1', '3', '10', '30', '100', '300'])
    ax.set_xticks(gx)
    ax.set_xticklabels(t_names, fontsize=9.0)
    ax.set_ylabel('单步耗时 (ms, 柱=均值, 三角=p99)')
    ax.set_title('C. n=1024 高负载 400 步轨迹: 均值 vs p99 回退尾延迟', fontsize=11.5, fontweight='bold', color=C_NAVY)
    ax.grid(True, axis='y', ls='--', alpha=0.35)
    ax.legend(loc='upper left', fontsize=7.6, frameon=True, framealpha=0.94, ncol=2)

    # Annotate key expander_d3 numbers cleanly
    ax.text(2 + 1.5 * w_bar, 0.54, '1.08\nms', ha='center', va='center', fontsize=7.0, color='white', fontweight='bold')
    ax.text(2 + 1.5 * w_bar, 27.0, 'p99=23ms', ha='center', va='bottom', fontsize=7.4, color=C_NAVY, fontweight='bold')
    ax.text(2 + 0.5 * w_bar, 168.0, 'p99=143ms', ha='center', va='bottom', fontsize=7.4, color=C_RUST, fontweight='bold')

    # =========================================================================
    # Panel D: Stage 8 bifurcation end-to-end speedup + 98% switching boundary
    # =========================================================================
    ax = axes[1, 1]
    s8_cases = [
        ('S8 n=64\nring(0.985)', 64, 'paired_ring', 'R2_edge_0985'),
        ('S8 n=256\nring(0.985)', 256, 'paired_ring', 'R2_edge_0985'),
        ('S8 n=256\nexp(0.985)', 256, 'expander_d3', 'R2_edge_0985'),
        ('S8 n=512\nexp(0.985)', 512, 'expander_d3', 'R2_edge_0985'),
    ]
    cats = [c[0] for c in s8_cases] + ['Switch 98%\nn=512 exp\n(cap=4)', 'Switch 98%\nn=512 exp\n(cap=8)']
    m_splu, m_pcg, m_slsqp, m_newt = [], [], [], []
    reuse_lbls = []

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
    ax.bar(cx - 1.5 * bw, m_splu, width=bw * 0.90, color=C_RUST, alpha=0.85, label='full_splu')
    ax.bar(cx - 0.5 * bw, m_pcg, width=bw * 0.90, color=C_GOLD, alpha=0.85, label='full_pcg')
    valid_sl = [i for i, v in enumerate(m_slsqp) if not np.isnan(v)]
    ax.bar(cx[valid_sl] + 0.5 * bw, [m_slsqp[i] for i in valid_sl], width=bw * 0.90, color=C_BLUE, alpha=0.85, label='online_slsqp')
    ax.bar(cx + 1.5 * bw, m_newt, width=bw * 0.90, color=C_TEAL, alpha=0.92, label='online_newton (最优回退)')

    ax.axvline(3.5, color=C_SLATE, ls='--', lw=1.2, alpha=0.7)
    ax.text(1.5, 48.0, '阶段 8 极限分叉闭环 (F_full=0.985)', ha='center', va='top', fontsize=8.2, color=C_NAVY, fontweight='bold')
    ax.text(4.5, 48.0, '98% 随机切换边界', ha='center', va='top', fontsize=8.2, color=C_RUST, fontweight='bold')

    for i, (v, rl) in enumerate(zip(m_newt, reuse_lbls)):
        y_off = v * 1.15 if i >= 4 else v * 1.18
        x_off = cx[i] + 1.5 * bw + (0.04 if i < 2 else 0.0)
        ax.text(x_off, y_off, f'r={rl}', ha='center', va='bottom', fontsize=6.9, color=C_TEAL, fontweight='bold')

    ax.set_yscale('log')
    ax.set_ylim(0.16, 62)
    ax.set_yticks([0.2, 0.5, 1, 2, 5, 10, 20, 50])
    ax.set_yticklabels(['0.2', '0.5', '1', '2', '5', '10', '20', '50'])
    ax.set_xticks(cx)
    ax.set_xticklabels(cats, fontsize=7.7)
    ax.set_ylabel('单步平均耗时 (ms, 对数坐标)')
    ax.set_title('D. 阶段 8 闭环集成加速 vs 98% 随机切换缓存边界', fontsize=11.5, fontweight='bold', color=C_NAVY)
    ax.grid(True, axis='y', ls='--', alpha=0.35)
    ax.legend(loc='upper left', bbox_to_anchor=(0.01, 0.91), fontsize=7.4, frameon=True, framealpha=0.94, ncol=2)

    fig.suptitle(
        '阶段 9: 轻量子空间牛顿求解器与非带状耦合图验证 (gamma(n) = 200 * n/32)',
        fontsize=13.5, fontweight='bold', color=C_NAVY, y=0.985,
    )
    plt.tight_layout(rect=[0, 0, 1, 0.955])
    out = HERE / 'solver_overview.png'
    fig.savefig(out, dpi=220)
    plt.close(fig)
    print(f'[OK] Saved {out}')


if __name__ == '__main__':
    main()
