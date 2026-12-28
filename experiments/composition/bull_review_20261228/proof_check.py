"""Auditor, Python 3.12 and cvc5 1.5.0. No imports from the manuscript project.
Ask for violations. For every call we require unsat and enable cvc5 proof checking.
The domain is unbounded integers, not a sample of widths.
"""
from cvc5.pythonic import Int,If,Or,And,Not,SolverFor,unsat,sat
from functools import reduce
import cvc5
from pathlib import Path
out=Path("smt")
out.mkdir(exist_ok=True)
def mn(*v):return reduce(lambda x,y:If(x<=y,x,y),v)
def mx(*v):return reduce(lambda x,y:If(x>=y,x,y),v)
def check(tag,assumptions,claim):
    solver=SolverFor('QF_LIA')
    solver.set('produce-proofs','true')
    solver.set('check-proofs','true')
    solver.set('tlimit-per',90000)
    warm=SolverFor('QF_LIA')
    warm.add(*assumptions)
    assert warm.check()==sat,('vacuous',tag)
    declarations=['w','s','a','b','c','i','j','t','k','rem','I1','J1','T1']+['n'+str(x) for x in range(32)]
    with (out/(tag+'.smt2')).open('w') as f:
        print('(set-logic QF_LIA)',file=f)
        for var in declarations: print('(declare-const '+var+' Int)',file=f)
        for premise in assumptions: print('(assert '+premise.sexpr()+')',file=f)
        print('(check-sat)',file=f)
        print('(assert (not '+claim.sexpr()+'))',file=f)
        print('(check-sat)',file=f)
    solver.add(*assumptions,Not(claim))
    result=solver.check()
    print(tag,'sat',result,flush=True)
    if result!=unsat:raise AssertionError(solver.model() if str(result)=='sat' else 'unknown')
def sym(names):return [Int(name) for name in names.split()]
w,s,a,b,c,i,j,t=sym('w s a b c i j t')
def threshold(a,b,c):
    h=mn(a+b,c)
    p=mx(mn(a,c),mn(2*a,h)-2*s)
    q=mx(mn(b,c),mn(2*b,h)-2*s)
    g=mx(0,mn(a,b,c)-s,mn(2*a,2*b,mx(a,b),c)-3*s)
    return p,q,h,g
def survives(a,b,c,i,j,t):
    p,q,h,g=threshold(a,b,c)
    return And(i>=p,j>=q,i+j-t>=h,t>=g)
print("cvc5",cvc5.__version__,"check-proofs true",flush=True)
# Test the palette lower bound conditions and the integer rounding.
k,r=sym("k rem")
basic=[k>=0,r>=0,r<=1,w==2*k+r,w>=1,s>=0]
check('rounding',basic,And((k+2)/3==(w+4)/6,(s>=(w+4)/6)==(w<=6*s+1)))
check('two_forks',basic+[2*(k+s)-t>=2*k, 2*k-t<=k+s],3*s>=k)
# No upper bound on w is used below. Necessity by projection from
# positions reached after adversarial singleton runs. The target i,j,t are
# pre-run cardinalities, I1,J1,T1 are post-run. Only necessary facts used.
I1,J1,T1=sym('I1 J1 T1')
base=[a>=0,b>=0,c>=0,s>=0,i>=mn(a,c),j>=mn(b,c),i+j-t>=mn(a+b,c),t>=0]
m=mn(a,b,c)
p,q,h,g=threshold(a,b,c)
check('center_run',base+[I1>=m,J1>=m,I1+J1-T1<=m+s,T1<=t],t>=m-s)
for side,x,y,z,need in [('L',a,b,i,p),('R',b,a,j,q)]:
    y1=mn(x,y,c-x)
    check('opposite_run_'+side,base+[Or(x>=c,And(I1<=z,I1+J1-T1>=x+y1,J1<=y1+s,T1>=y1-s))],z>=need)
    c1=mn(y,c)
    need1=threshold(x,y,c1)[0]
    check('second_center_run_'+side,base+[x<=y,t>=m-s,I1>=need1,J1>=c1,I1+J1-T1<=c1+s,T1<=t],t>=g)
