"""Generate 4-panel summary figure (pilot_overview.png) for the Small-Model Pilot."""
from pathlib import Path
import csv
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager

HERE = Path(__file__).resolve().parent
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
C_GOLD = '#C68B2C'
C_SLATE = '#486579'


def load_csv(name):
    with (HERE / name).open('r', encoding='utf8') as f:
        return list(csv.DictReader(f))


def main():
    a1 = load_csv('expA1_minijepa_worldmodel.csv')
    a2 = load_csv('expA2_tiny_policy.csv')
    b1_tr = load_csv('expB1_subspace_train_trace.csv')
    b2 = load_csv('expB2_noisy_sgd_boundary.csv')

    fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.4), dpi=220)
    fig.patch.set_facecolor('white')

    # -------------------------------------------------------------------------
    # Panel A: Exp A1 - Passive mini-JEPA vs Active Limitator World Model
    # -------------------------------------------------------------------------
    ax = axes[0, 0]
    ns = [30, 80, 160]
    specs = [
        ('Passive-HandOnly-JEPA', C_RUST, 'o--', 'Passive HandOnly (1D, 1.1k p)'),
        ('Passive-Full64-JEPA', C_GOLD, 's-.', 'Passive Full64 (65D, 3.2k p)'),
        ('Active-Limitator-JEPA', C_TEAL, 'D-', 'Active Limitator (2D, 1.2k p)'),
    ]
    for m_name, col, fmt, lbl in specs:
        vals = [float([r for r in a1 if int(r['n_train']) == n and r['method'] == m_name][0]['f2_mae_mean']) for n in ns]
        accs = [100.0 * float([r for r in a1 if int(r['n_train']) == n and r['method'] == m_name][0]['bal_acc_mean']) for n in ns]
        ax.plot(ns, vals, fmt, color=col, lw=2.3, ms=7.0, label=lbl)
        for xi, yi, ac in zip(ns, vals, accs):
            if m_name == 'Active-Limitator-JEPA':
                dy = 0.022 if xi > 30 else -0.052
            else:
                dy = 0.020
            ax.text(xi, max(0.012, yi + dy), f'{ac:.0f}%', ha='center', va='bottom', fontsize=7.8, color=col, fontweight='bold')

    ax.set_xticks(ns)
    ax.set_xticklabels([f'N={n}' for n in ns])
    ax.set_ylim(0.0, 0.64)
    ax.set_xlabel('训练轨迹样本数 N (注: 点旁百分比为平衡准确率)')
    ax.set_ylabel('第二阶段峰值预算预测误差 F2 MAE (越低越好)')
    ax.set_title('A. 实验 A1: 被动 mini-JEPA vs 主动 Limitator 世界模型', fontsize=11.3, fontweight='bold', color=C_NAVY)
    ax.grid(True, ls='--', alpha=0.35)
    ax.legend(loc='upper right', fontsize=7.9, frameon=True, framealpha=0.94)

    # -------------------------------------------------------------------------
    # Panel B: Exp A2 - 4-Way Tiny Closed-Loop Policy on 64-DOF Arm
    # -------------------------------------------------------------------------
    ax = axes[0, 1]
    order = ['Direct-64', 'Filter-64', 'Static-Quad-4', 'Limitator-Pure-ML', 'Limitator-Cert', 'Limitator-Cert-CE']
    short = ['Direct\n64D\n(5.6k)', 'Filter\n64D\n(5.6k)', 'Static\nQuad-4\n(1.5k)', 'Limitator\nPure-ML\n(1.5k)', 'Limitator\nCert\n(1.5k)', 'Limitator\nCert+CE\n(1.5k)']
    by_m = {r['method']: r for r in a2}
    pass_pct = [100.0 * float(by_m[m]['pass_rate']) for m in order]
    viol_or_coll = [max(float(by_m[m]['budget_viol_pct']), float(by_m[m]['coll_pct'])) for m in order]
    gx = np.arange(len(order))
    bw = 0.36
    bar_pass = ax.bar(gx - bw / 2, pass_pct, width=bw, color=C_TEAL, alpha=0.90, label='未见测试轨迹通过率 (%)')
    bar_viol = ax.bar(gx + bw / 2, viol_or_coll, width=bw, color=C_RUST, alpha=0.82, label='最坏违约/碰撞步占比 (%)')

    for rect, m in zip(bar_pass, order):
        h = rect.get_height()
        ax.text(rect.get_x() + rect.get_width() / 2, h + 2.0, by_m[m]['pass_trajs'], ha='center', va='bottom', fontsize=8.0, color=C_TEAL, fontweight='bold')
    for rect, v in zip(bar_viol, viol_or_coll):
        if v > 0.5:
            ax.text(rect.get_x() + rect.get_width() / 2, v + 2.0, f'{v:.0f}%', ha='center', va='bottom', fontsize=7.5, color=C_RUST)
        else:
            ax.text(rect.get_x() + rect.get_width() / 2, 2.0, '0%', ha='center', va='bottom', fontsize=7.5, color=C_NAVY, fontweight='bold')

    ax.set_xticks(gx)
    ax.set_xticklabels(short, fontsize=7.8)
    ax.set_ylim(0, 118)
    ax.set_ylabel('比例 (%)')
    ax.set_title('B. 实验 A2: 64 自由度极小策略网络闭环四路对照', fontsize=11.3, fontweight='bold', color=C_NAVY)
    ax.grid(True, axis='y', ls='--', alpha=0.35)
    ax.legend(loc='upper left', fontsize=8.0, frameon=True, framealpha=0.94)

    # -------------------------------------------------------------------------
    # Panel C: Exp B1 - Certified Dynamic-Rank Subspace NN Training (Regime Shift)
    # -------------------------------------------------------------------------
    ax = axes[1, 0]
    m_specs = [
        ('Full-Adam', C_NAVY, '-', 'Full-Adam (d=2980)'),
        ('Static-LowRank', C_RUST, '--', 'Static-LowRank (k=12 冻结)'),
        ('Blind-LowRank', C_GOLD, '-.', 'Blind-LowRank (k=12 盲刷新)'),
        ('Certified-Limitator-GN', C_TEAL, '-', 'Certified-Limitator-GN (k=12, 41%复用)'),
    ]
    for m_name, col, ls, lbl in m_specs:
        sub = [r for r in b1_tr if r['method'] == m_name]
        st = [int(r['step']) for r in sub]
        vm = [float(r['val_mse']) for r in sub]
        lw = 2.5 if m_name == 'Certified-Limitator-GN' else 1.8
        ax.plot(st, vm, ls=ls, color=col, lw=lw, label=lbl)

    ax.axvline(150, color=C_SLATE, ls=':', lw=1.4)
    ax.text(153, 0.42, 'Step 150: 任务分布突变', fontsize=8.2, color=C_SLATE, fontweight='bold')
    ax.set_yscale('log')
    ax.set_ylim(2e-3, 0.7)
    ax.set_yticks([0.003, 0.01, 0.03, 0.1, 0.3])
    ax.set_yticklabels(['0.003', '0.01', '0.03', '0.1', '0.3'])
    ax.set_xlabel('训练步数 (3 层非线性 MLP, d = 2,980 参数)')
    ax.set_ylabel('验证集 MSE (对数坐标)')
    ax.set_title('C. 实验 B1: 事件触发认证动态低秩神经网络训练 (248x 降维)', fontsize=11.3, fontweight='bold', color=C_NAVY)
    ax.grid(True, ls='--', alpha=0.35)
    ax.legend(loc='lower left', fontsize=7.7, frameon=True, framealpha=0.94)

    # -------------------------------------------------------------------------
    # Panel D: Exp B2 - Honest Noisy Mini-Batch SGD Boundary
    # -------------------------------------------------------------------------
    ax = axes[1, 1]
    labels_b2 = [f"bs={r['batch_size']}\nnoise={float(r['label_noise']):.2f}" for r in b2]
    reuse_b2 = [float(r['reuse_pct']) for r in b2]
    eta_b2 = [100.0 * float(r['mean_orth_eta']) for r in b2]
    bx = np.arange(len(b2))

    bars_r = ax.bar(bx - 0.18, reuse_b2, width=0.34, color=C_TEAL, alpha=0.88, label='k=12 子空间认证复用率 (%)')
    bars_e = ax.bar(bx + 0.18, eta_b2, width=0.34, color=C_RUST, alpha=0.82, label='正交梯度残留能量均值 eta (%)')
    ax.axhline(12.0, color=C_NAVY, ls='--', lw=1.2, label='认证阈值 tau = 12%')

    for rect, v in zip(bars_r, reuse_b2):
        ax.text(rect.get_x() + rect.get_width() / 2, v + 1.5, f'{v:.1f}%', ha='center', va='bottom', fontsize=7.8, color=C_TEAL, fontweight='bold')
    for rect, v in zip(bars_e, eta_b2):
        ax.text(rect.get_x() + rect.get_width() / 2, v + 1.5, f'{v:.0f}%', ha='center', va='bottom', fontsize=7.6, color=C_RUST)

    ax.set_xticks(bx)
    ax.set_xticklabels(labels_b2, fontsize=8.3)
    ax.set_ylim(0, 62)
    ax.set_ylabel('比例 (%)')
    ax.set_title('D. 实验 B2: 诚实边界 — 小批量随机梯度噪声下的缓存失效', fontsize=11.3, fontweight='bold', color=C_NAVY)
    ax.grid(True, axis='y', ls='--', alpha=0.35)
    ax.legend(loc='upper left', fontsize=7.8, frameon=True, framealpha=0.94)

    fig.suptitle(
        '小模型与神经网络训练快速实证原型 (64-DOF 非线性臂 + 2,980 参数 MLP)',
        fontsize=13.3, fontweight='bold', color=C_NAVY, y=0.985,
    )
    plt.tight_layout(rect=[0, 0, 1, 0.955])
    out = HERE / 'pilot_overview.png'
    fig.savefig(out, dpi=220)
    plt.close(fig)
    print(f'[OK] Saved {out}')


if __name__ == '__main__':
    main()
