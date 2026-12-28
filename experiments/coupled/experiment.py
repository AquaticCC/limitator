"""Run with python3 -B experiment.py. Rewrites only the local result CSVs."""
from pathlib import Path
import csv
import numpy as np
from arm import points, posture, jac, metric, budget, response, limit, independent, bounds, command, three, three_probes

OUT=Path(__file__).resolve().parent
BLOCK=4
COST=4
GUARD=1e-9
GRAPHS=('chain','sparse','paired')


def write(name,rows):
    with (OUT/name).open('w',newline='') as fp:
        tab=csv.DictWriter(fp,fieldnames=rows[0].keys())
        tab.writeheader()
        tab.writerows(rows)


def cases(n,K,count,seed):
    rng=np.random.default_rng(seed)
    V=rng.uniform(.02,.35,(count,20))
    broad=rng.uniform(0.,.18,V.shape)
    near_delta=rng.choice([-1.,1.],V.shape)*.002
    q=[posture(n,rng) for _ in range(count)]
    J=np.array([jac(x) for x in q])
    truth=np.array([independent(j,K,v,budget(n)) for j,v in zip(J,V)])
    reduced=np.array([limit(response(j,K),v,budget(n)) for j,v in zip(J,V)])
    assert np.isfinite(truth).all() and np.max(abs(truth-reduced))<GUARD
    # Stress cases are separate from fitting. Negative b permits inward motion.
    return J,V,broad,truth,truth+near_delta,np.max(abs(truth-reduced))


def indices(order):
    return (BLOCK*np.array(order)[:,None]+np.arange(BLOCK)).ravel()


def envelopes(data,K,order):
    J,V,_,truth,_,_=data
    idx=indices(order)
    lo,hi=np.array([bounds(j,K,idx,v,budget(len(K))) for j,v in zip(J,V)]).transpose(1,0,2)
    assert (lo<=truth+GUARD).all() and (hi>=truth-GUARD).all()
    return lo,hi


def unresolved(lo,hi,b):
    return (b>=lo-GUARD)&(b<=hi+GUARD)


