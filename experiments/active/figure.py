"""Build the overview from the stored measurements only."""
from pathlib import Path
import csv
import matplotlib as mpl
mpl.use('Agg')
import numpy as np
from matplotlib import pyplot as plt, font_manager
from matplotlib.ticker import PercentFormatter
HERE=Path(__file__).resolve().parent
font=Path('/System/Library/Fonts/Hiragino Sans GB.ttc')
if font.exists():
    font_manager.fontManager.addfont(font)
    mpl.rcParams['font.family']=font_manager.FontProperties(fname=font).get_name()
else:
    mpl.rcParams['font.family']=['Noto Sans CJK SC','Microsoft YaHei','sans-serif']
mpl.rcParams['axes.unicode_minus']=False
mpl.rcParams['font.size']=10
ink='#112F45';teal='#007C72';blue='#38628E';red='#BB552B';light='#DEE8ED';grey='#486579'
def read(name):
    with (HERE/(name+'.csv')).open() as f:return list(csv.DictReader(f))
fig=plt.figure(figsize=(12,7.55),facecolor='white')
def text(x,y,t,size=11,c=ink,**kw):fig.text(x,y,t,fontsize=size,color=c,**kw)
def panel(x,y,w,h):
    ax=fig.add_axes([x,y,w,h])
    ax.spines[['top','right','left']].set_visible(False)
    ax.spines['bottom'].set_color(light)
    ax.tick_params(colors=grey,length=0,pad=6)
    ax.grid(axis='y',color=light,lw=.8)
    ax.set_axisbelow(True)
    return ax
text(.049,.932,'多级 Limitator 能把动作限制在多少个方向内？',21)
text(.049,.884,'平面机械臂   /   4 个圆形障碍   /   保留全部非线性跨接   /   手端高度固定，水平速度可变',12,grey)
text(.049,.802,'01    物理关节数增加，动作接口仍为低秩',13)
text(.55,.802,'02    同一速度范围，可能花掉不同的预算',13)
S=read('subspaces')
ax=panel(.096,.535,.367,.227)
ns=np.array([32,64,128,256,512,1024])
idx=np.arange(6)
ax.set_yscale('log',base=2)
ax.set_ylim(2,1800)
ax.set_yticks([4,16,64,256,1024],['4','16','64','256','1024'])
ax.set_xticks(idx,[str(n) for n in ns])
ax.plot(idx,ns-1,'o-',color=blue,lw=2,ms=5)
r=[np.array([int(t['rank']) for t in S if t['m']=='4' and int(t['n'])==n]) for n in ns]
ax.plot(idx,[max(t) for t in r],'o-',color=teal,lw=2,ms=6)
for i,t in enumerate(r):
    if min(t)!=max(t):ax.plot([i,i],[min(t),max(t)],'o-',color=teal,lw=2,ms=5)
ax.text(1.12,390,'原始联合秩  n - 1',color=blue)
ax.text(2.25,6.5,'受限动作秩  3 – 4',color=teal)
text(.097,.456,'横轴为关节数，纵轴为秩（对数刻度）。每组 4 个姿态。',9.6,grey)
ax=panel(.595,.535,.359,.227)
def select(name):return [t for t in read(name) if t['n']=='1024' and t['seed']=='22' and t['m']=='4']
C=select('curves');Q=select('subspace_samples')
def values(C,k):return np.array([float(t[k]) for t in C])
v=values(C,'v')
ax.plot(v,values(C,'single'),color=red,lw=2,label='两端插值')
ax.plot(v,values(C,'opt'),color=ink,lw=2.4,label='完整最优')
ax.plot(v[::2],values(Q,'cost')[::2],'o',color=teal,ms=5,mfc='white',mew=1.5,label='4 个方向')
ax.set_ylim(0,1.07);ax.set_yticks([0,.25,.5,.75,1]);ax.yaxis.set_major_formatter(PercentFormatter(1,0))
ax.set_xticks([-.8,-.6,-.4,-.2,0])
ax.legend(loc='center',bbox_to_anchor=(.51,.88),frameon=False,ncol=3,columnspacing=1,handlelength=1.5,fontsize=9.5,labelcolor=ink)
text(.593,.456,'横轴为手端速度，纵轴为预算占用。1,024 关节，种子 22。',9.6,grey)
text(.049,.373,'03    收紧代价容限，构造出的秩总体上升',13)
text(.55,.373,'04    近极限突变测试中，完整求解更频繁',13)
ax=panel(.096,.128,.367,.198)
tols=read('tolerances')
for i,tol in enumerate([.03,.01,.003,.001]):
    data=[int(t['rank']) for t in (S if tol==.01 else tols) if t['m']=='4' and (tol==.01 or float(t['tolerance'])==tol)]
    for j in sorted(set(data)):
        x=np.arange(data.count(j))-(data.count(j)-1)*.5
        ax.scatter(i+.034*x,np.full(len(x),j),color=teal,s=10)
ax.set_xticks(range(4),['3%','1%','0.3%','0.1%'])
ax.set_ylim(2.5,6.5);ax.set_yticks([3,4,5,6])
text(.097,.055,'横轴为额外代价容限（占总预算），每点代表一次构造。',9.6,grey)
ax=panel(.595,.128,.359,.198)
on=read('online');sw=read('switching')
def rate(data,k):
    s=[t for t in data if t['n'] in ('64','1024') and int(t['cap'])==k]
    return sum(t['status']=='reuse' for t in s)/len(s)
for i,(name,data,k,color) in enumerate([('平滑 · 4',on,4,teal),('突变 · 4',sw,4,red),('突变 · 8',sw,8,blue)]):
    y=rate(data,k)
    ax.bar(i,y,width=.57,color=color)
    ax.text(i,y-.11,f'{y:.1%}',color='white',ha='center',va='center',fontsize=10)
ax.set_xticks(range(3),['平滑 / 4 个方向','突变 / 4 个方向','突变 / 8 个方向'])
ax.set_ylim(0,1.04);ax.set_yticks([0,.25,.5,.75,1]);ax.yaxis.set_major_formatter(PercentFormatter(1,0))
text(.593,.055,'64 和 1,024 关节。纵轴为无需完整求解的比例。',9.6,grey)
fig.savefig(HERE/'overview.png',dpi=180)
