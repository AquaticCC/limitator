"""Independent set-of-feasible-labels test for the modular implementation."""
import csv
from pathlib import Path
from random import Random
from blocks import Modules
from laminar import actions
from collections import deque

def make(n,w):
    groups=[]
    for z in n:
        h=[]
        def branch(x,y):
            if y-x<2:return
            h.append(tuple(range(x,y)))
            k=(x+y)//2
            branch(x,k);branch(k,y)
        branch(0,z);groups.append(h)
    return Modules(w,n,groups)

def menu(m):
    return ['A','B']+[(b,r) for b,leaf in enumerate(m.local) for r in actions(leaf.H)]

def empty(n,p):
    return tuple(tuple((3,)*p for _ in range(z)) for z in n)

def assign(st,out):
    tab=[[list(row) for row in block] for block in st]
    assert len({k for b,r,k in out})==1
    for b,(A,small),k in out:
        for i in A:
            assert 1<=k<=len(tab[b][i]) and tab[b][i][k-1]>=(1 if small else 3)
            tab[b][i][k-1]-=1 if small else 3
    return tuple(tuple(map(tuple,block)) for block in tab)

def parts(n,job):
    if job=='A': active=(0,1)
    elif job=='B':active=(1,2)
    else:return [job]
    return [(b,(frozenset(range(n[b])),False)) for b in active]

def verify(m,physical):
    m.certify()
    inter=[]
    for b,leaf in enumerate(m.local):
        assert list(map(sum,physical[b]))==leaf.S
        common={j+1 for j in range(m.P) if all(row[j]==3 for row in physical[b])}
        assert len(common)==m.P-m.count[b]
        inter.append(common)
        assert not common.intersection(m.binding[b].values())
    x,y,z=inter
    assert m.top.state[3:]==(len(x&y),len(y&z),len(x&y&z))

def small(n=(2,1,1),w=2):
    # Reach all deterministic policy states. Track the entire set of offline
    # witnesses separately. State merges require equality up to simultaneous
    # permutation of offline labels, physical assignment and policy internals.
    import copy
    m=make(n,w);jobs=menu(m)
    init=empty(n,w)
    def canon(x):
        swap=tuple(tuple(tuple(reversed(row)) for row in block) for block in x)
        return min(x,swap)
    q=deque([(m,empty(n,m.P),frozenset([init]))])
    def key(sys,st,ref):
        return (st,ref,tuple(tuple(x.values()) for x in sys.binding),
                tuple(tuple(x) for x in sys.top.stacks))
    seen={key(*q[0])}
    total=accepted=0
    while q:
        sys,st,ref=q.popleft()
        verify(sys,st)
        desc0=key(sys,st,ref)
        for job in jobs:
            total+=1
            r=parts(n,job)
            nxt=frozenset(canon(assign(x,[(b,a,k+1) for b,a in r])) for x in ref for k in range(w)
                          if all(x[b][i][k]>=(1 if sml else 3) for b,(A,sml) in r for i in A))
            # Physical capacities only decrease. When offline infeasible,
            # no further continuation is legal.
            if not nxt:
                assert sys.run(job) is None and key(sys,st,ref)==desc0
                continue
            alt=copy.deepcopy(sys)
            result=alt.run(job)
            assert result and [(b,a) for b,a,k in result]==r
            accepted+=1
            row=(alt,assign(st,result),nxt)
            desc=key(*row)
            if desc not in seen:
                seen.add(desc)
                q.append(row)
    return dict(width=w,sizes='+'.join(map(str,n)),states=len(seen),attempts=total,
            accepted=accepted,reported='-',test='all reachable with offline oracle')

def stress(n,w=64,runs=6):
    rng=Random(1101)
    total=accepted=reported=0
    for _ in range(runs):
        sys=make(n,w);jobs=menu(sys)
        physical=empty(n,sys.P)
        while jobs:
            job=rng.choice(jobs);total+=1
            ops=parts(n,job)
            ok=all(sum(physical[b][i])-3*sys.top.s>=(1 if sml else 3) for b,(A,sml) in ops for i in A)
            old=sum(sys.count)
            result=sys.run(job)
            assert bool(result)==ok
            if ok:
                assert [(b,a) for b,a,k in result]==ops
                accepted+=1;reported+=sum(sys.count)>old
                physical=assign(physical,result)
                verify(sys,physical)
            else:jobs.remove(job)
        assert sys.count==[w]*3
    return dict(width=w,sizes='+'.join(map(str,n)),states='-',attempts=total,accepted=accepted,
            reported=reported,test='seed 1101, six runs to saturation')

if __name__=='__main__':
    rows=[]
    for fn in [small,lambda:stress((2,3,4)),lambda:stress((16,16,32))]:
        row=fn();print(row,flush=True);rows.append(row)
    with Path(__file__).with_name('blocks.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader();writer.writerows(rows)
