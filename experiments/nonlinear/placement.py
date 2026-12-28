"""Fixed n and m. Four disjoint small circles face four links or one link."""
from study import *
from model import RADIUS

def placement(q,same):
    pts=np.vstack(([0.,0.],points(q)))
    idx=np.array([31]*4 if same else [15,23,31,47])
    start=pts[idx]
    link=pts[idx+1]-start
    direction=np.column_stack([link[:,1],-link[:,0]])/np.linalg.norm(link,axis=1)[:,None]
    foot=start+np.array([.125,.375,.625,.875])[:,None]*link
    c=foot+.009*direction
    # r=.004 for this test alone. Contact Jacobians are independent of radius.
    assert min(np.linalg.norm(c[i]-c[j]) for i in range(4) for j in range(i))>.008
    K,D,A,y,g,norm,k=problem(q,c)
    assert np.array_equal(k,idx) and max(abs(g+RADIUS-.009))<1e-9
    if same:
        assert np.max(abs(A[2]-(2*A[1]+A[4])/3))<1e-9
        assert np.max(abs(A[3]-(A[1]+2*A[4])/3))<1e-9
    return K,D[:2],A,y

def main():
    rows=[]
    for seed in range(60,80):
        for same in [True,False]:
            K,D,A,y=placement(make_arm(64,seed),same)
            rank=reduce(K,A,y,D).shape[1]
            assert rank==(5 if same else 7)
            v=.06
            b=.008*np.ones(4)
            base=cost(both(K,D,A,y,v,b,False))
            compressed=cost(both(K,D,A,y,v,b))
            outer=cost(both(K,D,A[[0,1,4]],y,v,b[[0,3]]))
            assert abs(base-compressed)<1e-7
            if same: assert abs(base-outer)<1e-7
            rows.append(dict(seed=seed,same_link=same,rank=rank,full=base,reduced=compressed,
                             endpoints_only=outer))
    write('placement.csv',rows)
    for same in [True,False]:
        sel=[r for r in rows if r['same_link']==same]
        print('same link',same,'ranks',set(r['rank'] for r in sel),'max reduced error',
            max(abs(r['full']-r['reduced']) for r in sel),'max two-contact omission error',
            max(abs(r['full']-r['endpoints_only']) for r in sel))


if __name__=='__main__':
    main()
