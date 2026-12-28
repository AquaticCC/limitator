"""Autonomy from scalar port responses and a continuous horizontal task envelope.
Run with python3 -B lowdim.py from this directory. Requires NumPy, verify.py,
autonomy.py, and autonomy_sweep.csv. No motor control or learned model.
"""
import csv
from pathlib import Path
from dataclasses import dataclass
from functools import lru_cache
import numpy as np
from autonomy import Scene, inverse, forward
from verify import stiffness

HERE = Path(__file__).resolve().parent
EPS = 1e-11
RHO = (3 - np.sqrt(5))/2


def capacity(s, compliance, budget):
    """Cross-side reach A, same-side reach C, lift d for the declared model."""
    assert compliance > 0 and budget >= 0
    d = min(s.top, np.sqrt(2*budget*compliance))
    return s.reach(d), 2*s.h, d


@dataclass(frozen=True)
class Decision:
    mode: str
    side: int
    margin: float


def decide(s, left, right, g, budget):
    """left/right are nonnegative extents. No trajectory or joint enumeration."""
    assert min(left, right) >= 0
    A,C,_ = capacity(s,g,budget)
    margin = min(C-max(left,right), A-min(left,right))
    if max(left,right)>C:
        return Decision("SPAN_LIMIT",0,margin)
    if margin<0:
        # A hint suffices only if each individual future has a feasible side.
        return Decision("NO_COMMON_SIDE",0,margin)
    return Decision("AUTONOMOUS",1 if right>=left else -1,margin)


def feasible_sides(s, left, right, g, budget):
    """Two-bit local mask, bit 0 = left preparation, bit 1 = right."""
    A,C,_=capacity(s,g,budget)
    return int(left<=C and right<=A) | (int(left<=A and right<=C)<<1)


def merge(a,b):
    """Summary is (shared side mask, at least one impossible single trajectory)."""
    return a[0]&b[0], a[1] or b[1]


def follow(s, choice, g, budget, positions):
    """Causal elbow selector after closure. positions are instantaneous tip x's.
    Vectorized only for tests. No use of future samples. Uses a fixed IK branch.
    """
    assert choice.mode=="AUTONOMOUS"
    A,C,d = capacity(s,g,budget)
    v = choice.side*np.asarray(positions)
    assert v.min()>=-A-EPS and v.max()<=C+EPS
    b = np.sqrt(s.radius**2-d*d)
    t = np.clip(v/b,0.,1.)
    lift = (1-t)*d
    x = (1-t)*np.sqrt(s.radius**2-lift**2)+t*np.sqrt(s.limit**2-(s.a+lift)**2)
    return np.stack((choice.side*x,s.a+lift),axis=-1)


def chain_port(diag):
    """Exact Schur recursion for unit edges and port at the second site."""
    assert len(diag)>=2 and min(diag)>=3
    r=0.
    for k in diag[:1:-1]:
        r=1/(k-r)
    return 1/(diag[1]-1/diag[0]-r)


def port_bracket(prefix, complete=False):
    """All unseen path diagonals >=3, edges -1. Prefix includes the port."""
    assert len(prefix)>=2 and min(prefix)>=3
    lo,hi=0.,0. if complete else RHO
    for k in prefix[:1:-1]:
        lo,hi=1/(k-lo),1/(k-hi)
    base=prefix[1]-1/prefix[0]
    return 1/(base-lo),1/(base-hi)


def refine(diag, s, budget, left, right, max_extra=12):
    """If unresolved, obtain one exact scalar response. Numerical guard near ties."""
    if max(left,right)>2*s.h:
        return "SPAN_LIMIT",0
    demand=min(left,right)
    for n in range(min(len(diag)-2,max_extra)+1):
        lo,hi=port_bracket(diag[:2+n],2+n==len(diag))
        if demand<capacity(s,lo,budget)[0]-EPS:
            return "AUTONOMOUS",n
        if demand>capacity(s,hi,budget)[0]+EPS:
            return "NO_COMMON_SIDE",n
    return "MEASURE_PORT", -1


