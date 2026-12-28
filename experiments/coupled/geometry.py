"""Extend the original continuous horizontal envelope to 32 and 64 links.
Rate metric evaluated on a sampled path, with free timing."""
from pathlib import Path
import sys
import numpy as np
from arm import metric, budget
from experiment import write, GRAPHS
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from lowdim import decide, follow
from autonomy import Scene


def segment(v,m):
    """m equal links total length two. Unique arc with span ||v||."""
    r=np.linalg.norm(v,axis=1)
    assert r.min()>0 and r.max()<2
    low=np.zeros_like(r)
    high=low+2*np.pi/m
    for _ in range(55):
        alpha=(low+high)/2
        span=(2/m)*np.sin(m*alpha/2)/np.sin(alpha/2)
        low,high=np.where(span>r,alpha,low),np.where(span>r,high,alpha)
    return np.arctan2(v[:,1],v[:,0])[:,None]+alpha[:,None]*(np.arange(m)-(m-1)/2)


def path(n,scene,L,R,steps):
    decision=decide(scene,L,R,1,1)  # no extra lift penalty from the old auxiliary chain
    assert decision.mode=='AUTONOMOUS'
    s=np.interp(np.linspace(0,4,4*steps+1),np.arange(5),[0.,-L,R,-L,0.])
    post=follow(scene,decision,1,1,s)
    origin=np.array([0.,scene.a])
    pre=np.linspace(origin,post[0],steps,endpoint=False)
    e=np.vstack((pre,np.tile(post[0],(steps,1)),post))
    tip=np.stack((np.r_[np.zeros(steps*2),s],np.full(len(e),2*scene.a)),axis=1)
    obs=np.zeros_like(e)
    obs[steps:2*steps,1]=np.linspace(0,scene.a,steps,endpoint=False)
    obs[2*steps:,1]=scene.a
    head=np.hstack((segment(e,n//2),segment(tip-e,n//2)))
    q=np.diff(head,axis=1,prepend=0.)
    phi=np.cumsum(q,axis=1)
    xy=np.cumsum((4/n)*np.stack((np.cos(phi),np.sin(phi)),axis=2),axis=1)
    elbow=xy[:,n//2-1]
    err=max(np.linalg.norm(elbow-e,axis=1).max(),np.linalg.norm(xy[:,-1]-tip,axis=1).max())
    assert err<1e-10 and np.min(np.linalg.norm(elbow-obs,axis=1))>=scene.radius-1e-10
    assert np.max(np.linalg.norm(elbow,axis=1))<=scene.limit+1e-10
    assert np.max(np.linalg.norm(elbow-xy[:,-1],axis=1))<=scene.limit+1e-10
    return np.diff(q,axis=0),err


def main():
    rows=[]
    for n in (32,64):
        for radius in [.55,.75,.95]:
            s=Scene(radius=radius)
            _,A,C=s.bounds
            for L,R in [(.85*A,.85*C),(.85*C,.85*A),(A,C)]:
                data=[path(n,s,L,R,k) for k in (200,800)]
                for graph in GRAPHS:
                    K,_=metric(n,graph)
                    lengths=[np.sqrt(((dq@K)*dq).sum(axis=1)).sum() for dq,_ in data]
                    rows.append(dict(n=n,R=radius,left=L,right=R,graph=graph,
                            weighted_length=lengths[-1],time_estimate=lengths[-1]/budget(n),
                            grid_change=abs(lengths[-1]-lengths[0]),max_error=data[-1][1]))
    write('geometry.csv',rows)
    print('paths x metrics',len(rows),'max error',max(d['max_error'] for d in rows),
          'max length change',max(d['grid_change'] for d in rows))
    for d in rows:
        if d['n']==64 and d['R']==.75 and d['right']>2.3:
            print(d)


if __name__=='__main__':
    main()
