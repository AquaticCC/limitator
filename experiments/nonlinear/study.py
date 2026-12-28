"""Fixed-seed factorial test, two endpoint queries per case. No path enumeration."""
from model import *
import csv, os
HERE=Path(__file__).resolve().parent


def write(file,rows):
    with (HERE/file).open('w',newline='',encoding='utf8') as out:
        c=csv.DictWriter(out,fieldnames=rows[0]); c.writeheader(); c.writerows(rows)


def compare(K,D,A,y,V,b):
    B=reduce(K,A,y,D)
    raw=both(K,D,A,y,V,b,False)
    reduced=[reduced_solve(B,A,D,np.r_[s*V,b]) for s in (-1,1)]
    probes=np.linspace(-V,V,5)[1:-1]
    # A convex interpolation is a feasible witness for every intermediate hand rate.
    for v in probes:
        w=.5*(v/V+1)
        x=(1-w)*reduced[0][0]+w*reduced[1][0]
        assert value(x,K,D)<=cost(reduced)+1e-8
        assert max(abs(A[0]@x-v),abs(y@x),max(b-A[1:]@x))<1e-8
    gap=max(abs(t[1]-t[2]) for t in raw+reduced)
    error=max(abs(t[1]-u[1]) for t,u in zip(raw,reduced))
    resid=max(t[3] for t in raw+reduced)
    if error>1e-6 or gap>1e-5 or resid>1e-8:
        raise RuntimeError(('error/gap/resid',error,gap,resid))
    if (cost(raw)<=1)!=(cost(reduced)<=1): raise AssertionError('decision')
    x=raw[int(raw[1][1]>raw[0][1])][0]
    active=int((np.abs(A[1:]@x-b)<1e-7).sum())
    # Check estimated Gram matrix against direct locked-y virtual port probes.
    F=np.vstack((A,D))
    M=np.zeros((len(K)+1,len(K)+1))
    M[:-1,:-1]=K; M[-1,:-1]=M[:-1,-1]=y
    G=F@np.linalg.solve(M,np.vstack((F.T,np.zeros(len(F)))))[:-1]
    diff=np.max(abs(G-(F@B)@(F@B).T))
    assert diff<1e-9
    return dict(rank=B.shape[1],active=active,full_cost=cost(raw),compressed_cost=cost(reduced),
                cost_error=error,gram_error=diff,dual_gap=gap,violation=resid)


def sample(n,m,seed):
    q=make_arm(n,seed)
    centers=circles(q,m,seed+200)
    K,D,A,y,g,norm,k=problem(q,centers)
    assert min(g)>0
    if m>1: assert min(np.linalg.norm(centers[i]-centers[j]) for j in range(m) for i in range(j))>2*RADIUS
    rng=np.random.default_rng(1000+seed)
    V=rng.uniform(.06,.22)
    b=rng.uniform(.004,.035,m)
    f0=cost(both(K,D[:0],A,y,V,b,False))
    return K,D,A,y,V/np.sqrt(f0),b/np.sqrt(f0),q,centers,g


def hierarchy(K,D,A,y,V,b):
    # Initial quadratic relaxation. Rank remote quartic terms by contribution
    # at either relaxed endpoint, inspecting all terms (not a sensor saving).
    base=both(K,D[:0],A,y,V,b)
    score=np.max(np.abs(D@np.stack([t[0] for t in base]).T),axis=1)
    order=np.argsort(-score)
    lo=0.; hi=np.inf
    records=[]
    for p in [0,1,2,4,8,16,32,len(D)]:
        if p>len(D): continue
        take=D[order[:p]]
        sols=both(K,take,A,y,V,b) if p else base
        lo=max(lo,max(t[2] for t in sols))
        hi=min(hi,max(value(t[0],K,D) for t in sols))
        assert lo<=hi+1e-7
        records.append((p,lo,hi))
        if hi<1-1e-7 or lo>1+1e-7: break
    return records


def repeat_test():
    K,D,A,y,V,b,*_=sample(64,4,0)
    # Two pairs of collinear copies model duplicated / nested requirements.
    # Split each nonlinear term into four copies with weight 1/4.
    A2=np.vstack((A,A[1],A[2])); b2=np.r_[b,b[0]-.001,b[1]-.001]
    D2=np.repeat(D[:2],4,axis=0)/np.sqrt(2)
    orig=both(K,D[:2],A,y,V,b)
    copies=both(K,D2,A2,y,V,b2)
    assert abs(cost(orig)-cost(copies))<1e-7
    ranks=[reduce(K,a,y,d).shape[1] for a,d in [(A,D[:2]),(A2,D2)]]
    assert ranks==[7,7]
    print('duplicated constraints and features',ranks,'cost difference',abs(cost(orig)-cost(copies)))


def main():
    repeat_test()
    cases=[]; levels=[]
    for n in [64,32,128]:
        count=20 if n==64 else 6
        for m in (1,2,4,8):
            for seed in range(count):
                K,D,A,y,V,b,q,centers,g=sample(n,m,seed)
                for factor in (.80,.98,1.03):
                    for p in (0,2,8,n-1):
                        record=compare(K,D[:p],A,y,V*factor,b*factor)
                        cases.append(dict(n=n,m=m,seed=seed,scale=factor,p=p,V=V*factor,
                                          b=' '.join('%.12g'%x for x in b*factor),**record))
                        if n==64 and p==n-1:
                            for h,l,u in hierarchy(K,D,A,y,V*factor,b*factor):
                                assert l<=record['full_cost']+1e-6 and u>=record['full_cost']-1e-6
                                test='pass' if u<1-1e-7 else ('fail' if l>1+1e-7 else 'refine')
                                levels.append(dict(m=m,seed=seed,scale=factor,retained=h,lower=l,
                                                   upper=u,decision=test,truth=record['full_cost']))
            write('queries.csv',cases)
            write('refinement.csv',levels)
            print(n,m,len(cases),'completed',flush=True)
    print('max cost difference, gap, violation, gram difference')
    print(*(max(float(row[key]) for row in cases) for key in ['cost_error','dual_gap','violation','gram_error']))


if __name__=='__main__':
    main()
