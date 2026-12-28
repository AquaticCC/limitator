"""Generate crisp 2-panel publication figure (small_model_paper_fig.png) for Paper v2.1 §7.4:
  Panel A: Passive mini-JEPA (1D hand-only / 65D full) vs Active Limitator (2D port)
  Panel B: 3-seed (18 test rollouts) 64-DOF tiny policy 4-way + counterexample loop
"""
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


def load_csv(name):
    with (HERE / name).open('r', encoding='utf8') as f:
        return list(csv.DictReader(f))


def main():
    a1 = load_csv('expA1_minijepa_worldmodel.csv')
    a2 = load_csv('expA2_tiny_policy.csv')

    fig, axes = plt.subplots(1, 2, figsize=(13.2, 4.9), dpi=220)
    fig.patch.set_facecolor('white')

    # -------------------------------------------------------------------------
    # Panel A: Exp A1 - Passive mini-JEPA vs Active Limitator World Model
    # -------------------------------------------------------------------------
    ax = axes[0]
    ns = [30, 80, 160]
    specs = [
        ('Passive-HandOnly-JEPA', C_RUST, 'o--', 'Passive HandOnly (1D, 1.1k p)'),
        ('Passive-Full64-JEPA', C_GOLD, 's-.', 'Passive Full64 (65D, 3.2k p)'),
        ('Active-Limitator-JEPA', C_TEAL, 'D-', 'Active Limitator (2D, 1.2k p)'),
    ]
    for m_name, col, fmt, lbl in specs:
        vals = [float([r for r in a1 if int(r['n_train']) == n and r['method'] == m_name][0]['f2_mae_mean']) for n in ns]
        accs = [100.0 * float([r for r in a1 if int(r['n_train']) == n and r['method'] == m_name][0]['bal_acc_mean']) for n in ns]
        ax.plot(ns, vals, fmt, color=col, lw=2.4, ms=7.2, label=lbl)
        for xi, yi, ac in zip(ns, vals, accs):
            if m_name == 'Active-Limitator-JEPA':
                dy = 0.025 if xi > 30 else -0.055
            else:
                dy = 0.022
            ax.text(xi, max(0.012, yi + dy), f'{ac:.0f}%', ha='center', va='bottom', fontsize=8.1, color=col, fontweight='bold')

    ax.set_xticks(ns)
    ax.set_xticklabels([f'N={n}' for n in ns], fontsize=9.2)
    ax.set_ylim(0.0, 0.65)
    ax.set_xlabel('训练轨迹样本数 N (注: 点旁数值为 3 种子平衡准确率)', fontsize=9.2)
    ax.set_ylabel('二阶段峰值预算预测误差 F2 MAE (越低越好)', fontsize=9.2)
    ax.set_title('A. 被动 mini-JEPA vs 主动 Limitator 世界模型 (64-DOF)', fontsize=11.0, fontweight='bold', color=C_NAVY)
    ax.grid(True, ls='--', alpha=0.35)
    ax.legend(loc='upper right', fontsize=8.1, frameon=True, framealpha=0.95)

    # -------------------------------------------------------------------------
    # Panel B: Exp A2 - 3-seed 64-DOF Tiny Policy Closed-Loop 4-Way Comparison
    # -------------------------------------------------------------------------
    ax = axes[1]
    order = ['Direct-64', 'Filter-64', 'Static-Quad-4', 'Limitator-Pure-ML', 'Limitator-Cert', 'Limitator-Cert-CE']
    short = ['Direct\n64D\n(5.6k)', 'Filter\n64D\n(5.6k)', 'Static\nQuad-4\n(1.5k)', 'Limitator\nPure-ML\n(1.5k)', 'Limitator\nCert\n(1.5k)', 'Limitator\nCert+CE\n(1.5k)']
    by_m = {r['method']: r for r in a2}
    pass_pct = [100.0 * float(by_m[m]['pass_rate']) for m in order]
    viol_or_coll = [max(float(by_m[m]['budget_viol_pct']), float(by_m[m]['coll_pct'])) for m in order]
    gx = np.arange(len(order))
    bw = 0.36

    bar_pass = ax.bar(gx - bw / 2, pass_pct, width=bw, color=C_TEAL, alpha=0.90, label='未见轨迹通过率 (3 种子共 18 轨, %)')
    bar_viol = ax.bar(gx + bw / 2, viol_or_coll, width=bw, color=C_RUST, alpha=0.82, label='最坏预算违约/碰撞步占比 (%)')

    for rect, m in zip(bar_pass, order):
        h = rect.get_height()
        ax.text(rect.get_x() + rect.get_width() / 2, h + 2.2, by_m[m]['pass_trajs'], ha='center', va='bottom', fontsize=8.0, color=C_TEAL, fontweight='bold')
    for rect, v in zip(bar_viol, viol_or_coll):
        if v > 0.5:
            ax.text(rect.get_x() + rect.get_width() / 2, v + 2.2, f'{v:.0f}%', ha='center', va='bottom', fontsize=7.6, color=C_RUST)
        else:
            ax.text(rect.get_x() + rect.get_width() / 2, 2.2, '0%', ha='center', va='bottom', fontsize=7.6, color=C_NAVY, fontweight='bold')

    ax.set_xticks(gx)
    ax.set_xticklabels(short, fontsize=8.0)
    ax.set_ylim(0, 122)
    ax.set_ylabel('比例 (%)', fontsize=9.2)
    ax.set_title('B. 64 自由度极小策略闭环四路对照 + 反例微调 (3 种子)', fontsize=11.0, fontweight='bold', color=C_NAVY)
    ax.grid(True, axis='y', ls='--', alpha=0.35)
    ax.legend(loc='upper left', fontsize=8.0, frameon=True, framealpha=0.95)

    plt.tight_layout()
    out = HERE / 'small_model_paper_fig.png'
    fig.savefig(out, dpi=220)
    plt.close(fig)
    print(f'[OK] Saved {out}')


if __name__ == '__main__':
    main()
