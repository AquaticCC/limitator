"""Independent small physical-state oracles. Never called by the online algorithms."""
import csv
from pathlib import Path
from itertools import combinations,product,combinations_with_replacement
from functools import lru_cache
from laminar import actions,signature,choose,step,accepts,family,laminar
from bull import viable,check
HERE=Path(__file__).resolve().parent
def save(name,rows):
    with (HERE/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)

def take(st,job,j):
    A,small=job
    d=1 if small else 3
    if not all(st[i][j]>=d for i in A):return None
    tmp=[list(row) for row in st]
    for i in A: tmp[i][j]-=d
    return tuple(map(tuple,tmp))

def exhaustive(m,N,groups):
    H=family(m,groups); jobs=actions(H);assert laminar(H)
    # A bit represents a count vector in mixed radix. Each job consumes positive
    # capacity; capacities and labels never return. Offline actions commute.
    radix=[3*N+1 if small else N+1 for A,small in jobs]
    shifts=[1]
    for d in radix[:-1]: shifts.append(shifts[-1]*d)
    @lru_cache(None)
    def offline(st):
        result=1
        for job,shift in zip(jobs,shifts):
            for j in range(N):
                nxt=take(st,job,j)
                if nxt is not None:result|=offline(nxt)<<shift
        return result
    languages={};edges=0;states=0; probes=0
    for flat in product(range(4),repeat=m*N):
        st=tuple(flat[i*N:i*N+N] for i in range(m))
        states+=1
        sig=signature(st,H);lang=offline(st)
        if sig not in languages: languages[sig]=lang
        assert languages[sig]==lang
        for r,(job,shift) in enumerate(zip(jobs,shifts)):
            # A digit >=1 means this job can occur first. Check the full
            # residual language after it, not just whether it fits now.
            pred=step(sig,H,job);label=choose(st,H,job)
            assert (pred is not None)==(label is not None)
            if label is not None:assert signature(take(st,job,label),H)==pred
            for j in range(N):
                nxt=take(st,job,j)
                if nxt is None: continue
                edges+=1
                assert label is not None
                best=offline(take(st,job,label))
                assert offline(nxt) & ~best==0
        # Direct comparison with the inequalities on a deterministic subset.
        if flat==tuple([3]*(N*m)) or states%211==0:
            for code in range(0,max(1,lang.bit_length()),73):
                counts=[code//shift%base for shift,base in zip(shifts,radix)]
                word=[x for x,num in zip(jobs,counts) for _ in range(num)]
                assert bool(lang>>code&1)==accepts(sig,H,word)
                probes+=1
    assert len(set(languages.values()))==len(languages)
    offline.cache_clear()
    return dict(m=m,N=N,groups=' '.join(''.join(map(str,sorted(A))) for A in H if len(A)>1) or '-',
                states=states,edges=edges,classes=len(languages),cut_tests=probes)

# Exact minimax, independent of the invariant. A mask represents the pools in
# which a particular label is free. Color permutations are immaterial.
TOKENS=(1,2,4,3,6) # left, center, right, left-center, center-right
@lru_cache(None)
def win(s,hist):
    free=[sum(hist[k] for k in range(8) if k&bit) for bit in (1,2,4)]
    for job in TOKENS:
        if any(free[idx]<=s for idx,bit in enumerate((1,2,4)) if job&bit):continue
        for k in range(8):
            if hist[k] and k&job==job:
                h=list(hist);h[k]-=1;h[k^job]+=1
                if win(s,tuple(h)):break
        else:return False
    return True

def implied(s,h):
    count=lambda u:sum(h[k] for k in range(8) if k&u==u)
    a,b,c=[count(k)-s for k in (1,4,2)]
    if min(a,b,c)<0:return None
    return viable(s,(a,b,c,count(3),count(6),count(7)))

def minimax():
    rows=[]
    for w in range(1,14):
        need=(w//2+2)//3
        for s in sorted({max(0,need-1),need}):
            win.cache_clear()
            ok=win(s,(0,)*7+(w+s,))
            assert ok==(s>=need)
            tested=won=0
            if w<=7 and s==need and s>0:
                for masks in combinations_with_replacement(range(8),w+s):
                    h=tuple(masks.count(k) for k in range(8))
                    if (pred:=implied(s,h)) is None:continue
                    assert pred==win(s,h),(w,s,h)
                    tested+=1;won+=int(pred)
            rows.append(dict(width=w,spares=s,palette=w+s,winning=ok,all_residual_tests=tested,
                             winning_residual=won,visited=win.cache_info().currsize))
            print('minimax',rows[-1],flush=True)
    return rows

def obstruction():
    rows=[]
    for m in (3,4,5):
        candidates=[frozenset(A) for d in range(2,m+1) for A in combinations(range(m),d)]
        for A,B0 in combinations(candidates,2):
            if not A&B0 or A<=B0 or B0<=A: continue
            x=min(A-B0);y=min(A&B0);z=min(B0-A)
            X,Y,Z=[frozenset((u,)) for u in (x,y,z)]
            tails=((A,B0),(Y,A),(Y,B0))
            init=((3,3),)*m
            # Common prefix X,Z; Y has to choose before A vs B is known.
            def masks(st,events):
                if not events:return 1
                return int(any(masks(t,events[1:]) for j in range(2) if (t:=take(st,(events[0],False),j)) is not None))
            assert all(masks(init,(X,Z)+tail) for tail in tails)
            covers=set()
            for lx,lz,ly in product(range(2),repeat=3):
                st=take(take(init,(X,False),lx),(Z,False),lz)
                sty=take(st,(Y,False),ly)
                covers.add((masks(st,tails[0]),masks(sty,(A,)),masks(sty,(B0,))))
            assert (1,1,1) not in covers and all(any(sum(r)==2 and not r[i] for r in covers) for i in range(3))
            rows.append(dict(m=m,A=''.join(map(str,sorted(A))),B=''.join(map(str,sorted(B0))),
                             feasible=3,best=max(map(sum,covers)),min_messages=2))
    return rows

if __name__=='__main__':
    rows=[]
    cand=[(0,1),(0,2),(1,2),(0,1,2)]
    for mask in range(16):
        sub=[c for j,c in enumerate(cand) if mask>>j&1]
        if laminar(family(3,sub)):
            rows.append(exhaustive(3,2,sub))
            print('languages',rows[-1],flush=True)
    rows.append(exhaustive(2,3,[(0,1)]))
    save('residuals.csv',rows)
    save('crossings.csv',obstruction())
    save('minimax.csv',minimax())
    tests=[]
    for s in range(1,5):
        w=6*s+1; states,edges=check(s,w)
        tests.append(dict(spares=s,width=w,states=states,transitions=edges))
    save('closure.csv',tests)
