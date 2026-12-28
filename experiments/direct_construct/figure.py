"""Generate Stage 10 overview figure (direct_overview.png) from verified CSVs.
Layout: 2-row GridSpec (Top: Panels A, B; Bottom: Panels C, D, E).
Requires Hiragino Sans GB.ttc on macOS; ASCII symbols on ticks/math to avoid glyph issues.
"""
import csv
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.gridspec import GridSpec
from matplotlib.ticker import FuncFormatter

HERE = Path(__file__).resolve().parent


def ascii_log_fmt(v, _pos):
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


def setup_font():
    candidates = [
        '/System/Library/Fonts/Hiragino Sans GB.ttc',
        '/System/Library/Fonts/STHeiti Medium.ttc',
        '/System/Library/Fonts/PingFang.ttc',
    ]
    for p in candidates:
        if Path(p).exists():
            font_manager.fontManager.addfont(p)
            prop = font_manager.FontProperties(fname=p)
            plt.rcParams['font.family'] = [prop.get_name(), 'DejaVu Sans']
            break
    plt.rcParams['axes.unicode_minus'] = False
    plt.rcParams['mathtext.fontset'] = 'dejavusans'
    plt.rcParams['font.size'] = 9.5


def read_csv(name):
    with (HERE / name).open(encoding='utf8') as f:
        return list(csv.DictReader(f))


