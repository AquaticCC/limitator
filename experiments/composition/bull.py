"""Three pools in a path. Counts only, exact integers."""
from functools import lru_cache
@lru_cache(maxsize=128)
def bounds(s,a,b,c):
    h=min(a+b,c)
    f=max(min(a,c),min(h,2*a)-2*s)
    j=max(min(b,c),min(h,2*b)-2*s)
    g=max(0,min(a,b,c)-s,min(2*a,2*b,max(a,b),c)-3*s)
    return f,j,h,g

def viable(s,state):
    a,b,c,i,j,t=state
    f,k,h,g=bounds(s,a,b,c)
    return i>=f and j>=k and i+j-t>=h and t>=g

def moves(s,state):
    a,b,c,i,j,t=state
    if a:
        opts=[]
        if a+s>i:opts.append(('outside',(a-1,b,c,i,j,t)))
        if i>t:opts.append(('I',(a-1,b,c,i-1,j,t)))
        if t:opts.append(('both',(a-1,b,c,i-1,j,t-1)))
        yield 'x',opts
    if b:
        opts=[]
        if b+s>j:opts.append(('outside',(a,b-1,c,i,j,t)))
        if j>t:opts.append(('J',(a,b-1,c,i,j-1,t)))
        if t:opts.append(('both',(a,b-1,c,i,j-1,t-1)))
        yield 'z',opts
    if c:
        opts=[]
        if c+s>i+j-t:opts.append(('outside',(a,b,c-1,i,j,t)))
        if i>t:opts.append(('I',(a,b,c-1,i-1,j,t)))
        if j>t:opts.append(('J',(a,b,c-1,i,j-1,t)))
        if t:opts.append(('both',(a,b,c-1,i-1,j-1,t-1)))
        yield 'y',opts
    if a*c:
        opts=[]
        if i>t:opts.append(('I',(a-1,b,c-1,i-1,j,t)))
        if t:opts.append(('both',(a-1,b,c-1,i-1,j-1,t-1)))
        yield 'A',opts
    if b*c:
        opts=[]
        if j>t:opts.append(('J',(a,b-1,c-1,i,j-1,t)))
        if t:opts.append(('both',(a,b-1,c-1,i-1,j-1,t-1)))
        yield 'B',opts

def check(s,w):
    count=edges=0
    for a in range(w+1):
     for b in range(a,w+1):
      for c in range(w+1):
       f,k,h,g=bounds(s,a,b,c)
       for i in range(f,min(a,c)+s+1):
        for j in range(k,min(b,c)+s+1):
         for t in range(max(g,i+j-c-s),min(i,j,i+j-h)+1):
            st=a,b,c,i,j,t
            count+=1
            for r,opts in moves(s,st):
                edges+=1
                if not any(viable(s,state) for _,state in opts):
                    print('FAIL',s,w,st,(f,k,h,g),r,opts,[(state,bounds(s,*state[:3])) for _,state in opts],flush=True)
                    return False
    print('PASS',s,w,count,edges,flush=True)
    return count,edges
if __name__=='__main__':
 for s in range(1,6):
    if not check(s,6*s):break
