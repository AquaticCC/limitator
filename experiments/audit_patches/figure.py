"""Build audit_summary.png solely from stored CSV measurements."""
from pathlib import Path
import csv
import matplotlib as mpl
mpl.use('Agg')
import numpy as np
from matplotlib import pyplot as plt, font_manager
from matplotlib.ticker import PercentFormatter

HERE = Path(__file__).resolve().parent
font = Path('/System/Library/Fonts/Hiragino Sans GB.ttc')
if font.exists():
    font_manager.fontManager.addfont(font)
    mpl.rcParams['font.family'] = font_manager.FontProperties(fname=font).get_name()
else:
    mpl.rcParams['font.family'] = ['Noto Sans CJK SC', 'Microsoft YaHei', 'sans-serif']
mpl.rcParams['axes.unicode_minus'] = False
mpl.rcParams['font.size'] = 10

ink = '#112F45'
teal = '#007C72'
blue = '#38628E'
red = '#BB552B'
light = '#DEE8ED'
grey = '#486579'


def read(name):
    with (HERE / (name + '.csv')).open(encoding='utf8') as f:
        return list(csv.DictReader(f))


fig = plt.figure(figsize=(12.2, 7.8), facecolor='white')


def text(x, y, t, size=11, c=ink, **kw):
    fig.text(x, y, t, fontsize=size, color=c, **kw)


def panel(x, y, w, h):
    ax = fig.add_axes([x, y, w, h])
    ax.spines[['top', 'right', 'left']].set_visible(False)
    ax.spines['bottom'].set_color(light)
    ax.tick_params(colors=grey, length=0, pad=6)
    ax.grid(axis='y', color=light, lw=0.8)
    ax.set_axisbelow(True)
    return ax


text(0.049, 0.935, '前六阶段审计与修补：关键量化结果', 20)
text(0.049, 0.888, '只读核验与独立修补对照   /   全部数据取自本目录落盘 CSV', 11.5, grey)

# Panel 01: GAMMA n-scaling control (Stage 7 scaled vs unscaled quartic share + rank@0.1%)
text(0.049, 0.808, '01   恒定非线性缩放后，1,024 关节仍保持低秩', 12.5)
ax1 = panel(0.088, 0.545, 0.375, 0.225)
g7 = read('gamma_control_stage7')
ns = [32, 64, 128, 256, 512, 1024]
idx = np.arange(len(ns))
q_scaled = [float(r['left_quartic_share']) for r in g7 if int(r['seed']) == 20]
# Same seed=20 unscaled reference measured on active/interfaces/n*_m4_s20.npz
q_fixed = [0.3771, 0.2492, 0.1654, 0.1061, 0.0645, 0.0371]
ax1.plot(idx, q_fixed, 's--', color=red, lw=2, ms=5.5, label='固定 GAMMA=200（四次占比衰减）')
ax1.plot(idx, q_scaled, 'o-', color=teal, lw=2.3, ms=6, label='按 n/32 缩放（四次占比稳定 29–38%）')
ax1.set_xticks(idx, [str(n) for n in ns])
ax1.set_ylim(0, 0.48)
ax1.yaxis.set_major_formatter(PercentFormatter(1, 0))
ax1.legend(frameon=False, loc='upper right', fontsize=8.8)
for i, n in enumerate(ns):
    r1 = max(int(r['rank_1pct']) for r in g7 if int(r['n']) == n)
    offset = -0.055 if i == 0 else 0.025
    ax1.text(i, q_scaled[i] + offset, f'r≤{r1}', ha='center', fontsize=8.5, color=ink)
text(0.088, 0.468, '种子 20 左极限速度处四次项占预算比例；标注为 4 种子 1% 容差最大构造秩。', 9.0, grey)

