"""Counterexample search in quantifier-free linear integer arithmetic.
Run with z3-solver on PYTHONPATH. No bound on the number of labels."""
from z3 import Ints,And,Or,Not,If,Solver,unsat,get_version_string
from functools import reduce
def lo(*args): return reduce(lambda x,y:If(x<y,x,y),args)
def hi(*args): return reduce(lambda x,y:If(x>y,x,y),args)
s,a,b,c,i,j,t=Ints('s a b c i j t')
def limits(a,b,c):
    return (hi(lo(a,c),lo(2*a,a+b,c)-2*s),
            hi(lo(b,c),lo(2*b,a+b,c)-2*s),
            lo(a+b,c),
            hi(0,lo(a,b,c)-s,lo(2*a,2*b,hi(a,b),c)-3*s))
def legal(a,b,c,i,j,t):
    p,q,h,g=limits(a,b,c)
    return And(a>=0,b>=0,c>=0,i<=a+s,j<=b+s,i+j-t<=c+s,
               t>=0,t<=i,t<=j,i>=p,j>=q,i+j-t>=h,t>=g)
def check(case,premise,claim):
    solver=Solver()
    solver.add(s>=1,a>=0,b>=0,c>=0,a<=6*s+1,b<=6*s+1,c<=6*s+1,premise,Not(claim))
    res=solver.check()
    print(case,res,flush=True)
    if res!=unsat:raise AssertionError(solver.model())
print('Z3',get_version_string())
p,q,h,g=limits(a,b,c)
check('inequalities',True,And(p<=a+s,q<=b+s,p<=h,q<=h,h+g<=a+s+q,h+g<=b+s+p,p+q<=c+s+g))
check('strict',And(a>=1,c>=1),p>g)
check('initial',And(a==b,b==c),legal(a,b,c,a+s,a+s,a+s))
ok=legal(a,b,c,i,j,t)
check('left',And(ok,a>0),Or(
    And(a+s>i,legal(a-1,b,c,i,j,t)),
    And(i>t,legal(a-1,b,c,i-1,j,t)),
    And(t>0,legal(a-1,b,c,i-1,j,t-1))))
check('right',And(ok,b>0),Or(
    And(b+s>j,legal(a,b-1,c,i,j,t)),
    And(j>t,legal(a,b-1,c,i,j-1,t)),
    And(t>0,legal(a,b-1,c,i,j-1,t-1))))
check('center',And(ok,c>0),Or(
    And(c+s>i+j-t,legal(a,b,c-1,i,j,t)),
    And(i>t,legal(a,b,c-1,i-1,j,t)),
    And(j>t,legal(a,b,c-1,i,j-1,t)),
    And(t>0,legal(a,b,c-1,i-1,j-1,t-1))))
check('left_joint',And(ok,a>0,c>0),Or(
    And(i>t,legal(a-1,b,c-1,i-1,j,t)),
    And(t>0,legal(a-1,b,c-1,i-1,j-1,t-1))))
check('right_joint',And(ok,b>0,c>0),Or(
    And(j>t,legal(a,b-1,c-1,i,j-1,t)),
    And(t>0,legal(a,b-1,c-1,i-1,j-1,t-1))))
