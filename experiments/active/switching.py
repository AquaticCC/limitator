"""Fixed-pose stress: independently switched near-limit requests. No trajectory claim."""
from online import *
from scipy.optimize import brentq

def test(n,seed,steps=48,level=.98):
    q=make_arm(n,seed)
    a=Arm(q,circles(q,4,seed+200))
    rng=np.random.default_rng(5000+seed)
    pools={k:[] for k in (4,8)}
    records=[]
    for i in range(steps):
        v0=(-1)**i*rng.uniform(.06,.22)
        b0=rng.uniform(.004,.035,4)
        def solve(s):
            return a.optimum(s*v0,s*b0,backend='band')
        def residual(s):return solve(s).cost-level
        hi=1./np.sqrt(solve(1.).cost)
        while residual(hi)<0:hi*=2
        factor=brentq(residual,0.,hi,xtol=1e-12)
        v,b=factor*v0,factor*b0
        for cap,pool in pools.items():
            trial,why,rank=reuse(a,pool,v,b,.01)
            if trial is None:
                exact=a.optimum(v,b,backend='band')
                x=exact.x
                gap=max(0.,exact.cost-exact.lower)
                pool.append(x)
                if len(pool)>cap:pool.pop(0)
            else:
                x,gap=trial
            extra=a.cost(x)-level
            viol=max(abs(a.y@x),abs(a.A[0]@x-v),max(b-a.A[1:]@x),a.cost(x)-1)
            assert -1e-7<extra<=gap+1e-7 and gap<=.010001 and viol<1e-8
            records.append(dict(n=n,seed=seed,step=i,cap=cap,v=v,b1=b[0],b2=b[1],b3=b[2],b4=b[3],
                              status=why,rank_tried=rank,extra=extra,upper=gap,resid=viol))
    return records

if __name__=='__main__':
    for level,out in [(.98,'switching.csv'),(.15,'switching_light.csv')]:
        rows=[]
        for n in (64,1024):
            for seed in range(20,24):
                rows+=test(n,seed,level=level)
                write(out,rows)
            for cap in (4,8):
                sub=[r for r in rows if r['n']==n and r['cap']==cap]
                print(level,n,cap,len(sub),sum(r['status']=='reuse' for r in sub),flush=True)