def uncertain(s, left, right, g_pair, budget, radius_pair):
    """For exact height and span and a rectangular uncertainty set."""
    g0,g1=g_pair
    r0,r1=radius_pair
    assert 0<g0<=g1 and 0<r0<=r1
    lo=capacity(Scene(s.a,s.limit,r1),g0,budget)[0]
    hi=capacity(Scene(s.a,s.limit,r0),g1,budget)[0]
    if max(left,right)>2*s.h:
        label="SPAN_LIMIT"
    elif min(left,right)<lo-EPS:
        label="AUTONOMOUS"
    elif min(left,right)>hi+EPS:
        label="NO_COMMON_SIDE"
    else:
        label="REFINE_LOCAL"
    return label,lo,hi


def verify_continuous(rng):
    err=0.
    n=0
    for radius in [.55,.65,.75,.85,.95]:
        s=Scene(radius=radius)
        for budget in [0.,.005,.02,.05,.12]:
            for g in [.25,24/55,.8]:
                A,C,_=capacity(s,g,budget)
                for sign in [-1,1]:
                    for trial in range(8):
                        # Stress both exact boundaries and asymmetric envelopes.
                        p,q=(A,C) if trial==0 else (rng.uniform(0,A),rng.uniform(A,C))
                        left,right=(p,q) if sign==1 else (q,p)
                        choice=decide(s,left,right,g,budget)
                        assert choice.side==sign
                        turns=np.r_[0.,-left,right,rng.uniform(-left,right,5),-left,right,0.]
                        vals=np.interp(np.linspace(0,10,301),np.arange(11),turns)
                        target=np.stack((vals,0*vals+2*s.a),axis=1)
                        e=follow(s,choice,g,budget,vals)
                        pose=forward(inverse(target,e))
                        err=max(err,np.max(np.linalg.norm(pose[:,3]-target,axis=1)))
                        E=pose[:,1]
                        assert np.max(abs(E-e))<EPS
                        assert np.max(np.linalg.norm(E,axis=1))<=s.limit+EPS
                        assert np.max(np.linalg.norm(E-target,axis=1))<=s.limit+EPS
                        assert np.min(np.linalg.norm(E-[0.,s.a],axis=1))>=s.radius-EPS
                        assert np.max((E[:,1]-s.a)**2/(2*g))<=budget+EPS
                        assert err<EPS
                        n+=1
    print('post-closure continuous test paths',n,'samples each',301,'max tip error',float(err))


def schedule(histogram, overhead):
    """Optimal fixed sequence for this measured workload and a declared cost.
    The two nearest coefficients are already cached. A round reads j-i new sites.
    Beyond the fitted workload the controller must still fall back to refinement.
    """
    end=max(histogram)
    @lru_cache(None)
    def best(i):
        if i==end:
            return 0,()
        remaining=sum(v for k,v in histogram.items() if k>i)
        return min((remaining*(overhead+j-i)+best(j)[0],(j,)+best(j)[1])
                   for j in range(i+1,end+1))
    cost,stages=best(0)
    return tuple([2]+[2+i for i in stages]),cost/sum(histogram.values())


