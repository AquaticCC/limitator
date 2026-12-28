"""Plot independently computed CSV data. Requires matplotlib and a CJK font."""
import csv
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
from matplotlib import font_manager
from matplotlib import pyplot as plt
from matplotlib.patches import Rectangle
from experiment import OUT
font=Path('/System/Library/Fonts/Hiragino Sans GB.ttc')
if font.exists():
    font_manager.fontManager.addfont(font)
    plt.rcParams['font.family']=font_manager.FontProperties(fname=font).get_name()
else:
    plt.rcParams['font.family']=['Noto Sans CJK SC','Microsoft YaHei','sans-serif']
def data(name):
    with (OUT/name).open() as f:
        return [r for r in csv.DictReader(f) if r['n']=='64']
levels=data('levels.csv')
def row(graph,task,strategy='fit'):
    return next(r for r in levels if r['graph']==graph and r['strategy']==strategy and r['task']==task)
dark='#132F45'; muted='#456077'; green='#057B72'; orange='#BC5227'; line='#D9E5EB'
fig=plt.figure(figsize=(11,6.5),facecolor='white')
fig.text(.055,.937,'64 关节机械臂  /  自治判断需要覆盖多少关节？',fontsize=19,color=dark)
fig.text(.055,.875,'各组 4,000 个任务。两种工作负载使用相同的分级策略，比较判断时纳入子问题的平均关节数。',fontsize=11,color=muted)
ax=fig.add_axes([.165,.51,.75,.28])
gs=['chain','sparse','paired']
for i,g in enumerate(gs):
    y=2-i
    a,b=[float(row(g,t)['mean_scope']) for t in ['broad','boundary']]
    ax.plot([a,b],[y,y],color=line,lw=4,zorder=1)
    for x,c,shift,ha,marker in [(a,green,-1.8,'right','o'),(b,orange,1.8,'left','D')]:
        ax.scatter([x],[y],s=75,c=c,marker=marker,zorder=2)
        ax.text(x+shift,y,f'{x:.1f}',ha=ha,va='center',fontsize=12,color=c)
ax.set_yticks([2,1,0],['仅相邻','8 条跨接','32 条跨接'])
ax.set_xticks(range(0,65,8))
ax.set_xlim(0,68);ax.set_ylim(-.45,2.5)
ax.tick_params(length=0,pad=10,labelsize=11,colors=muted)
ax.spines[:].set_visible(False)
ax.set_axisbelow(True)
ax.grid(axis='x',color='#EAF0F4')
ax.scatter([],[],color=green,label='普通任务',s=58)
ax.scatter([],[],color=orange,label='临界任务',s=58,marker='D')
ax.legend(frameon=False,loc='upper right',ncol=2,bbox_to_anchor=(1,1.23),fontsize=11,labelcolor=dark)
fig.text(.055,.367,'32 条跨接时，先协调哪些关节？',color=dark,fontsize=15)
fig.text(.055,.31,'每格为连续 4 个关节，数字为模块编号。弧线连接成对耦合的模块。',fontsize=11,color=muted)
ax=fig.add_axes([.056,.125,.886,.167])
ax.set_xlim(0,16);ax.set_ylim(-.52,2.75);ax.axis('off')
order=list(map(int,row('paired','broad')['block_order'].split()))
for j in range(8):
    t=np.linspace(0,1,120)
    ax.plot(j+.5+8*t,.85+1.75*np.sin(np.pi*t),color=green if j in [0,2,7] else line,lw=1.25)
for j in range(16):
    k=order.index(j+1)
    color=dark if k<1 else green if k<6 else '#E5EEF3'
    ax.add_patch(Rectangle((j+.03,0),.94,.86,fc=color,ec='none'))
    ax.text(j+.5,.43,str(j+1),fontsize=11,ha='center',va='center',color='white' if k<6 else muted)
for x,caption in [(.055,'第 1 级  /  4 关节'),(.31,'第 2 级增至 24 关节'),(.62,'后续按需扩大至 40、48、56、64 关节')]:
    fig.text(x,.078,caption,color=muted if x>.6 else dark if x<.2 else green,fontsize=11)
fig.text(.055,.018,'覆盖范围指详细求解规模。各级仍依赖全臂几何摘要，图中数字不代表传感器数量。',color=muted,fontsize=9)
plt.savefig(OUT/'coverage.png',dpi=160)