def main():
    setup_font()
    env_rows = read_csv('direct_fixed_envelope.csv')
    onl_rows = read_csv('direct_online_lifecycle.csv')
    sw_rows = read_csv('direct_switching_l3.csv')
    bnd_rows = read_csv('direct_conditioning_boundary.csv')
    van_rows = read_csv('vandermonde_l4.csv')
    rho_rows = read_csv('drift_rho_audit.csv')

    fig = plt.figure(figsize=(16.5, 10.2), dpi=180, facecolor='white')
    gs = GridSpec(2, 6, figure=fig, height_ratios=[1.05, 1.0], hspace=0.36, wspace=0.48,
                  left=0.055, right=0.98, top=0.92, bottom=0.075)

    # ------------------------------------------------------------------
    # Panel A: n=1024 Fixed-Pose A/B/C/D Accuracy & Construct Cost
    # ------------------------------------------------------------------
    axA = fig.add_subplot(gs[0, 0:3])
    topos = ['paired_ring', 'grid_2d', 'expander_d3']
    topo_labels = ['成对环\npaired_ring', '二维网格\ngrid_2d', '3-正则扩展图\nexpander_d3']
    methods = [
        ('B_sampled_subspace', 'B 采样L2 (35全解)', '#64748b'),
        ('C_multiscale_lin',   'C 多尺度线性L3 (0全解)', '#f59e0b'),
        ('C_krylov_mf',        'C Krylov免分解L3 (0全解)', '#eab308'),
        ('D_hybrid_nl',        'D 混合非线性L3 (0全解)', '#0ea5e9'),
        ('D_dual_unroll',      'D 6D对偶展开L3 (0全解)', '#16a34a'),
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
                axA.text(bar.get_x() + bar.get_width() * 0.5, v * 1.18, f'{v:.4f}', ha='center', va='bottom', fontsize=7.5, color='#15803d', fontweight='bold')
            elif m_key == 'C_multiscale_lin' and bi == 2:
                axA.text(bar.get_x() + bar.get_width() * 0.5, v * 1.15, f'{v:.2f}', ha='center', va='bottom', fontsize=7.5, color='#b45309')
    axA.axhline(0.01, color='#dc2626', linestyle='--', linewidth=1.1, label='1% 超额阈值 (0.01)')
    axA.set_yscale('log')
    axA.set_ylim(1e-4, 4.5)
    axA.set_xticks(x_pos)
    axA.set_xticklabels(topo_labels)
    axA.set_ylabel('最大真实超额代价 max_extra (log)')
    axA.set_title('A. n=1024 静态包络 (零回退): C/D 零全维求解构造 vs 精度', fontweight='bold', fontsize=10.5)
    axA.grid(axis='y', linestyle=':', alpha=0.45)
    axA.legend(loc='upper left', ncol=2, fontsize=7.5, frameon=True, framealpha=0.95)
    # Callout box cleanly in top-right whitespace above all bars
    axA.text(0.985, 0.96,
             'expander_d3 (n=1024) 构造耗时:\n'
             'B(采样L2): 895.6 ms (35次全解)\n'
             'C_ms(10D): 6.6 ms (0次全解)\n'
             'D_dual(6D): 0.0 ms (0次全解, 11/11认证<=1%)',
             transform=axA.transAxes, ha='right', va='top', fontsize=7.4,
             bbox=dict(boxstyle='round,pad=0.32', facecolor='#f8fafc', edgecolor='#cbd5e1', alpha=0.96))

    # ------------------------------------------------------------------
    # Panel B: n=1024 expander_d3 Online 400-Step p99/Mean + 98% Switching
    # ------------------------------------------------------------------
    axB = fig.add_subplot(gs[0, 3:6])
    # Show two groups on log scale: (1) 400-step online mean & p99, (2) 98% random switching mean & max
    cats = [
        '在线400步\nA_splu', '在线400步\nA_pcg', '在线400步\nB_L2', '在线400步\nC_lin', '在线400步\nD_L3',
        '98%切换\nA_splu', '98%切换\nA_pcg', '98%切换\nB_cap8', '98%切换\nD_L3',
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
        '400全解', '400全解', '13全解', '141全解', '0全解',
        '100%全解', '48全解', '18全解', '0全解',
    ]
    bx = np.array([0, 1, 2, 3, 4, 5.4, 6.4, 7.4, 8.4])
    bw = 0.36
    c_mean = ['#94a3b8', '#64748b', '#3b82f6', '#f59e0b', '#16a34a', '#94a3b8', '#64748b', '#3b82f6', '#16a34a']
    c_tail = ['#cbd5e1', '#94a3b8', '#93c5fd', '#fcd34d', '#86efac', '#cbd5e1', '#94a3b8', '#93c5fd', '#86efac']
    axB.bar(bx - bw / 2, mean_vals, width=bw, color=c_mean, edgecolor='white', label='单步均值 mean_ms')
    axB.bar(bx + bw / 2, tail_vals, width=bw, color=c_tail, edgecolor='#334155', linewidth=0.5, hatch='///', label='尾延迟 p99 / max_ms')
    axB.axvline(4.7, color='#475569', linestyle='--', linewidth=1.0)
    for i in range(len(bx)):
        top_v = max(mean_vals[i], tail_vals[i])
        is_d = (i in (4, 8))
        lbl = f'{tail_vals[i]:.2f}ms\n({full_calls[i]})' if tail_vals[i] < 10 else f'{tail_vals[i]:.1f}ms\n({full_calls[i]})'
        axB.text(bx[i], top_v * 1.15, lbl, ha='center', va='bottom',
                 fontsize=7.0, fontweight='bold' if is_d else 'normal',
                 color='#15803d' if is_d else '#1e293b')
    axB.set_yscale('log')
    axB.set_ylim(0.2, 1900)
    axB.set_xticks(bx)
    axB.set_xticklabels(cats, fontsize=7.6)
    axB.set_ylabel('单步耗时 ms (log)')
    axB.set_title('B. n=1024 扩展图: 在线400步全生命周期与98%随机切换 (D_L3 零全维求解)', fontweight='bold', fontsize=10.5)
    axB.grid(axis='y', linestyle=':', alpha=0.45)
    axB.legend(loc='upper right', fontsize=7.8, frameon=True, framealpha=0.95)
    axB.text(0.015, 0.96, '在线400步 D_L3: 总计165.5ms (回退0ms)\np99 较B_L2降 18.7x, 较SPLU降 131x',
             transform=axB.transAxes, ha='left', va='top', fontsize=7.5,
             bbox=dict(boxstyle='round,pad=0.3', facecolor='#f0fdf4', edgecolor='#86efac', alpha=0.96))

    # ------------------------------------------------------------------
    # Panel C: Honest Conditioning Failure Boundary (d0 sweep)
    # ------------------------------------------------------------------
    axC = fig.add_subplot(gs[1, 0:2])
    ring_b = [r for r in bnd_rows if r['topo'] == 'paired_ring']
    exp_b = [r for r in bnd_rows if r['topo'] == 'expander_d3']
    kr = [float(r['kappa_diag_H']) for r in ring_b]
    ke = [float(r['kappa_diag_H']) for r in exp_b]
    axC.plot(kr, [float(r['D_extra']) for r in ring_b], 'o-', color='#dc2626', linewidth=1.8, markersize=5, label='ring: D超额代价')
    axC.plot(kr, [float(r['D_cert_gap']) for r in ring_b], 'o--', color='#f87171', linewidth=1.3, markersize=4, label='ring: D认证间隙')
    axC.plot(ke, [float(r['D_extra']) for r in exp_b], 's-', color='#16a34a', linewidth=1.8, markersize=5, label='expander: D超额代价')
    axC.plot(ke, [float(r['D_cert_gap']) for r in exp_b], 's--', color='#86efac', linewidth=1.4, markersize=4, label='expander: D认证间隙')
    axC.plot(kr, [float(r['C_extra']) for r in ring_b], '^-', color='#f59e0b', linewidth=1.3, markersize=4.5, label='ring: C_ms超额代价')
    axC.axhline(0.01, color='#334155', linestyle=':', linewidth=1.1)
    axC.axhspan(1e-5, 0.01, color='#dcfce7', alpha=0.32)
    axC.set_xscale('log')
    axC.set_yscale('log')
    axC.set_xlim(12, 7000)
    axC.set_ylim(1.5e-5, 400)
    axC.set_xlabel('对角预处理条件数 kappa(D^-1 H) [d0: 1.0 -> 0.005]')
    axC.set_ylabel('超额代价 / 2*d0*I 认证间隙 (log)')
    axC.set_title('C. 诚实边界: 弱接地条件数失效 (n=256)', fontweight='bold', fontsize=10.0)
    axC.grid(True, which='major', linestyle=':', alpha=0.45)
    axC.legend(loc='lower right', fontsize=7.0, frameon=True, framealpha=0.92)
    axC.text(14, 0.004, '1%认证区', fontsize=7.4, color='#15803d', fontweight='bold')
    axC.annotate('expander原问题仍准(0.004)\n但1/d0证书松弛至2.04',
                 xy=(3501, 2.04), xytext=(18, 25),
                 arrowprops=dict(arrowstyle='->', color='#15803d', lw=1.0, connectionstyle='arc3,rad=0.12'),
                 fontsize=7.0, color='#166534',
                 bbox=dict(boxstyle='round,pad=0.25', facecolor='#f0fdf4', edgecolor='#86efac', alpha=0.95))

    # ------------------------------------------------------------------
    # Panel D: Reviewer VII.3 — Vandermonde L4 1D Manifold vs Linear Rank
    # ------------------------------------------------------------------
    axD = fig.add_subplot(gs[1, 2:4])
    r1024 = [r for r in van_rows if int(r['n']) == 1024][0]
    eps_labels = ['1e-2', '1e-4', '1e-6', '1e-10', '1e-12\n(数值秩)', '0\n(严格零差)']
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
    axD.plot(dx, svd_ranks, 'o-', color='#dc2626', linewidth=1.8, markersize=5.5, label='固定线性子空间秩 (SVD投影)')
    axD.plot(dx, ey_ranks, 's--', color='#f59e0b', linewidth=1.6, markersize=5, label='任意线性子空间下界 (Eckart-Young)')
    axD.plot(dx, l4_dims, 'D-', color='#16a34a', linewidth=2.2, markersize=5.5, label='L4 原生1D非线性流形 (Cardano)')
    for i, (yv, sv) in enumerate(zip(ey_ranks, svd_ranks)):
        if i == len(dx) - 1:
            axD.text(i - 0.16, sv * 0.95, f'n={sv}', ha='right', va='center', fontsize=8.0, color='#b91c1c', fontweight='bold')
        elif i == len(dx) - 2:
            axD.text(i - 0.14, sv * 1.25, f'{sv}', ha='right', va='bottom', fontsize=7.6, color='#b91c1c')
        else:
            axD.text(i, sv * 1.22, f'{sv}', ha='center', va='bottom', fontsize=7.6, color='#b91c1c')
    axD.set_yscale('log')
    axD.set_ylim(0.65, 2500)
    axD.set_xticks(dx)
    axD.set_xticklabels(eps_labels, fontsize=7.6)
    axD.set_xlabel('目标相对误差阈值 eps (n=1024)')
    axD.set_ylabel('所需决策维数 / 线性秩 (log)')
    axD.set_title('D. 审稿VII.3: Vandermonde L4 1D流形 vs 线性秩', fontweight='bold', fontsize=10.0)
    axD.grid(True, which='major', linestyle=':', alpha=0.45)
    axD.legend(loc='upper left', fontsize=7.1, frameon=True, framealpha=0.95)
    axD.text(0.97, 0.14, 'L4 1D-Cardano (n=1024):\nKKT=1.48e-12, 0.10ms\n零n维矩阵, 内蕴维数恒=1',
             transform=axD.transAxes, ha='right', va='bottom', fontsize=7.3, color='#166534',
             bbox=dict(boxstyle='round,pad=0.25', facecolor='#f0fdf4', edgecolor='#86efac', alpha=0.96))

    # ------------------------------------------------------------------
    # Panel E: Reviewer VII.1 — Stage 8 Empirical rho_k & Recursive Drift Audit
    # ------------------------------------------------------------------
    axE = fig.add_subplot(gs[1, 4:6])
    # Focus on the 3 controllers at amp=0.64 and amp=0.72 (where rho_k > 1 occurs!)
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
    axE.bar(ex - ew, t_dr, width=ew, color='#0ea5e9', label='真实位姿漂移 ||q-q_ref||')
    axE.bar(ex,      d_rec, width=ew, color='#16a34a', label='严格递推上界 D_rec')
    axE.bar(ex + ew, d_nai, width=ew, color='#f59e0b', label='朴素和代理 D_naive')
    axE.axvline(2.5, color='#64748b', linestyle='--', linewidth=0.9)
    for i, rm in enumerate(rmax):
        if rm > 1.001:
            axE.text(ex[i], max(d_rec[i], d_nai[i]) * 1.15, f'rho_max\n={rm:.2f}',
                     ha='center', va='bottom', fontsize=6.9, color='#dc2626', fontweight='bold')
    axE.set_yscale('log')
    axE.set_ylim(7e-4, 2.2)
    axE.set_xticks(ex)
    axE.set_xticklabels([s[2] for s in sel], fontsize=7.6)
    axE.set_ylabel('终端漂移 / 上界 (log)')
    axE.set_title('E. 审稿VII.1: Stage 8 rho_k 与递推漂移界审计', fontweight='bold', fontsize=10.0)
    axE.grid(axis='y', linestyle=':', alpha=0.45)
    axE.legend(loc='upper right', fontsize=6.9, frameon=True, framealpha=0.95)
    axE.text(0.02, 0.96, 'P1恒<=1.0; P2接触切换\n出现rho>1 (最高1.26)\nD_rec严格(9/9), D_naive作代理',
             transform=axE.transAxes, ha='left', va='top', fontsize=6.8, color='#991b1b',
             bbox=dict(boxstyle='round,pad=0.22', facecolor='#fef2f2', edgecolor='#fecaca', alpha=0.96))

    for ax in (axA, axB, axC, axD, axE):
        ax.yaxis.set_major_formatter(FuncFormatter(ascii_log_fmt))
    axC.xaxis.set_major_formatter(FuncFormatter(ascii_log_fmt))

    fig.suptitle('第10阶段: 直接低维构造 (L3/L4) 全生命周期对照、弱接地边界与审稿数学审计',
                 fontsize=13.0, fontweight='bold', y=0.975)

    out_path = HERE / 'direct_overview.png'
    fig.savefig(out_path, dpi=180)
    plt.close(fig)
    print(f'[OK] saved {out_path} ({out_path.stat().st_size} bytes)')


if __name__ == '__main__':
    main()