def main():
    rng=np.random.default_rng(12028)
    s=Scene()
    K=stiffness(1)
    pin=np.diag([0.,1.,0.,0.])
    v=np.linalg.solve(K,np.eye(4)[1])
    g=chain_port(np.diag(K))
    g_pin=np.linalg.det(K+pin)/np.linalg.det(K)-1
    assert abs(g-g_pin)<EPS and abs(g-v[1])<EPS
    print('base & shifted determinants',round(np.linalg.det(K)),round(np.linalg.det(K+pin)),
          'G',g,'G from pin',g_pin,'G from unit response',v[1])
    for budget in [0.,.02,.1]:
        A,C,d=capacity(s,g,budget)
        u=v*d/g
        assert abs(u[1]-d)<EPS and .5*u@K@u<=budget+EPS
        print(f'budget={budget:.3f} lift={d:.9f} A={A:.9f} C={C:.9f}')
    for left,right in [(.3,1.2),(.6,.6),(1.2,1.2),(0.,2.5)]:
        print('task envelope',left,right,decide(s,left,right,g,.02))
    def summary(l,r):
        mask=feasible_sides(s,l,r,g,.02)
        return mask,mask==0
    either=merge(summary(1.2,0),summary(0,1.2))
    both=summary(1.2,1.2)
    assert either==(0,False) and both==(0,True)
    print("same envelope, (common sides mask, impossible individual)",either,both)
    for extent in [.55,.58,.61]:
        print('uncertain',extent,uncertain(s,extent,extent,(g*.98,g*1.02),.02,(.74,.76)))
    n=0
    with (HERE/'autonomy_sweep.csv').open() as f:
        for row in csv.DictReader(f):
            s0=Scene(radius=float(row['R']))
            p=float(row['P'])
            dec=decide(s0,p,p,g,.2)
            expected={'SLIDE':'AUTONOMOUS','LIFT':'AUTONOMOUS','ASK_SIDE':'NO_COMMON_SIDE','REJECT':'SPAN_LIMIT'}
            assert dec.mode==expected[row['decision']]
            n+=1
    print('prior symmetric decision matches',n)
    verify_continuous(rng)
    # Nonuniform paths. Compare port elimination to direct independent solves.
    err=0.
    for count in [4,8,16,64,128]:
        for _ in range(10):
            D=rng.uniform(3.,4.,count)
            K=np.diag(D)-np.diag(np.ones(count-1),1)-np.diag(np.ones(count-1),-1)
            G=chain_port(D)
            err=max(err,abs(G-np.linalg.solve(K,np.eye(count)[1])[1]))
            for m in range(2,min(count,12)+1):
                lo,hi=port_bracket(D[:m],m==count)
                assert lo-EPS<=G<=hi+EPS
    print('50 nonuniform paths, max port error',float(err))
    assert err<EPS
    # Same two local diagonal values; unseen tail changes decision.
    for diag in ([3,3,3,3],[3,3,4,4]):
        print('hidden tail',diag,'A',capacity(s,chain_port(diag),.02)[0],refine(diag,s,.02,.578,.578))
    # No prior uniformity assumed outside the part actually examined.
    D=[3.]*4096
    exact=chain_port(D)
    print('4096 internal variables A',capacity(s,exact,.02)[0])
    for n in range(6):
        low,high=port_bracket(D[:2+n])
        print('extra sites',n,'A interval',*[round(float(capacity(s,t,.02)[0]),10) for t in (low,high)])
    counts={}
    for p in np.arange(10001)/10000:
        m,n=refine(D,s,.02,p,p)
        assert m==decide(s,p,p,exact,.02).mode
        counts[n]=counts.get(n,0)+1
    print('10001 symmetric amplitudes (0 to 1) by additional sites inspected',counts)
    for name,profile in [('broad',counts),('near',{})]:
        if name=='near':
            for p in np.linspace(.58,.581,10001):
                m,n=refine(D,s,.02,p,p)
                assert m==decide(s,p,p,exact,.02).mode
                profile[n]=profile.get(n,0)+1
            print('10001 near-boundary trials by extra sites inspected',profile)
        for overhead in [1,10,100]:
            stages,mean=schedule(profile,overhead)
            print(name,'overhead',overhead,'total prefix sizes',stages,'mean additional cost',round(mean,6))
    # Forced zero beyond the inspected prefix really implements the lower bound.
    for n in range(2,9):
        prefix=np.array(D[:n])
        lower,_=port_bracket(prefix)
        M=np.diag(prefix)-np.diag(np.ones(n-1),1)-np.diag(np.ones(n-1),-1)
        field=np.linalg.solve(M,np.eye(n)[1])*np.sqrt(.04/lower)
        field=np.pad(field,(0,len(D)-n))
        spent=.5*np.dot(field,np.array(D)*field)-np.dot(field[1:],field[:-1])
        assert abs(spent-.02)<EPS and abs(field[1]-np.sqrt(.04*lower))<EPS
    assert refine(D,s,.02,capacity(s,exact,.02)[0],1.2)[0]=='MEASURE_PORT'


if __name__=='__main__':
    main()
