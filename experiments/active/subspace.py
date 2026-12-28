"""Controller synthesis. Only anchors with a large certified value gap get a direction.
Set membership is kept by convex interpolation, not by dropping original terms."""
from atlas import *
from scipy.optimize import minimize


def restrict(a,B):
    # Exact restriction of original cost to the subspace, never dropping a cross link.
    U,V=np.split(B,2)
    W=np.diff(B,axis=0)
    Q=B.T@B+.5*W.T@W+(U-V).T@(a.w[:,None]*(U-V))
    features=np.vstack((U-V,V[:-1]-U[1:]))
    def objective(z):
        f=features@z
        return float(z@Q@z+(GAMMA/4)*np.sum(f**4)), 2*Q@z+GAMMA*features.T@(f**3)
    return a.A@B,objective


def compress(a,b,table,tol=.01):
    speeds=np.array([v for v,x in table])
    ref=np.stack([x.x for v,x in table],axis=1)
    # Whiten each new direction by QR. All columns already satisfy fixed height.
    chosen=[0,len(table)-1]
    extra=np.array([bound(l,r) for l,r in zip(table,table[1:])])
    local=np.maximum(np.r_[extra,0.],np.r_[0.,extra])
    history=[]
    while True:
        B,R=np.linalg.qr(ref[:,chosen],mode='reduced')
        if min(abs(np.diag(R)))<1e-10:raise RuntimeError('dependent anchor')
        A,objective=restrict(a,B)
        commands=[];errors=[]
        for i,(v,refsol) in enumerate(table):
            alpha=(v-speeds[0])/(speeds[-1]-speeds[0])
            # Convex combination of the outermost actions is always a feasible start.
            z=(1-alpha)*R[:,0]+alpha*R[:,1]
            if i in chosen:
                z=R[:,chosen.index(i)]
            elif len(chosen)>2:
                sol=minimize(objective,z,method='SLSQP',jac=True,
                  constraints=[dict(type='eq',fun=lambda t:A[0]@t-v,jac=lambda t:A[0]),
                               dict(type='ineq',fun=lambda t:A[1:]@t-b,jac=lambda t:A[1:])],
                  options={'ftol':1e-12,'maxiter':200})
                if abs(A[0]@sol.x-v)<1e-10 and min(A[1:]@sol.x-b)>-1e-10 and sol.fun<objective(z)[0]:
                    z=sol.x
            x=B@z
            assert max(abs(a.y@x),abs(a.A[0]@x-v),max(b-a.A[1:]@x))<1e-8
            assert abs(objective(z)[0]-a.cost(x))<1e-9
            errors.append(max(0.,a.cost(x)-refsol.cost))
            commands.append(z)
        total=np.array(errors)+local
        history.append((len(chosen),max(total)))
        if max(total)<=tol:break
        new=int(np.argmax(total))
        assert new not in chosen
        chosen.append(new)
    return B,np.array(commands),chosen,history


def run(n,seed,m):
    start=perf_counter()
    q=make_arm(n,seed)
    a=Arm(q,circles(q,m,seed+200))
    b=np.full(m,.008 if m<8 else .0015)
    raw=np.array([v for v,x in a.envelope(b)[0]])
    vs=raw+(raw.mean()-raw)*1e-8
    table,ub=build(a,b,[(z,None) for z in vs],.004)
    B,W,chosen,history=compress(a,b,table)
    ms=1e3*(perf_counter()-start)
    speeds=np.array([v for v,x in table])
    upper=history[-1][1]
    rank=B.shape[1]
    assert rank==np.linalg.matrix_rank(np.diff(B[a.perm.ravel()],axis=0))
    allrows=[]; violation=0
    for v in np.linspace(*vs,41):
        j=np.clip(np.searchsorted(speeds,v)-1,0,len(speeds)-2)
        alpha=(v-speeds[j])/(speeds[j+1]-speeds[j])
        z=W[j]*(1-alpha)+W[j+1]*alpha
        x=B@z
        best=a.optimum(v,b)
        violation=max(violation,abs(a.y@x),abs(a.A[0]@x-v),max(b-a.A[1:]@x),a.cost(x)-1)
        assert violation<1e-8 and a.cost(x)-best.lower<=upper+1e-7
        allrows.append(dict(n=n,m=m,seed=seed,v=v,cost=a.cost(x),optimum=best.cost,extra=a.cost(x)-best.cost))
    np.savez_compressed(HERE/'interfaces'/f'n{n}_m{m}_s{seed}.npz',joint_basis=B,
         port_table=W,speeds=speeds,chosen=chosen,pose=q,b=b,centers=circles(q,m,seed+200),
         lower=np.array([x.lower for v,x in table]),slope=np.array([x.slope for v,x in table]))
    record=dict(n=n,m=m,seed=seed,rank=rank,anchors=len(table),budget_bound=upper,
        worst_sample=max(r['extra'] for r in allrows),violation=violation,build_ms=ms,
        history=' '.join(str(round(float(t[1]),8)) for t in history))
    return record,allrows


if __name__=='__main__':
    (HERE/'interfaces').mkdir(exist_ok=True)
    results=[]; curves=[]
    for n in [32,64,128,256,512,1024]:
        for m in ([4,1,2,8] if n==64 else [4]):
            for seed in [20,21,22,23]:
                row,samples=run(n,seed,m)
                print(n,m,seed,row['rank'],row['budget_bound'],row['worst_sample'],flush=True)
                results.append(row);curves.extend(samples)
            write('subspaces.csv',results)
            write('subspace_samples.csv',curves)
