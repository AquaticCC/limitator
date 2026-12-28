"""Read-only verification of recorded tests and all serialized controllers."""
from test_pressure import HERE,OLD
from hierarchy import Arm,make_arm,circles
from model import problem,value
import numpy as np
from collections import Counter
import csv

def read(name,n,folder=HERE):
    with (folder/(name+'.csv')).open() as f:
        rows=list(csv.DictReader(f))
    assert len(rows)==n,name
    return rows

def nums(rows,k):
    return np.array([float(i[k]) for i in rows])

def key(r):
    return tuple(map(int,[r['n'],r['m'],r['seed']]))

def controllers():
    subs=read('subspaces',36)
    curves=read('subspace_samples',1476)
    env={key(t):t for t in read('envelopes',36)}
    assert len(env)==36 and len(list((HERE/'interfaces').glob('*.npz')))==36
    assert max(nums(env.values(),'loss_bound'))<1.01e-8
    ref=[t for t in env.values() if int(t['n'])<=128]
    assert sum(nums(ref,'fixed_failed_ends'))==48 and max(nums(ref,'full_cost_error'))<1e-8
    assert len(read('curves',1476))==len(curves)
    widths=[];bounds=[];errors=[]
    for row in subs:
        n,m,seed=key(row)
        path=HERE/'interfaces'/f'n{n}_m{m}_s{seed}.npz'
        with np.load(path,allow_pickle=False) as data:
            B,Z,v,q,b,c,lo,lam=(data[i] for i in ('joint_basis','port_table','speeds',
                    'pose','b','centers','lower','slope'))
        assert np.allclose(q,make_arm(n,seed)) and np.allclose(c,circles(q,m,seed+200))
        assert np.allclose(b,.008 if m<8 else .0015)
        a=Arm(q,c)
        K,D,A,y,*_=problem(q,c)
        assert B.shape==(n,int(row['rank'])) and Z.shape==(int(row['anchors']),B.shape[1])
        assert np.max(abs(B.T@B-np.eye(B.shape[1])))<1e-9
        assert np.linalg.matrix_rank(D@B)==B.shape[1] and abs(y.sum())>1e-6
        assert np.all(np.diff(v)>0) and lam[0]<0<lam[-1]
        X=B@Z.T
        res=max(np.max(abs(y@X)),np.max(abs(A[0]@X-v)),np.max(b[:,None]-A[1:]@X))
        costs=np.sum(X*(K@X),axis=0)+200*np.sum((D@X)**4,axis=0)
        assert res<1e-8 and max(costs)<1+1e-9
        errors.append(res)
        # Recompute support functions from the banded solver, using full physical cost.
        ref=[a.optimum(s,b,backend='band') for s in v]
        assert np.max(abs(np.array([t.lower for t in ref])-lo))<1e-7
        assert np.max(abs(np.array([t.slope for t in ref])-lam))<1e-5
        assert max(abs(t.cost-value(t.x,K,D)) for t in ref)<1e-9
        gaps=np.maximum(costs-lo,0.)
        ub=max(np.maximum(gaps[:-1],gaps[1:])+np.diff(v)*np.maximum(0.,np.diff(lam))/4)
        bounds.append(ub)
        assert ub<=float(row['budget_bound'])+1e-8 and ub<.0100001
        loss=((1-lo[-1])/lam[-1]-(1-lo[0])/lam[0])/(v[-1]-v[0])
        assert abs(loss-float(env[key(row)]['loss_bound']))<1e-10 and loss<1.01e-8
        if m==4:widths.append((seed,n,v[0],v[-1]))
        group=[d for d in curves if key(d)==key(row)]
        assert len(group)==41
        for d in group:
            u=float(d['v'])
            i=np.clip(np.searchsorted(v,u)-1,0,len(v)-2)
            t=(u-v[i])/(v[i+1]-v[i])
            assert -1e-10<=t<=1.+1e-10
            x=B@((1-t)*Z[i]+t*Z[i+1])
            assert abs(a.cost(x)-float(d['cost']))<1e-9 and float(d['extra'])<=ub+1e-8
    for seed in range(20,24):
        part=sorted(r for r in widths if r[0]==seed)
        assert len(part)==6
        assert all(x[2]>z[2] and x[3]<z[3] for x,z in zip(part,part[1:]))
    print('Recomputed 36 stored interfaces and 1476 interpolations, maximum residual and bound',max(errors),max(bounds))
    print('All 20 matched size increments include the preceding velocity interval.')
    for r in read('necessary',36):
        assert int(r['lower'])<=int(r['upper'])
        assert float(r['excess_'+str(int(r['lower'])-1)])>1e-6
    for r in read('tolerances',72):
        assert float(r['bound'])<=float(r['tolerance'])+1e-9

def stress():
    initial=read('pressure',96,OLD)
    ch=read('challenge',96)
    critical=read('critical',96)
    for orig,s,t in zip(initial,ch,critical):
        for k in ('m','seed','factor'):assert orig[k]==s[k]==t[k]
        f=float(orig['full_cost'])
        assert abs(float(t['upper'])-f)<1e-7 and float(t['lower'])<=f+1e-7
        assert s['status'] in ('accept','outside') and (s['status']=='accept')==(f<=1)
        assert float(s['ub'])<=.010001 and float(t['violation'])<1e-8
    assert sum(t['status']=='accept' for t in ch)==48
    print('Boundary 96/96',Counter(i['rank'] for i in ch))
    for t in read('runtime',264):
        assert abs(float(t['tree_cost'])-float(t['band_cost']))<1e-7
        assert float(t['interface_cost'])<=min(1.,float(t['band_cost'])+.01)+1e-7
    for t in read('kernel',18):assert float(t['linear_resid'])<1e-8 and float(t['delta'])<1e-7
    for t in read('motion',15):assert float(t['min_gap'])>0 and float(t['ref_cost_error'])<1e-7
    seq=read('rollout',640)
    assert sum(t['method']=='ranked' for t in seq)==160
    for r in seq:
        assert float(r['gap_before'])>0 and float(r['cost'])<=1+1e-9
        if r['method']!='two':assert float(r['local_extra'])<=.010001
    online=read('online',14400)
    for r in read('online_summary',36):
        data=[t for t in online if all(t[k]==r[k] for k in ['seed','n','cap'])]
        assert list(nums(data,'step'))==list(range(400))
        assert min(nums(data,'gap_after'))>0 and max(nums(data,'cost'))<1+1e-8
        assert max(nums(data,'violation'))<1e-8
        for status in ('reuse','empty','primal','dual','singular'):
            assert sum(t['status']==status for t in data)==int(r[status])
    switch=read('switching',768)
    light=read('switching_light',768)
    for u,w in zip(switch,light):
        assert all(u[k]==w[k] for k in ('n','seed','step','cap'))
        ratio=float(w['v'])/float(u['v'])
        assert 0<ratio<1
        assert max(abs(float(w[k])-ratio*float(u[k])) for k in ('b1','b2','b3','b4'))<1e-9
    for t in online+switch+light:
        assert 0<=int(t['rank_tried'])<=int(t['cap'])
        assert -1e-7<=float(t['extra'])<=float(t['upper'])+1e-7<=.010001
    for group in (online,switch,light):
        four=[t for t in group if t['cap']=='4']
        print(len(four),Counter(i['status'] for i in four))
    print('Recorded checks passed')

if __name__=='__main__':
    controllers()
    stress()