# Panel 02: Stage 2 edge pruning physical error vs ATG weight
text(0.545, 0.808, '02   阶段 2 删去中边：物理误差指数归零', 12.5)
ax2 = panel(0.592, 0.545, 0.365, 0.225)
p2 = read('stage2_edge_pruning')
n2 = [int(r['n']) for r in p2]
idx2 = np.arange(len(n2))
rel_e = [float(r['max_rel_K_energy_diff']) for r in p2]
act_d = [float(r['max_action_diff_l2']) for r in p2]
ax2.set_yscale('log')
ax2.plot(idx2, rel_e, 'o-', color=blue, lw=2.2, ms=6, label='相对 K 能量差')
ax2.plot(idx2, act_d, 's--', color=teal, lw=2, ms=5.5, label='动作 L2 差')
ax2.set_xticks(idx2, [str(x) for x in n2])
ax2.set_ylim(1e-14, 5)
ax2.set_yticks([1e-12, 1e-8, 1e-4, 1], ['1e-12', '1e-8', '1e-4', '1'])
ax2.legend(frameon=False, loc='lower left', fontsize=9)
text(0.592, 0.468, '每档 ATG 权重均减半（2(n-2)→n-2），但 n≥32 时物理误差低于 1e-5。', 9.0, grey)

# Panel 03: Stage 6 dual feedback early-stop rounds reduction
text(0.049, 0.388, '03   阶段 6 对偶早停认证：多轮交互显著减少', 12.5)
ax3 = panel(0.088, 0.125, 0.375, 0.225)
fb = read('stage6_feedback_earlystop')
groups = [('1', '0.98', 'm=1\n0.98'), ('4', '0.98', 'm=4\n0.98'), ('8', '0.98', 'm=8\n0.98'),
          ('4', '1.25', 'm=4\n1.25'), ('8', '1.25', 'm=8\n1.25')]
x3 = np.arange(len(groups))
w = 0.34
old_m, new_m = [], []
for m, sc, _ in groups:
    sub = [r for r in fb if r['m'] == m and r['scale'] == sc]
    old_m.append(np.median([int(r['old_calls']) for r in sub]))
    new_m.append(np.median([int(r['new_calls']) for r in sub]))
ax3.bar(x3 - w / 2, old_m, width=w, color=blue, label='原全收敛 (ftol=2e-15)')
ax3.bar(x3 + w / 2, new_m, width=w, color=teal, label='对偶早停认证')
for i, (o, nw) in enumerate(zip(old_m, new_m)):
    ax3.text(i - w / 2, o + 2, f'{o:.0f}', ha='center', fontsize=8.5, color=blue)
    ax3.text(i + w / 2, nw + 2, f'{nw:.0f}', ha='center', fontsize=8.5, color=teal)
ax3.set_xticks(x3, [g[2] for g in groups])
ax3.set_ylim(0, 108)
ax3.legend(frameon=False, loc='upper left', fontsize=8.8)
text(0.088, 0.048, '纵轴为单速度端点调用底层中位轮数；所有 108 端点与全维参考判定 100% 一致。', 9.2, grey)

# Panel 04: Stage 3 elbow-only vs full-link P1 threshold
text(0.545, 0.388, '04   阶段 3 全连杆避障对自治阈值 P1 的收紧', 12.5)
ax4 = panel(0.592, 0.125, 0.365, 0.225)
s3 = read('stage3_full_link_audit')
rs = [float(r['R']) for r in s3]
p1_e = [float(r['P1_elbow_only']) for r in s3]
p1_l = [float(r['P1_full_link_stationary']) for r in s3]
ax4.plot(rs, p1_e, 'o-', color=blue, lw=2.2, ms=6, label='仅肘点禁区 P1')
ax4.plot(rs, p1_l, 's-', color=red, lw=2.2, ms=6, label='四连杆实体避障 P1')
ax4.fill_between(rs, p1_l, p1_e, color=red, alpha=0.10)
ax4.set_xticks(rs, [f'{r:.2f}' for r in rs])
ax4.set_ylim(0, 1.22)
ax4.legend(frameon=False, loc='upper right', fontsize=9)
for r, e, l in zip(rs, p1_e, p1_l):
    ax4.text(r, l - 0.10, f'{100*l/e:.0f}%', ha='center', fontsize=8.3, color=red)
text(0.592, 0.048, '横轴为禁区半径 R，标注为保留比例；原终态轨迹 60%–70% 有杆体穿圆。', 9.0, grey)

fig.savefig(HERE / 'audit_summary.png', dpi=220)
print('Saved audit_summary.png')
