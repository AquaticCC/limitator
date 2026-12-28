"""Multi-circle rolling kinematics, fixed horizontal task. No physical hardware."""
from pressure import measure
from study import *


def simulate(seed,p,avoid,save=False):
    n=64
    m=4
    dt=.015
    q=make_arm(n,seed)
    centers=circles(q,m,seed+275)
    initial=points(q)[-1]
    normal0=contacts(q,centers)[2]
    frames=[]
    min_gap=np.inf
    peak=tip_err=max_cost_error=0.
    switch=0
    prev=None
    for i in range(401):
        t=i*dt
        c=centers+.047*(1-np.cos(t))*.5*normal0
        dc=.047*np.sin(t)*.5*normal0
        K,D,A,y,gap,norm,idx=problem(q,c)
        D=D[:p]
        if prev is not None: switch+=int((idx!=prev).sum())
        prev=idx
        tip=points(q)[-1]
        goal=initial+[.025*np.sin(t),0]
        v=.025*np.cos(t)+4*(goal[0]-tip[0])
        b=(norm*dc).sum(axis=1)-ALPHA*gap
        min_gap=min(min_gap,np.min(gap));tip_err=max(tip_err,np.linalg.norm(goal-tip))
        if save and i%10==0:
            frames.append(dict(seed=seed,p=p,avoid=avoid,time=t,q=q.copy(),centers=c.copy(),gap=gap.copy()))
        if i==400: break
        # Planner sees only the port matrix and current task, not all joints.
        A0=A if avoid else A[:1]
        G,U=measure(K,A0,y,D)
        T=np.linalg.cholesky(G)
        t0=np.r_[v,b] if avoid else np.array([v])
        if avoid:
            z,cost0,_,_=solve(np.eye(len(G)),T[len(A0):],T[:len(A0)],None,t0)
        else:
            # Only hand equality, no obstacle terms.
            def fun(z):
                w=T[1:]@z
                return z@z+GAMMA*np.sum(w**4), 2*z+4*GAMMA*T[1:].T@(w**3)
            res=minimize(fun,T[0]*v/G[0,0],jac=True,method="SLSQP",
                constraints={'type':'eq','fun':lambda z:T[0]@z-v,'jac':lambda z:T[0]},
                options={'ftol':2e-12})
            assert res.success
            z,cost0=res.x,res.fun
        x=U@np.linalg.solve(T.T,z)
        assert abs(A[0]@x-v)<1e-8 and abs(y@x)<1e-9
        assert abs(value(x,K,D)-cost0)<1e-7
        if avoid:
            assert np.min(A[1:]@x-b)>-1e-8
            if i%40==0:
                ref=solve(K,D,A,y,t0)[1]
                max_cost_error=max(max_cost_error,abs(ref-cost0))
        peak=max(peak,cost0)
        q+=dt*budget(n)*x
    return dict(seed=seed,p=p,avoid=avoid,min_gap=min_gap,peak_cost=peak,tip_error=tip_err,
                reference_error=max_cost_error,nearest_switches=switch),frames


def main():
    rows=[]; frames=[]
    for p in [2,8]:
        for seed in range(100,106):
            for on in [True,False]:
                row,seq=simulate(seed,p,on,seed==100 and p==2)
                print(row,flush=True)
                rows.append(row)
                frames.extend(seq)
        write('movement.csv',rows)
    np.savez_compressed(HERE/'frames.npz',**{k:np.array([a[k] for a in frames]) for k in frames[0]})


if __name__=='__main__':
    main()
