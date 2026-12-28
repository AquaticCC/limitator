"""Unit-free planar arm. No robot commands. Requires NumPy and SciPy."""
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import minimize
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'coupled'))
from arm import posture,points,jac,budget

GAMMA=200.
RADIUS=.055
ALPHA=2.


def make_arm(n,seed):
    rng=np.random.default_rng(seed)
    q=posture(n,rng)
    return q


def circles(q,m,seed):
    """Distinct circles along the arm. Side alternates; jitter is seeded."""
    rng=np.random.default_rng(seed)
    n=len(q)
    p=points(q)
    # First 1,2,4,8 points form nested sets along the length.
    ids=np.rint(n*np.array([.50,.25,.75,.375,.625,.125,.875,.8125])[:m]).astype(int)-1
    theta=np.cumsum(q)[ids]+rng.uniform(-.08,.08,m)
    perp=np.column_stack((np.sin(theta),-np.cos(theta)))
    sides=np.array([1,-1,1,-1,-1,1,1,-1])[:m]
    return p[ids]+(.085*perp)*sides[:,None]


def contacts(q,centers):
    """Exact closest points on all straight segments. Positive normal points out."""
    n=len(q)
    p=points(q)
    start=np.vstack((np.zeros(2),p[:-1]))
    delta=p-start
    t=np.clip(np.sum((centers[:,None,:]-start)*delta,axis=2)/(4/n)**2,0.,1.)
    cp=start+t[:,:,None]*delta
    diff=cp-centers[:,None,:]
    lengths=np.linalg.norm(diff,axis=2)
    k=np.argmin(lengths,axis=1)
    i=np.arange(len(k))
    dist=lengths[i,k]
    assert np.min(dist)>1e-8
    norm=diff[i,k]/dist[:,None]
    lever=cp[i,k,None,:]-start[None,:,:]
    rows=norm[:,None,1]*lever[:,:,0]-norm[:,None,0]*lever[:,:,1]
    rows[np.arange(n)[None,:]>k[:,None]]=0
    return rows,dist-RADIUS,norm,k


def coupling(q):
    """Posture-dependent stiffness and a nested sequence of remote speed pairs."""
    n=len(q); h=n//2
    eye=np.eye(n)
    adj=eye[1:]-eye[:-1]
    pair=eye[:h]-eye[h:]
    angles=np.cumsum(q)
    w=.6+1.4*np.cos(angles[:h]-angles[h:])**2
    K=eye+.5*adj.T@adj+pair.T@(w[:,None]*pair)
    order=[int(f'{j:0{(h-1).bit_length()}b}'[::-1],2) for j in range(h)]
    # Every second path edge connects the far half to the next near-side joint.
    D=np.vstack((pair[order],eye[h:-1]-eye[1:h]))/np.sqrt(2.)
    return K,D


def problem(q,centers):
    C,gap,norm,k=contacts(q,centers)
    K,D=coupling(q)
    J=jac(q)[:2]
    # x is dimensionless qdot/budget(n); physical task rates use A x.
    A=np.vstack((J[:1],C))*budget(len(q))
    y=J[1]/np.linalg.norm(J[1])
    return K,D,A,y,gap,norm,k


def value(x,K,D,gamma=GAMMA):
    return float(x@K@x+gamma*np.sum((D@x)**4))


def solve(K,D,A,y,target,lifted=None,gamma=GAMMA):
    """Direct primal solver. Rows of A give hand x equality then gap inequalities.
    y=None for the reduced problem, where vertical motion is eliminated."""
    E=A[:1] if y is None else np.vstack((A[0],y))
    f=target[:1] if y is None else np.r_[target[0],0.]
    M=np.vstack((E,A[1:]))
    rhs=np.r_[f,target[1:]]
    norms=np.linalg.norm(M,axis=1)
    M=M/norms[:,None]; rhs=rhs/norms
    eq=len(E)
    if lifted is None:
        start=np.linalg.lstsq(M,rhs,rcond=None)[0]
    else:
        start=lifted
    def objective(x):
        z=D@x; v=K@x
        return x@v+gamma*np.sum(z**4),2*v+4*gamma*(D.T@(z**3))
    cons=[dict(type='eq',fun=lambda x:M[:eq]@x-rhs[:eq],jac=lambda x:M[:eq]),
          dict(type='ineq',fun=lambda x:M[eq:]@x-rhs[eq:],jac=lambda x:M[eq:])]
    res=minimize(objective,start,method='SLSQP',jac=True,constraints=cons,
                 options={'ftol':2e-12,'maxiter':400})
    err=max(np.max(abs(M[:eq]@res.x-rhs[:eq])),np.max(rhs[eq:]-M[eq:]@res.x))
    if err>1e-7 or (not res.success and res.status!=8):
        raise RuntimeError((res.message,res.fun,err,len(K),len(D)))
    # Strong convexity with Hessian >=2I in original or whitened coordinates.
    # Any nonnegative inequality multipliers give a lower bound by minimizing
    # a quadratic minorant of the Lagrangian, independent of convergence flags.
    mult=res.multipliers.copy()
    mult[eq:]=np.maximum(0,mult[eq:])
    obj,grad=objective(res.x)
    residual=grad-M.T@mult
    lower=obj-(M@res.x-rhs)@mult-.25*(residual@residual)
    return res.x,float(obj),float(lower),float(err)


def reduce(K,A,y,D):
    """Compute an orthonormal port span in K coordinates, vertical rate locked."""
    L=np.linalg.cholesky(K)
    h=np.linalg.solve(L,y); h/=np.linalg.norm(h)
    rows=np.linalg.solve(L,np.vstack((A,D)).T)
    rows-=np.outer(h,h@rows)
    left,s,_=np.linalg.svd(rows,full_matrices=False)
    r=int(np.sum(s>s[0]*1e-10))
    B=np.linalg.solve(L.T,left[:,:r])
    assert np.linalg.norm(y@B)<1e-9
    return B


def reduced_solve(B,A,D,target,gamma=GAMMA):
    z,f,lower,err=solve(np.eye(B.shape[1]),D@B,A@B,None,target,gamma=gamma)
    return B@z,f,lower,err


def both(K,D,A,y,V,b,compressed=True):
    B=reduce(K,A,y,D) if compressed else None
    out=[]
    for side in [-1,1]:
        t=np.r_[side*V,b]
        res=reduced_solve(B,A,D,t) if compressed else solve(K,D,A,y,t)
        out.append(res)
    return out


def cost(results):
    return max(t[1] for t in results)
