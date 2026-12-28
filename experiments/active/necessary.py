"""Necessary ranks for a linear action space, from energy outside a subspace.
A finite set supplies a lower bound, while the controller covers a continuum."""
from subspace import Arm,HERE,write
import numpy as np
import csv

def analysis(path):
    with np.load(path) as data:
        a=Arm(data['pose'],data['centers'])
        b=data['b']
        speeds=data['speeds']
        B=data['joint_basis']
    refs=[a.optimum(v,b,backend='band') for v in speeds]
    X=np.column_stack([u.x for u in refs])
    U,V=np.split(X,2)
    # Euclidean feature matrix with squared norm exactly x^T K x.
    T=np.vstack((X,np.diff(X,axis=0)/np.sqrt(2.),np.sqrt(a.w[:,None])*(U-V)))
    errs=np.sqrt([max(0.,u.cost-u.lower)+1e-9 for u in refs])
    widths=np.sqrt([min(.01,max(0.,1.-u.lower))+1e-9 for u in refs])+errs
    def witness(ids,r):
        s=np.linalg.svd(T[:,ids],compute_uv=False)
        return float(s[r:]@s[r:]-np.sum(widths[ids]**2))
    ids=[0,len(refs)-1]
    one=witness(ids,1)
    assert one>1e-6
    # Try the whole sample, then add a single worst knot at a time. A positive
    # witness excludes that rank. A negative witness is inconclusive.
    record={}
    lower=2
    for r in (2,3,4):
        score,j=max((witness(ids+[j],r),j) for j in range(1,len(refs)-1) if j not in ids)
        ids.append(j)
        score=max(score,witness(list(range(len(refs))),r))
        if score>1e-6:lower=r+1
        record[f'excess_{r}']=score
    assert lower<=B.shape[1]
    return dict(interface=path.stem,lower=lower,upper=B.shape[1],excess_1=one,**record,subset=' '.join(map(str,ids)))

if __name__=='__main__':
    results=[analysis(path) for path in sorted((HERE/'interfaces').glob('*.npz'))]
    write('necessary.csv',results)
    from collections import Counter
    print(Counter((r['lower'],r['upper']) for r in results))
