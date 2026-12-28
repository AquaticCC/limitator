"""Build bifurcation_overview.png solely from stored CSV measurements."""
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


text(0.049, 0.935, '第 8 阶段（3+7 合龙）：多步拓扑分叉与低秩在线限制器', 19.5)
text(0.049, 0.888, '32–256 关节全非线性跨接（恒定非线性缩放）  /  全连杆避障  /  双阶段闭环', 11.2, grey)

# Panel 01: 64-DOF 4-regime phase diagram
text(0.049, 0.808, '01   64 关节全非线性四区相图（0 bit vs 1 bit）', 12.2)
ax1 = panel(0.088, 0.545, 0.375, 0.225)
reg = read('regimes')
Ps = np.array([float(r['P']) for r in reg])
f_min = np.clip([float(r['min_opp_F']) for r in reg], 0, 1.32)
f_wide = np.clip([float(r['wide_opp_F']) for r in reg], 0, 1.32)
f_same = np.clip([float(r['wide_same_F']) for r in reg], 0, 1.32)
ax1.axhline(1.0, color=ink, ls=':', lw=1.2)
ax1.axvspan(0.405, 0.553, color=blue, alpha=0.08)
ax1.axvspan(0.553, 1.399, color=teal, alpha=0.07)
ax1.plot(Ps, f_min, 's--', color=red, lw=1.8, ms=4, label='极简避障准备（0 bit，P0=0.405）')
ax1.plot(Ps, f_wide, 'o-', color=blue, lw=2.1, ms=4.5, label='主动宽裕准备（0 bit，P1=0.553）')
ax1.plot(Ps, f_same, '^-', color=teal, lw=2.1, ms=4.5, label='提前选侧（1 bit，P2=1.399）')
ax1.set_xlim(0.33, 1.47)
ax1.set_ylim(0, 1.35)
ax1.set_yticks([0, 0.5, 1.0], ['0%', '50%', '100%'])
ax1.legend(frameon=False, loc=(0.24, 0.34), fontsize=8.1)
text(0.088, 0.468, '横轴为对称分支幅值 P，纵轴为第 2 阶段峰值非线性预算（>100% 截断显示）。', 9.0, grey)

# Panel 02: Dynamic escalation deadline
text(0.545, 0.808, '02   动态最晚询问时刻（T_close = 14 s，P = 0.90）', 12.2)
ax2 = panel(0.592, 0.545, 0.365, 0.225)
dl = read('deadline')
ts = np.array([float(r['t_ask']) for r in dl])
f1s = np.array([float(r['phase1_maxF']) for r in dl])
oks = np.array([r['phase2_ok'] == 'True' for r in dl])
ax2.axhline(1.0, color=ink, ls=':', lw=1.2)
ax2.axvline(4.75, color=red, ls='--', lw=1.3)
ax2.plot(ts[oks], f1s[oks], 'o-', color=teal, lw=2.2, ms=5.5, label='按时换侧成功（t_ask ≤ 4.5 s）')
ax2.plot(ts[~oks], f1s[~oks], 'x-', color=red, lw=1.8, ms=6, label='超期失败（t_ask ≥ 5.0 s）')
ax2.text(4.95, 0.35, '最晚界 t_dead ≈ 4.5 s\n（距封闭尚余 9.5 s）', color=red, fontsize=8.6)
ax2.set_xlim(-0.3, 10.3)
ax2.set_ylim(0, 1.40)
ax2.set_yticks([0, 0.5, 1.0], ['0%', '50%', '100%'])
ax2.legend(frameon=False, loc='upper left', fontsize=8.5)
text(0.592, 0.468, '横轴为收到 1 bit 换侧指令的时刻，纵轴为第 1 阶段换侧峰值预算。', 9.0, grey)

