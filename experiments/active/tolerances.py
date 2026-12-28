"""Change allowable excess budget, keeping the plant and task unchanged."""
from subspace import Arm,HERE,build,compress,write
import numpy as np

if __name__=='__main__':
    rows=[]
    for tol in (.03,.003,.001):
        for n in (32,64,128,256,512,1024):
            for seed in range(20,24):
                with np.load(HERE/'interfaces'/f'n{n}_m4_s{seed}.npz') as f:
                    a=Arm(f['pose'],f['centers'])
                    b=f['b']
                    ends=[(w,None) for w in f['speeds'][[0,-1]]]
                table,_=build(a,b,ends,tol*.4)
                B,W,chosen,hist=compress(a,b,table,tol)
                costs=np.array([a.cost(B@z) for z in W])
                assert max(costs)<1+1e-8 and hist[-1][1]<=tol
                rows.append(dict(n=n,seed=seed,m=4,tolerance=tol,rank=B.shape[1],anchors=len(table),
                                 bound=hist[-1][1],sigma_min=np.linalg.svd(a.R,compute_uv=False)[-1]))
            write('tolerances.csv',rows)
            print(tol,n,[r['rank'] for r in rows[-4:]],flush=True)
