"""Matched queries close to the true nonlinear threshold. Independent verification."""
from study import *
from time import perf_counter_ns
import platform, scipy


def measure(K,A,y,D):
    # Returns an actual locked-hand-y Gram matrix by virtual probes, and
    # plant-side witnesses for reconstruction. No basis is sent to planner.
    n=len(K)
    M=np.zeros((n+1,n+1))
    M[:-1,:-1]=K; M[-1,:-1]=M[:-1,-1]=y
    F=np.vstack((A,D))
    U=np.linalg.solve(M,np.vstack((F.T,np.zeros(len(F)))))[:-1]
    return F@U,U


def planner(G,V,b):
    # G and task parameters only. In this experiment rows are independent.
    T=np.linalg.cholesky(G)
    m=len(b)+1
    results=[solve(np.eye(len(G)),T[m:],T[:m],None,np.r_[sgn*V,b])
             for sgn in (-1,1)]
    return results,T


def probe_test(K,A,y,D,V,b):
    G,U=measure(K,A,y,D)
    res,T=planner(G,V,b)
    act=np.linalg.solve(T.T,np.stack([t[0] for t in res],axis=1))
    commands=U@act
    for i,sgn in enumerate([-1,1]):
        x=commands[:,i]
        assert abs(y@x)<1e-9 and abs(A[0]@x-sgn*V)<1e-8 and max(b-A[1:]@x)<1e-8
        assert abs(value(x,K,D)-res[i][1])<1e-7
    return cost(res)


def true_edge(K,D,A,y,V,b):
    lo,hi=0.,1.
    for _ in range(17):
        mid=(lo+hi)*.5
        score=cost(both(K,D,A,y,V*mid,b*mid,False))
        if score>1:
            hi=mid
        else:
            lo=mid
    return (lo+hi)*.5


def main():
    print(platform.platform(),platform.python_version(),np.__version__,scipy.__version__)
    pressure=[]; times=[]
    for m in [1,2,4,8]:
        for seed in range(12):
            K,D,A,y,V,b,*_=sample(64,m,seed+40)
            edge=true_edge(K,D,A,y,V,b)
            for factor in [.999,1.001]:
                v=V*edge*factor; req=b*edge*factor
                truth=cost(both(K,D,A,y,v,req,False))
                assert (truth<=1)==(factor<1)
                rec=hierarchy(K,D,A,y,v,req)
                p,lo,hi=rec[-1]
                assert lo<=truth+1e-6 and truth<=hi+1e-6
                assert (hi<1-1e-7 if truth<1 else lo>1+1e-7)
                pressure.append(dict(m=m,seed=seed+40,true_scale=edge,factor=factor,full_cost=truth,
                                     retained=p,rounds=len(rec),lower=lo,upper=hi))
        write('pressure.csv',pressure)
        print('critical tests',m,len(pressure),flush=True)
    # Warm up. Benchmark complete two-endpoint optimizations including virtual
    # measurement and reconstruction, excluding shared geometry. Time one by one.
    for n in [32,64,128]:
        for p in [2,8]:
            for seed in range(-1,12):
                K,d,A,y,V,b,*_=sample(n,4,seed+80)
                D=d[:p]; V*=.98; b*=.98
                res={}
                for rep in range(4):
                    for meth in (['direct','probe'] if rep%2==0 else ['probe','direct']):
                        t=perf_counter_ns()
                        if meth=='direct':
                            res[meth]=cost(both(K,D,A,y,V,b,False))
                        else:
                            res[meth]=probe_test(K,A,y,D,V,b)
                        res[meth+'_ms']=(perf_counter_ns()-t)/1e6
                    assert abs(res['direct']-res['probe'])<1e-7
                    if seed>=0:
                        times.append(dict(n=n,p=p,seed=seed+80,rep=rep,**res))
            write('timing.csv',times)
            rows=[z for z in times if z['p']==p and z['n']==n]
            print(n,p,*[float(np.median([z[k+'_ms'] for z in rows])) for k in ['direct','probe']],flush=True)


if __name__=='__main__':
    main()
