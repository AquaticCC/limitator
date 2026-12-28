"""Scientific summary of the logged experiments."""
import matplotlib as mpl
mpl.use('Agg')
from matplotlib import pyplot as plt, font_manager
from matplotlib.patches import Circle
from study import *

font=Path('/System/Library/Fonts/Hiragino Sans GB.ttc')
if font.exists():
    font_manager.fontManager.addfont(font)
    mpl.rcParams['font.family']=font_manager.FontProperties(fname=font).get_name()
else:
    mpl.rcParams['font.family']=['Noto Sans CJK SC','Microsoft YaHei','sans-serif']
mpl.rcParams['axes.unicode_minus']=False
navy='#142E46'; teal='#007D77'; rust='#B85124'; mid='#456479'; rule='#DBE5ED'; muted='#8AA0B0'
read=lambda name: list(csv.DictReader(open(HERE/name)))
raw=read("queries.csv"); times=read("timing.csv")
fig=plt.figure(figsize=(11.8,6.9),facecolor='white')
def label(x,y,t,size=12,c=navy,**k):
    fig.text(x,y,t,fontsize=size,color=c,**k)
label(.046,.929,'多障碍机械臂  /  什么决定自治判定的维数？',20)
label(.046,.873,'固定 4 个圆形障碍，对照 32、64、128 个独立关节。锁定手端高度，分别改变非线性耦合方向数。',11.5,mid)
label(.046,.785,'01    64 关节运动快照',13)
f=np.load(HERE/'frames.npz')
id1=np.flatnonzero(f['avoid'] & np.isclose(f['time'],3))[0]
id2=np.flatnonzero(~f['avoid'] & np.isclose(f['time'],3))[0]
ax=fig.add_axes([.037,.202,.219,.56]);ax.set_aspect("equal");ax.axis('off')
for j,c in enumerate(f['centers'][id1]):
    ax.add_patch(Circle(c,RADIUS,fc='#F9DACB',ec=rust,lw=1.4,zorder=5))
    ax.text(c[0]+.11,c[1],str(j+1),fontsize=10,color=rust,va='center')
for row,color in [(id2,muted),(id1,teal)]:
    pts=np.vstack(([0,0],points(f['q'][row])))
    ax.plot(*pts.T,color=color,ls='--' if row==id2 else '-',lw=1.5 if row==id2 else 2)
    if row==id1:
        ax.scatter(*pts.T,color=teal,s=6)
        ax.scatter(*pts[[0,-1]].T,color=navy,s=35)
ax.set_xlim(-1,1.24);ax.set_ylim(-.15,3.94)
label(.05,.165,'实线  自主避障',11,teal)
label(.05,.122,'虚线  仅追踪手端',11,mid)
label(.289,.785,'02    精确线性特征空间的维数',13)
ax=fig.add_axes([.32,.245,.271,.45]);ax.set_axisbelow(True)
ns=[32,64,128]
for p,c,mark in [(2,teal,'o'),(8,mid,'s'),(-1,rust,'D')]:
    ys=[int(next(z['rank'] for z in raw if int(z['n'])==n and z['m']=='4' and int(z['p'])==(p if p>0 else n-1))) for n in ns]
    ax.plot(np.arange(3),ys,marker=mark,color=c,linewidth=2,markersize=6)
    for x,y in enumerate(ys):
        ax.annotate(str(y),(x,y),xytext=(0,9 if p!=2 else -17),textcoords='offset points',ha='center',fontsize=10,color=c)
ax.set_xticks(range(3),[str(n)+' 关节' for n in ns])
ax.set_yticks([0,32,64,96,128]);ax.set_xlim(-.26,2.26);ax.set_ylim(-13,142)
ax.grid(axis='y',color=rule);ax.spines[:].set_visible(False);ax.tick_params(length=0,pad=5,labelsize=10,colors=mid)
label(.29,.156,'2 个方向',10.5,teal);label(.386,.156,'8 个方向',10.5,mid);label(.48,.156,'全秩非线性',10.5,rust)
label(.65,.785,'03    64 关节的边界求解耗时',13)
ax=fig.add_axes([.65,.25,.309,.44]);ax.set_xlim(0,9.5);ax.set_ylim(-.55,3.45);ax.axis("off")
for p,y in [(2,2.35),(8,.35)]:
    ax.text(0,y+.8,str(p)+' 个非线性方向',fontsize=11,color=mid)
    for method,dy,c in [('direct',.29,navy),('probe',-.23,teal)]:
        ms=np.median([float(z[method+'_ms']) for z in times if int(z['p'])==p and z['n']=='64'])
        ax.barh(y+dy,ms,height=.34,color=c)
        ax.text(ms+.14,y+dy,f'{ms:.2f}',fontsize=11,color=c,va='center')
label(.65,.156,'全维求解',10.5,navy);label(.751,.156,'响应矩阵法',10.5,teal);label(.87,.156,'中位数 · ms',10,mid)
label(.046,.045,'示例为第 3 秒，关节种子 100。计时含模拟测量、两个速度端点的求解和动作回代，不含共同的几何预处理。',10,mid)
fig.savefig(HERE/'results.png',dpi=170)
