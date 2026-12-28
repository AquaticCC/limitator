"""Build an adaptive one-dimensional action interface with valid local error bounds."""
from hierarchy import *
from model import problem, solve,reduce,reduced_solve
from test_pressure import write,HERE
from time import perf_counter


def bound(l,r):
    # On [l,r] the value of interpolating actions is <= the linear chord of
    # costs. The minimum of the two gaps to supporting lines is bounded above
    # by the weighted average with weights 1-t,t. t*(1-t) <= 1/4.
    v,x=l; w,z=r
    return max(0,x.cost-x.lower,z.cost-z.lower)+max(0,z.slope-x.slope)*(w-v)/4


def build(a,b,ends,tol):
    nodes={v:a.optimum(v,b) for v,_ in ends}
    leaves=[]
    def split(v,w):
        gap=bound((v,nodes[v]),(w,nodes[w]))
        if gap<=tol:
            leaves.append(gap)
            return
        mid=(v+w)/2
        assert v<mid<w
        nodes[mid]=a.optimum(mid,b)
        split(v,mid)
        split(mid,w)
    split(ends[0][0],ends[1][0])
    return sorted(nodes.items()),max(leaves)


def action(table,v):
    # Local controller, shown using a list. Could be indexed by binary search.
    for (u,x),(w,z) in zip(table,table[1:]):
        if u-1e-12<=v<=w+1e-12:
            t=(v-u)/(w-u)
            return x.x*(1-t)+z.x*t
    raise ValueError('outside interval')


def scenario(n,seed,m,tol=.01):
    q=make_arm(n,seed); centers=circles(q,m,seed+200)
    a=Arm(q,centers)
    # Matched physical rates for each n. 8-contact stress has a smaller demand.
    b=np.full(m,.008 if m<8 else .0015)
    start=perf_counter()
    ends,calls=a.envelope(b)
    # Round the two numerical roots inward; dual supports bound any lost width.
    raw=np.array([x[0] for x in ends])
    vs=raw+(raw.mean()-raw)*1e-8
    ends=[(v,None) for v in vs]
    table,ub=build(a,b,ends,tol)
    build_ms=1e3*(perf_counter()-start)
    assert table[0][1].slope<0<table[-1][1].slope
    miss=sum((1-x.lower)/abs(x.slope) for v,x in (table[0],table[-1]))
    widths=vs[1]-vs[0]
    assert 0<=miss<1e-6
    assert max(x.cost for v,x in table)<=1+1e-10
    assert max(x.violation for v,x in table)<1e-8
    data=[]
    grid=np.linspace(vs[0],vs[1],41)
    candid=[]
    for v in grid:
        best=a.optimum(v,b)
        candid.append(best.x)
        simple=action([table[0],table[-1]],v)
        fine=action(table,v)
        f,g=a.cost(simple),a.cost(fine)
        for x in (simple,fine):
            assert a.cost(x)<=1+1e-9 and np.max(np.abs(a.R[:2]@x-[0,v]))<1e-8
            assert max(b-a.A[1:]@x)<1e-8
        assert g-best.lower<=ub+1e-8
        data.append(dict(n=n,seed=seed,m=m,v=v,opt=best.cost,single=f,adaptive=g))
    # Direct original variables, and fixed quadratic task basis under FULL cost.
    ref_err=[]; baseline=[]
    if n<=128:
        K,D,A,y,*_=problem(q,centers)
        B=reduce(K,A,y,D[:0])
        for i in [0,10,20,30,40]:
            target=np.r_[grid[i],b]
            ref=solve(K,D,A,y,target)
            ref_err.append(abs(ref[1]-data[i]['opt']))
            if i in (0,40):
                baseline.append(reduced_solve(B,A,D,target)[1])
        assert max(ref_err)<1e-6
    # Full nonlinearity has rank n-1 on y-perp if its constant null
    # vector is not in y-perp. Check the intersection explicitly.
    assert abs(a.y.sum())>1e-6
    sv=np.linalg.svd(np.stack(candid),compute_uv=False)
    return dict(n=n,m=m,seed=seed,raw_rank=n-1,port=m+2,summary=(m+2)*(m+3)//2+m+2,
                depth=int(np.log2(n))-2,low=vs[0],high=vs[1],loss_bound=miss/widths,
                segments=len(table)-1,build_ms=build_ms,opt_calls=calls+len(table),
                peak_single_gap=max(t['single']-t['opt'] for t in data),
                peak_adaptive_gap=max(t['adaptive']-t['opt'] for t in data),gap_bound=ub,
                anchor_resid=max(x.violation for v,x in table),
                observed_linear_rank=int(sum(sv>sv[0]*1e-7)),
                full_cost_error=max(ref_err,default=''),
                fixed_failed_ends=sum(z>1+1e-6 for z in baseline) if baseline else ''),data


def main():
    results=[];curves=[]
    for n in [32,64,128,256,512,1024]:
        for m in ([4,1,2,8] if n==64 else [4]):
            for seed in [20,21,22,23]:
                r,sub=scenario(n,seed,m)
                print(n,m,seed, r['segments'],r['peak_single_gap'],r['peak_adaptive_gap'],flush=True)
                results.append(r)
                curves+=sub
            write('envelopes.csv',results)
            write('curves.csv',curves)


if __name__=='__main__':
    main()
