"""Replay previous boundary and motion tests. Write new files only."""
from hierarchy import *
from model import solve,problem,value
from study import sample
import csv
HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'nonlinear'

def write(name,rows):
    with (HERE/name).open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

def replay():
    data=[]
    with (OLD/'pressure.csv').open() as f:
        for row in csv.DictReader(f):
            m,seed=int(row['m']),int(row['seed'])
            K,D,A,y,V,b,q,c,_=sample(64,m,seed)
            k=float(row['true_scale'])*float(row['factor'])
            a=Arm(q,c)
            pair=[a.optimum(sign*k*V,k*b) for sign in (-1,1)]
            old=float(row['full_cost'])
            lo=max(p.lower for p in pair)
            hi=max(p.cost for p in pair)
            assert (hi<1)==(old<1) and (lo>1)==(old>1)
            assert abs(hi-old)<1e-7
            for p in pair:
                assert abs(value(p.x,K,D)-p.cost)<1e-9
            data.append(dict(m=m,seed=seed,factor=row['factor'],full=old,lower=lo,upper=hi,
                    difference=abs(hi-old),passes=int(hi<1),port=m+2,
                    rounds_minus=pair[0].iterations,rounds_plus=pair[1].iterations,
                    violation=max(t.violation for t in pair)))
    write('critical.csv',data)
    print('replayed',len(data),'pass',sum(r['passes'] for r in data),
          'max difference',max(r['difference'] for r in data),'max violation',max(r['violation'] for r in data),flush=True)

def verify_backend():
    # Vary size and constraints; use nonzero state in the Newton Hessian.
    records=[]
    for n in [32,64,128,256,512,1024]:
        for seed in range(3):
            q=make_arm(n,seed+200)
            a=Arm(q,circles(q,4,seed+700))
            K,D,A,y,*_=problem(q,circles(q,4,seed+700))
            x=np.random.default_rng(n+seed).normal(0,1/np.sqrt(n),n)
            g,d,e=a.system(x)
            U=tree_solve(d,e,a.rows.T[a.perm]).transpose(1,0,2).reshape(n,-1)
            H=2*K+12*GAMMA*D.T@(((D@x)**2)[:,None]*D)
            grad=2*K@x+4*GAMMA*D.T@(D@x)**3
            err=np.max(abs(H@U-a.rows.T))
            assert err<1e-9 and abs(a.cost(x)-value(x,K,D))<1e-9 and np.max(abs(g-grad))<1e-9
            z1=a.optimum(.035,np.full(4,.007))
            z2=a.optimum(.035,np.full(4,.007),backend='band')
            assert max(abs(z1.x-z2.x))<1e-7
            records.append(dict(n=n,seed=seed,linear_resid=err,delta=max(abs(z1.x-z2.x))))
    write('kernel.csv',records)

def motion(n,seed):
    q=make_arm(n,seed)
    c=circles(q,4,seed+275)
    tip0=points(q)[-1]
    norm=contacts(q,c)[2]
    dt=.015; errors=[];gaps=[];costs=[];ref=[];act=[];iters=[]
    for i in range(401):
        t=i*dt
        centers=c+.047*(1-np.cos(t))*.5*norm
        dc=.047*np.sin(t)*.5*norm
        a=Arm(q,centers)
        tip=points(q)[-1]
        goal=tip0+[.025*np.sin(t),0.]
        v=.025*np.cos(t)+4*(goal[0]-tip[0])
        b=(a.normal*dc).sum(axis=1)-ALPHA*a.gap
        errors.append(np.linalg.norm(goal-tip))
        gaps.append(min(a.gap))
        if i==400:break
        sol=a.optimum(v,b)
        assert sol.violation<1e-8 and sol.cost<1
        if i%40==0:
            K,D,A,y,*_=problem(q,centers)
            other=solve(K,D,A,y,np.r_[v,b])
            ref.append(abs(other[1]-sol.cost))
            act.append(np.max(abs(other[0]-sol.x)))
        costs.append(sol.cost)
        iters.append(sol.iterations)
        q+=dt*budget(n)*sol.x
    return dict(n=n,seed=seed,min_gap=min(gaps),peak_cost=max(costs),tip_error=max(errors),
                ref_cost_error=max(ref),ref_action_error=max(act),mean_rounds=np.mean(iters))

if __name__=='__main__':
    replay()
    verify_backend()
    rows=[]
    for n in [32,64,128,256]:
        for seed in range(100,106 if n==64 else 103):
            row=motion(n,seed)
            print(row,flush=True)
            rows.append(row)
        write('motion.csv',rows)