def fit_order(train,K):
    """Greedy block selection on training only. Full dimension is always fallback."""
    used=[]
    pending=np.ones_like(train[2],dtype=bool)
    while len(used)<len(K)//BLOCK:
        best=None
        for j in range(len(K)//BLOCK):
            if j in used:
                continue
            lo,hi=envelopes(train,K,used+[j])
            mask=unresolved(lo,hi,train[2])&pending
            key=(mask.sum(),np.mean(hi-lo),j)
            if best is None or key<best[0]:
                best=key,mask
        used.append(best[0][2])
        pending=best[1]
    return used


def make_levels(data,K,order):
    levels=[envelopes(data,K,order[:i]) for i in range(1,len(order)+1)]
    for (a,b),(c,d) in zip(levels,levels[1:]):
        assert (a<=c+GUARD).all() and (d<=b+GUARD).all()
    return levels


def fit_schedule(levels,request,cost):
    """DAG shortest path, subject to full final fallback and given order."""
    m=len(levels)
    dp={0:(0.,[])}
    for j in range(1,m+1):
        # Freezing fewer joints enlarges the inner set; adding edge penalties
        # shrinks the outer set. Thus the unresolved sets are nested.
        dp[j]=min((dp[i][0]+(cost+BLOCK*(j-i))*(1 if i==0 else
                   unresolved(*levels[i-1],request).mean()),dp[i][1]+[j])
                  for i in range(j))
    return dp[m][1]


def assess(levels,b,truth,stages):
    pending=np.ones_like(b,dtype=bool)
    accept=np.zeros_like(pending)
    reached=np.zeros_like(b)
    rounds=np.zeros_like(b)
    for j in stages:
        lo,hi=levels[j-1]
        rounds+=pending
        reached[pending]=j*BLOCK
        accept|=pending&(b<lo-GUARD)
        pending&=unresolved(lo,hi,b)
    assert not pending.any() and np.array_equal(accept,b<=truth)
    return dict(mean_scope=reached.mean(),mean_rounds=rounds.mean(),
                full_pct=100*np.mean(reached==BLOCK*len(levels)),
                mean_pass_scope=reached[accept].mean(),
                mean_cost=(reached+COST*rounds).mean())


def kkt_check(data,K):
    """Explicit full joint minimization at both velocity endpoints."""
    Js,V,b,truth,_,_=data
    maximum=0.
    for j,vv,bb,ref in zip(Js,V,b,truth):
        for v,d,t in zip(vv[:3],bb[:3],ref[:3]):
            spent=[]
            for vx in (-v,v):
                u=command(j,K,[vx,0],d)
                assert np.max(abs(j[:2]@u-[vx,0]))<1e-9 and j[2]@u>=d-1e-9
                spent.append(u@K@u)
            assert (max(spent)<=budget(len(K))**2)==(t>=d)
            maximum=max(maximum,max(spent))
    return maximum


def nonlinear(n,K,seed,avoid=True,groups=None,reserve=0.):
    """Continuous hand oscillation and a moving disk. Use its right tangent.
    Recompute the full constrained velocity command at each sampled pose."""
    q=posture(n,np.random.default_rng(seed))
    start=points(q)
    mid=n//2-1
    h=start[-1].copy()
    e=start[mid].copy()
    # Static initial radius .15, initial tangent lies .015 left of elbow.
    dt=.01
    peak=tip_err=0.
    gap=np.inf
    active=0
    maxu=np.zeros(n)
    scopes=[]
    for k in range(601):
        t=k*dt
        p=points(q)
        desired=h+np.array([.07*np.sin(t),0])
        v=np.array([.07*np.cos(t),0])+4*(desired-p[-1])
        wall=e[0]-.015+.045*np.sin(.9*t)
        gap=min(gap,p[mid,0]-wall)
        tip_err=max(tip_err,np.linalg.norm(p[-1]-desired))
        if k==600:
            break
        b=.045*.9*np.cos(.9*t)-3*(p[mid,0]-wall)
        J=jac(q)
        if groups is None:
            u=command(J,K,v,b if avoid else -np.inf)
            scopes.append(n)
        else:
            # At run time the hand command is known. Test a witness for the
            # actual request, not for the entire velocity envelope.
            for idx in groups:
                Kss=K[np.ix_(idx,idx)]
                Js=J[:,idx]
                if np.linalg.matrix_rank(Js)<3:
                    continue
                sub=command(Js,Kss,v,b)
                if sub@Kss@sub<=((1-reserve)*budget(n))**2+1e-13 or (len(idx)==n and sub@Kss@sub<=budget(n)**2):
                    u=np.zeros(n)
                    u[idx]=sub
                    scopes.append(len(idx))
                    break
            else:
                raise RuntimeError('No group can serve this command')
            assert np.linalg.norm(J[:2]@u-v)<1e-8 and J[2]@u>=b-1e-8
        peak=max(peak,np.sqrt(u@K@u)/budget(n))
        if abs(J[2]@u-b)<1e-8:
            active+=1
        maxu=np.maximum(maxu,np.abs(u))
        q+=dt*u
    return dict(tip_error=tip_err,gap=gap,peak_budget_ratio=peak,active=active,
                joints=int((maxu>1e-7).sum()),mean_scope=np.mean(scopes),max_scope=max(scopes))


def main():
    checks=[]; schedules=[]; motions=[]
    for n in (32,64):
        # Check every column against central differences.
        q=posture(n,np.random.default_rng(30))
        def f(q):
            p=points(q)
            return np.r_[p[-1],p[n//2-1,0]]
        Jfd=np.array([(f(q+d)-f(q-d))/2e-6 for d in np.eye(n)*1e-6]).T
        assert np.max(abs(jac(q)-Jfd))<5e-9
        assert np.linalg.matrix_rank(jac(np.zeros(n)))<3
        K0,_=metric(n,'chain')
        for graph in GRAPHS:
            K,edges=metric(n,graph)
            train=cases(n,K,60,171)
            test=cases(n,K,200,391)
            J,V,b,truth,stress,err=test
            kkt_check(test,K)
            ignored=np.array([limit(response(j,K0),v,budget(n)) for j,v in zip(J,V)])
            probe_error=max(float(np.max(np.abs(three_probes(j,K)-three(response(j,K))))) for j in J)
            assert probe_error<1e-9
            diagonly=[]
            for j,v in zip(J,V):
                a,c,d=three(response(j,K))
                diagonly.append(np.sqrt(np.maximum(0,d*(budget(n)**2-v*v/a))))
            valid=b<=truth
            checks.append(dict(n=n,graph=graph,bridges=len(edges),queries=b.size,
              max_error=err,probe_error=probe_error,allowed=int(valid.sum()),
              missed_edges_false_accept=int(((ignored>=b)&~valid).sum()),
              drop_cross_term_false_accept=int(((np.array(diagonly)>=b)&~valid).sum())))
            print(checks[-1],flush=True)
            order=fit_order(train,K)
            spatial=sorted(range(n//4),key=lambda i:abs(i+.5-n/8))
            for strategy,seq in [('fit',order),('elbow',spatial)]:
                train_levels=make_levels(train,K,seq)
                levels=make_levels(test,K,seq)
                for task,req,fit_index in [('broad',b,2),('boundary',stress,2),('boundary_refit',stress,4)]:
                    stages=fit_schedule(train_levels,train[fit_index],COST)
                    record=dict(n=n,graph=graph,strategy=strategy,task=task,
                                block_order=' '.join(str(j+1) for j in seq),
                                scopes=' '.join(str(j*BLOCK) for j in stages))
                    record.update(assess(levels,req,truth,stages))
                    schedules.append(record)
                    if strategy=='fit':
                        print(task,record['scopes'],round(record['mean_scope'],2),round(record['full_pct'],2),flush=True)
            trained=next(rec for rec in schedules if rec['n']==n and rec['graph']==graph and rec['task']=='broad' and rec['strategy']=='fit')
            groups=[indices(order[:int(z)//BLOCK]) for z in trained['scopes'].split()]
            runs=[nonlinear(n,K,800+i) for i in range(10)]
            assert all(r['gap']>0 and r['peak_budget_ratio']<1 and r['joints']==n and r['tip_error']<1e-4 for r in runs)
            for i,r in enumerate(runs):
                alt=nonlinear(n,K,800+i,groups=groups)
                reserved=nonlinear(n,K,800+i,groups=groups,reserve=.2)
                for trial in (alt,reserved):
                    assert trial['gap']>0 and trial['peak_budget_ratio']<=1+1e-8 and trial['tip_error']<1e-4
                r.update({'reserve_'+key:value for key,value in reserved.items()})
                r.update({'staged_'+key:value for key,value in alt.items()})
                r['gap_without_avoidance']=nonlinear(n,K,800+i,False)['gap']
            motions.extend(dict(n=n,graph=graph,seed=800+i,**r) for i,r in enumerate(runs))
            print('motion max ratio',max(r['peak_budget_ratio'] for r in runs),'min gap',min(r['gap'] for r in runs),flush=True)
    write('boundary.csv',checks)
    write('levels.csv',schedules)
    write('movement.csv',motions)


if __name__=='__main__':
    main()
