"""Labeled machines. Decisions on aggregate counters only; masks below are frozensets.
An action is (support, small), small is allowed only on singleton supports."""
from itertools import combinations
from collections import Counter

def family(m, groups):
    return tuple(sorted({frozenset([i]) for i in range(m)} | set(map(frozenset, groups)),
                        key=lambda a:(len(a),tuple(sorted(a)))))

def laminar(H):
    return all(not (a&b and a-b and b-a) for a,b in combinations(H,2))

def actions(H):
    return tuple((a,False) for a in H)+tuple((a,True) for a in H if len(a)==1)

def signature(state,H):
    free=[{j for j,r in enumerate(row) if r==3} for row in state]
    return tuple(map(sum,state)),tuple(len(set.intersection(*(free[i] for i in A))) for A in H)

def step(sig,H,job):
    """Exact quotient update even after arbitrary initial placements."""
    S,h=sig
    A,small=job
    assert A in H and (not small or len(A)==1)
    new=list(S)
    if small:
        i=next(iter(A))
        if not S[i]: return None
        new[i]-=1
        cap=min(h[H.index(A)],new[i]//3)
    else:
        if h[H.index(A)]==0:return None
        cap=h[H.index(A)]-1
        for i in A:new[i]-=3
    return tuple(new),tuple(min(v,cap) if A<=C else v-1 if C<A else v for v,C in zip(h,H))

def choose(state,H,job):
    """Local witness ("least sharing"). Does not affect the quotient rule."""
    A,small=job
    if small:
        row=state[next(iter(A))]
        for j,r in enumerate(row):
            if 0<r<3:return j
    def common(C):
        return {j for j in range(len(state[0])) if all(state[i][j]==3 for i in C)}
    pool=common(A)
    if not pool:return None
    for C in H:
        if A<C:
            sup=common(C)
            if len(sup)<len(pool):return min(pool-sup)
    return min(pool)

def accepts(sig,H,word):
    """Offline feasibility from cut inequalities (no word permutations)."""
    S,h=sig; counts=Counter(word)
    for i,s in enumerate(S):
        if sum((1 if small else 3)*k for (A,small),k in counts.items() if i in A)>s:return False
    return all(sum(k for (A,small),k in counts.items() if not small and C<=A)<=v for C,v in zip(H,h))

class Implicit:
    """Empty start, laminar support tree. No per-machine array, no product space.
    At each leaf an ordered list of intervals represents the free labels.
    Individual machines' assignments may be emitted to the execution layer."""
    def __init__(self,m,N,groups):
        self.H=family(m,groups)
        if not laminar(self.H):raise ValueError('crossing groups')
        self.S=[3*N]*m
        self.free=[[(1,N)] for _ in range(m)]
        self.partial=[None]*m
    def decide(self,job):
        A,small=job
        if A not in self.H or not A or (small and len(A)!=1):raise ValueError(job)
        i=min(A,key=self.S.__getitem__)
        if self.S[i]<(1 if small else 3):return None
        if small and self.S[i]%3:return self.partial[i]
        return self.free[i][-1][1]
    def execute(self,job,j):
        A,small=job
        for i in A:
            if not (small and self.S[i]%3):
                runs=self.free[i]
                idx=len(runs)-1
                while idx>=0 and runs[idx][0]>j:idx-=1
                assert idx>=0
                x,y=runs[idx];assert x<=j<=y
                runs[idx:idx+1]=([(x,j-1)] if x<j else [])+([(j+1,y)] if j<y else [])
                if small:self.partial[i]=j
            else:assert self.partial[i]==j
            self.S[i]-=1 if small else 3
            if self.S[i]%3==0:self.partial[i]=None
    def certify(self):
        def prefix(xs,ys):
            return (not xs or len(xs)<=len(ys) and xs[:-1]==ys[:len(xs)-1]
                    and xs[-1][0]==ys[len(xs)-1][0] and xs[-1][1]<=ys[len(xs)-1][1])
        for i,runs in enumerate(self.free):
            assert sum(y-x+1 for x,y in runs)==self.S[i]//3
            assert (self.partial[i] is None)==(self.S[i]%3==0)
        for C in self.H:
            if len(C)>1:
                rep=min(C,key=self.S.__getitem__)
                assert all(prefix(self.free[rep],self.free[i]) for i in C)
