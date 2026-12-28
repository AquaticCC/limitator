"""Event-triggered reuse. Audit solutions never feed the cache or acceptance test."""
from subspace import Arm,restrict,make_arm,points,circles,contacts,budget,ALPHA,write,minimize
from scipy.optimize import nnls
import numpy as np
from time import perf_counter

def certificate(a,x,v,b):
    # Any sign-valid multipliers give a bound. Choose the tightest for
    # the quadratic minorant F(z) >= F(x)+g.(z-x)+||z-x||^2.
    M=a.rows
    slack=M@x-np.r_[0.,v,b]/a.scale
    g=a.system(x)[0]
    G=M@M.T
    rhs=M@g-2*slack
    Z=np.linalg.solve(G[:2,:2],np.column_stack([rhs[:2],G[:2,2:]]))
    S=G[2:,2:]-G[2:,:2]@Z[:,1:]
    L=np.linalg.cholesky((S+S.T)*.5)
    mu=nnls(L.T,np.linalg.solve(L,rhs[2:]-G[2:,:2]@Z[:,0]))[0]
    lam=np.r_[Z[:,0]-Z[:,1:]@mu,mu]
    err=g-M.T@lam
    return max(0.,float(lam@slack+.25*(err@err)))

def reuse(a,pool,v,b,tol):
    if not pool:return None,'empty',0
    X=np.column_stack(pool)
    X-=np.outer(a.y,a.y@X)
    U,s,_=np.linalg.svd(X,full_matrices=False)
    B=U[:,s>1e-9]
    rank=B.shape[1]
    A,fun=restrict(a,B)
    if np.linalg.norm(A[0])<1e-9:return None,'singular',rank
    z=A[0]*(v/(A[0]@A[0]))
    if rank>1:
        result=minimize(fun,z,method='SLSQP',jac=True,
            constraints=[dict(type='eq',fun=lambda t:A[0]@t-v,jac=lambda t:A[0]),
                         dict(type='ineq',fun=lambda t:A[1:]@t-b,jac=lambda t:A[1:])],
            options={'ftol':1e-10,'maxiter':25})
        z=result.x
    x=B@z
    if not np.all(np.isfinite(x)) or max(abs(a.y@x),abs(a.A[0]@x-v),max(b-a.A[1:]@x))>1e-9 or a.cost(x)>1:
        return None,'primal',rank
    gap=certificate(a,x,v,b)
    if not np.isfinite(gap) or gap>tol:return None,'dual',rank
    return (x,gap),'reuse',rank

def run(n,seed,cap,steps=400,dt=.015,tol=.01):
    q=make_arm(n,seed)
    qref=q.copy()
    c=circles(q,4,seed+275)
    tip0=points(q)[-1]
    norm0=contacts(q,c)[2]
    pool=[]; rows=[]
    for i in range(steps):
        t=i*dt
        centers=c+.047*(1-np.cos(t))*.5*norm0
        dc=.047*np.sin(t)*.5*norm0
        goal=tip0+[.025*np.sin(t),0.]
        def params(state):
            a=Arm(state,centers)
            tip=points(state)[-1]
            v=.025*np.cos(t)+4*(goal[0]-tip[0])
            b=(a.normal*dc).sum(axis=1)-ALPHA*a.gap
            return a,v,b
        a,v,b=params(q)
        start=perf_counter()
        trial,why,rank=reuse(a,pool,v,b,tol)
        if trial is None:
            sol=a.optimum(v,b,backend='band')
            assert sol.cost<=1 and sol.violation<1e-8
            x=sol.x
            gap=max(0.,sol.cost-sol.lower)
            pool.append(x)
            pool=pool[-cap:]
        else:
            x,gap=trial
        ms=(perf_counter()-start)*1000
        # Shadow baseline at the SAME state, solely for audit.
        start=perf_counter()
        audit=a.optimum(v,b,backend='band')
        ref_ms=(perf_counter()-start)*1000
        extra=a.cost(x)-audit.cost
        violation=max(abs(a.y@x),abs(a.A[0]@x-v),max(b-a.A[1:]@x),a.cost(x)-1)
        assert violation<1e-8 and extra<=gap+1e-7 and gap<=tol+1e-8
        # Separate trajectory of fully optimized controller for pose drift.
        arm,vel,bounds=params(qref)
        qref+=dt*budget(n)*arm.optimum(vel,bounds,backend='band').x
        q+=dt*budget(n)*x
        tip=points(q)[-1]
        tracking=np.linalg.norm(tip-tip0-[.025*np.sin(t+dt),0.])
        gap_after=min(contacts(q,c+.047*(1-np.cos(t+dt))*.5*norm0)[1])
        rows.append(dict(n=n,seed=seed,cap=cap,step=i,status=why,rank_tried=rank,
                    cost=a.cost(x),extra=extra,upper=gap,violation=violation,
                    tracking=tracking,gap_after=gap_after,drift=np.linalg.norm(q-qref),ms=ms,ref_ms=ref_ms))
    return rows

def report(rows):
    def vals(k):return np.array([r[k] for r in rows])
    counts={k:sum(vals('status')==k) for k in ('empty','singular','primal','dual','reuse')}
    return dict(n=rows[0]['n'],seed=rows[0]['seed'],cap=rows[0]['cap'],steps=len(rows),**counts,
        worst_extra=max(vals('extra')),max_bound=max(vals('upper')),resid=max(vals('violation')),
        peak_error=max(vals('tracking')),min_gap=min(vals('gap_after')),peak_drift=max(vals('drift')),
        mean_ms=np.mean(vals('ms')),mean_ref_ms=np.mean(vals('ref_ms')))

if __name__=='__main__':
    data=[];stats=[]
    for cap in [4,1,2,8]:
        for n in ([32,64,128,256,512,1024] if cap==4 else [64,1024]):
            for seed in range(100,103):
                rows=run(n,seed,cap)
                data+=rows
                stats.append(report(rows))
                print(cap,n,seed,stats[-1]['reuse'],stats[-1]['min_gap'],stats[-1]['mean_ms'],flush=True)
            write('online_summary.csv',stats)
        write('online.csv',data)
