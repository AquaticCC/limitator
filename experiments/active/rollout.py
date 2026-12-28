"""Compare the state reached under different decoders. Atlas rebuilt every step."""
from atlas import *
from subspace import compress
from test_pressure import write

def run(seed,steps=80,dt=.015):
    n=64
    q0=make_arm(n,seed)
    q={name:q0.copy() for name in ('optimal','two','adaptive','ranked')}
    c=circles(q0,4,seed+275)
    tip0=points(q0)[-1]
    norm0=contacts(q0,c)[2]
    records=[]
    for i in range(steps):
        t=i*dt
        centers=c+.047*(1-np.cos(t))*.5*norm0
        dc=.047*np.sin(t)*.5*norm0
        for name in q:
            rank=0
            start=perf_counter()
            a=Arm(q[name],centers)
            tip=points(q[name])[-1]
            goal=tip0+[.025*np.sin(t),0.]
            v=.025*np.cos(t)+4*(goal[0]-tip[0])
            b=(a.normal*dc).sum(axis=1)-ALPHA*a.gap
            if name=='optimal':
                x=a.optimum(v,b).x
                segments=0
            else:
                ends,calls=a.envelope(b)
                raw=np.array([w[0] for w in ends])
                table,ub=build(a,b,[(z,None) for z in raw+(raw.mean()-raw)*1e-8],
                               .004 if name=='ranked' else (.01 if name=='adaptive' else np.inf))
                if name=='ranked':
                    B,W,chosen,hist=compress(a,b,table)
                    rank=B.shape[1]
                    speeds=np.array([t[0] for t in table])
                    assert speeds[0]<=v<=speeds[-1]
                    j=np.clip(np.searchsorted(speeds,v)-1,0,len(speeds)-2)
                    alpha=(v-speeds[j])/(speeds[j+1]-speeds[j])
                    x=B@((1-alpha)*W[j]+alpha*W[j+1])
                else:
                    x=action(table,v)
                segments=len(table)-1
            ms=(perf_counter()-start)*1000
            ref=a.optimum(v,b)
            assert a.cost(x)<=1+1e-9 and max(abs(a.R[:2]@x-[0,v]))<1e-8 and max(b-a.A[1:]@x)<1e-8
            if name in ('adaptive','ranked'): assert a.cost(x)-ref.lower<=.010001
            q[name]+=dt*budget(n)*x
            records.append(dict(seed=seed,step=i,method=name,rank=rank,segments=segments,ms=ms,
                   gap_before=min(a.gap),cost=a.cost(x),local_extra=a.cost(x)-ref.cost,
                   tip_error_before=np.linalg.norm(tip-goal),joint_delta_after=np.linalg.norm(q[name]-q['optimal'])))
    return records

if __name__=='__main__':
    rows=[]
    for seed in [100,101]:
        rows+=run(seed)
        write('rollout.csv',rows)
        print('finished',seed,flush=True)