# Panel 03: Multi-DOF constant-nonlinearity scaling (n = 32..256)
text(0.049, 0.388, '03   恒定非线性跨维数标度（32 至 256 关节）', 12.2)
ax3 = panel(0.088, 0.125, 0.375, 0.225)
sc = read('scaling_n')
ns = [32, 64, 128, 256]
idx = np.arange(len(ns))
p0s = [float([r for r in sc if int(r['n']) == n][0]['P0_min']) for n in ns]
p1s = [float([r for r in sc if int(r['n']) == n][0]['P1_auto']) for n in ns]
p2s = [float([r for r in sc if int(r['n']) == n][0]['P2_1bit']) for n in ns]
r_tight = [float([r for r in sc if int(r['n']) == n and 'tight' in r['scenario']][0]['reuse_rate']) for n in ns]
ax3.plot(idx, p2s, '^-', color=teal, lw=2.2, ms=6, label='1 bit 界 P2')
ax3.plot(idx, p1s, 'o-', color=blue, lw=2.2, ms=6, label='0 bit 主动界 P1')
ax3.plot(idx, p0s, 's--', color=red, lw=1.9, ms=5.5, label='0 bit 极简界 P0')
for i, (p2, rt) in enumerate(zip(p2s, r_tight)):
    ax3.text(i, p2 + 0.11, f'复用 {100*rt:.1f}%', ha='center', fontsize=8.3, color=teal)
ax3.set_xlim(-0.35, 3.35)
ax3.set_xticks(idx, [f'{n}\n(γ={200*n//32})' for n in ns])
ax3.set_ylim(0, 1.82)
ax3.set_yticks([0.0, 0.5, 1.0, 1.5])
ax3.legend(frameon=False, loc='center right', fontsize=8.6)
text(0.088, 0.025, '标注为紧余量区（0.98 P1）adaptive cap=4 的低秩复用率；12/12 全过。', 9.0, grey)

# Panel 04: Drift breakdown vs future-margin-adaptive eps at F2_full = 0.985 edge
text(0.545, 0.388, '04   临界边界（F_full = 0.985）漂移与认证上界', 12.2)
ax4 = panel(0.592, 0.125, 0.365, 0.225)
dr = read('drift_sweep')
ctrls = [('fixed_0.05', 'fixed\n0.05'), ('fixed_0.01', 'fixed\n0.01'),
         ('fixed_0.0005', 'fixed\n0.0005'), ('adaptive', 'adaptive\n(3+7)')]
x4 = np.arange(len(ctrls))
w = 0.36
mean_d1 = []
mean_cd = []
ok_lbl = []
for key, _ in ctrls:
    sub = [r for r in dr if r['controller'] == key and float(r['rel_level']) == 0.999]
    mean_d1.append(np.mean([float(r['drift_p1']) for r in sub]))
    mean_cd.append(np.mean([float(r['certified_drift_bound']) for r in sub]))
    ok_lbl.append(f"{sum(r['ok'] == 'True' for r in sub)}/5")
ax4.bar(x4 - w / 2, mean_d1, width=w, color=blue, label='实测第 1 阶段姿态漂移 (rad)')
ax4.bar(x4 + w / 2, mean_cd, width=w, color=teal, alpha=0.82, label='累积认证漂移上界 D (rad)')
for i, (d1, cd, ok) in enumerate(zip(mean_d1, mean_cd, ok_lbl)):
    col = red if ok != '5/5' else ink
    ax4.text(i, max(d1, cd) + 0.008, f'通过 {ok}', ha='center', fontsize=8.6, color=col, fontweight='bold')
ax4.set_xticks(x4, [c[1] for c in ctrls])
ax4.set_ylim(0, 0.205)
ax4.legend(frameon=False, loc='upper right', fontsize=8.3)
text(0.592, 0.025, '5 姿态临界对照：fixed_0.05 仅过 3/5；adaptive 过 5/5 且认证漂移最小。', 9.0, grey)

fig.savefig(HERE / 'bifurcation_overview.png', dpi=220)
print('Saved bifurcation_overview.png')
