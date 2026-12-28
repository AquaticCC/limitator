"""Concrete large runs, starting clean. No state enumeration in either controller."""
from random import Random
from time import perf_counter_ns as clock
from statistics import mean
import csv
from pathlib import Path
from laminar import Implicit
from bull import viable,moves

class Bridge:
    """Masks 1=left, 2=center, 4=right. The reported order of quotas is L,R,C."""
    def __init__(self,w):
        self.s=(w//2+2)//3
        self.w=w
        self.remaining=w+self.s
        self.stacks=[[] for _ in range(7)]
        self.state=(w,w,w,self.remaining,self.remaining,self.remaining)
        self.partial=[None]*3
        self.rem=[0]*3

    def decide(self,job):
        if job.islower() and job not in 'xyz':
            leaf='lmr'.index(job)
            if self.rem[leaf]:return 'partial',self.state
            job='xyz'[leaf]
        for name,opts in moves(self.s,self.state):
            if job==name:
                for kind,st in opts:
                    if viable(self.s,st):return kind,st
                raise RuntimeError('invariant broken')
        return None

    def execute(self,job,cmd):
        kind,st=cmd
        if job in 'lmr':
            leaf='lmr'.index(job)
            if kind=='partial':
                self.rem[leaf]-=1
                return self.partial[leaf]
            self.rem[leaf]=2
            job='xyz'[leaf]
        else:leaf=None
        need={'x':1,'z':4,'y':2,'A':3,'B':6}[job]
        if kind=='outside':
            mask=next(k for k in range(7) if (k&need)==need and not (k&3==3 or k&6==6) and self.stacks[k])
        else:mask={'I':3,'J':6,'both':7}[kind]
        assert mask&need==need
        if mask==7:
            label=self.remaining
            assert label>0
            self.remaining-=1
        else:label=self.stacks[mask].pop()
        if mask!=need:self.stacks[mask^need].append(label)
        if leaf is not None:self.partial[leaf]=label
        self.state=st
        return label

    def certify(self):
        hist=[len(x) for x in self.stacks]+[self.remaining]
        count=lambda u:sum(v for mask,v in enumerate(hist) if mask&u==u)
        assert self.state==tuple([count(k)-self.s for k in (1,4,2)]+[count(k) for k in (3,6,7)])
        assert viable(self.s,self.state)

def bench(kind,w,steps):
    rng=Random(1100+w)
    if kind=='tree':
        groups=[(0,1),(2,3),(0,1,2,3)]
        t=clock();sys=Implicit(4,w,groups);construct=clock()-t
        jobs=[(A,False) for A in sys.H]+[(frozenset([i]),True) for i in range(4)]
    else:
        t=clock();sys=Bridge(w);construct=clock()-t
        jobs=list('xyzABlmr')
    times=[]; slots=[{}, {}, {}, {}]
    for _ in range(steps):
        job=rng.choice(jobs)
        a=clock();command=sys.decide(job);b=clock()
        assert command is not None
        if kind=='tree':
            sys.execute(job,command);j=command
        else:j=sys.execute(job,command)
        c=clock()
        sys.certify()
        d=clock()
        times.append((b-a,c-b,d-c,d-a))
        # Independent label ledger, excluded from timings.
        if kind=='tree':
            support,small=job
        else:
            support={'x':[0],'y':[1],'z':[2],'A':[0,1],'B':[1,2],
                     'l':[0],'m':[1],'r':[2]}[job]
            small=job in 'lmr'
        assert 1<=j<=w+(0 if kind=='tree' else sys.s)
        for i in support:
            prev=slots[i].get(j,3)
            assert prev>0 if small else prev==3
            slots[i][j]=prev-(1 if small else 3)
    t1,t2,t3,t4=zip(*times)
    return dict(method=kind,width=w,spare=0 if kind=='tree' else sys.s,steps=steps,
                construct_us=construct/1000,decide_us=mean(t1)/1000,exec_us=mean(t2)/1000,
                cert_us=mean(t3)/1000,fallback_us=0,mean_us=mean(t4)/1000,
                p99_us=sorted(t4)[(99*steps+99)//100-1]/1000,max_us=max(t4)/1000)

def full_adversary():
    for w in [2,3,6,7,8,13,64,128]:
        m=w//2
        for tail in ['A'*m+'B'*m,'y'*(w-m)+'A'*m,'y'*(w-m)+'B'*m]:
            for split in (False,True):
                alg=Bridge(w)
                stream='x'*(w-m)+'z'*(w-m)+tail
                if split:stream=stream.replace('x','lll').replace('y','mmm').replace('z','rrr')
                for job in stream:
                    proposal=alg.decide(job)
                    assert proposal is not None
                    alg.execute(job,proposal)
                    alg.certify()

if __name__=='__main__':
    full_adversary()
    rows=[]
    for w in (10**5,10**9,10**12):
        for mode in ('tree','cross'):
            rec=bench(mode,w,20000)
            print(rec,flush=True);rows.append(rec)
    with Path(__file__).with_name('scale.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader();writer.writerows(rows)