# Independent stronger capacity lemma after sorting clipped capacities.
quota=[w>=1,s>=1,w<=6*s+1,a>=0,b>=0,c>=0,a<=w,b<=w,c<=w]
x=mn(a,c);y=mn(b,c);lo=mn(x,y);hi=mx(x,y);overlap=x+y-h
def bonus(v):return mx(0,mn(v,h-v)-2*s)
check('normalized',quota,And(p==x+bonus(x),q==y+bonus(y),
    g==mx(0,lo-s,mn(2*lo,hi)-3*s),overlap>=0,overlap<=lo))
check('arithmetic_window',quota,And(p+q<=h+s+g,h+g<=x+s+q,h+g<=y+s+p))
check('sides',quota,And(p<=x+s,q<=y+s,p<=h,q<=h,p>=g,q>=g,
    Or(x==0,p>g),Or(y==0,q>g)))
check('initial',quota,survives(w,w,w,w+s,w+s,w+s))
# Directly encode the 12 kinds of physical color classes as nonnegative
# integers. For each request, check the actual priority rule, all ties included.
V=range(5)
edges={(0,1),(1,2),(1,3),(2,3),(3,4)}
cliques=[(0,1),(3,4),(1,2,3)]
def independent(mask):
    return all(not (mask>>v&1 and mask>>u&1) for v,u in edges)
sets=[k for k in range(32) if independent(k)]
assert len(sets)==12
def free(k,v):return not (k>>v&1) and independent(k|(1<<v))
def decode(hist):
    quotas=[w-sum(n for k,n in hist.items() for v in C if k>>v&1) for C in cliques]
    inter=[sum(n for k,n in hist.items() if free(k,v)) for v in (1,3)]
    common=sum(n for k,n in hist.items() if free(k,1) and free(k,3))
    return (*quotas,*inter,common)
hist={k:Int('n'+str(k)) for k in sets}
raw=[sum(hist.values())==w+s]+[n>=0 for n in hist.values()]+[v==z for v,z in zip([a,b,c,i,j,t],decode(hist))]
for v in V:
    av=sum(n for k,n in hist.items() if free(k,v))
    check('available_'+str(v),raw,[a+s,i,c+s,j,b+s][v]==av)
def priority(v):
    # tag 0: neither, 1: left only, 2: right only, 3: both.
    if v in (0,4):
        cap,count,only=(a,i,1) if v==0 else (b,j,2)
        g1=threshold(a-int(v==0),b-int(v==4),c)[3]
        return [cap+s>count,And(cap+s==count,t<=g1,only==1),
                And(cap+s==count,t<=g1,only==2),And(cap+s==count,t>g1)]
    if v in (1,3):
        return [False,And(v==1,i>t),And(v==3,j>t),(i if v==1 else j)==t]
    l,r,_,_=threshold(a,b,c-1)
    out=c+s>i+j-t
    left=And(i>l,i>t);right=And(j>r,j>t)
    return [out,And(Not(out),left),And(Not(out),right),And(Not(out),Not(left),Not(right))]
for v in V:
    feasible=[k for k in sets if free(k,v)]
    positive=[x>0 for x,C in zip([a,b,c],cliques) if v in C]
    assumptions=quota+raw+positive+[survives(a,b,c,i,j,t)]
    pr=priority(v)
    def selected(k):return And(hist[k]>0,pr[int(free(k,1))+2*int(free(k,3))])
    check('choice_exists_'+str(v),assumptions,Or(*[selected(k) for k in feasible]))
    for k in feasible:
        nxt=hist.copy()
        nxt[k]-=1;nxt[k|(1<<v)]+=1
        state=decode(nxt)
        check('rule_'+str(v)+'_mask_'+str(k),assumptions+[selected(k)],
              And(*[z>=0 for z in state],survives(*state)))
