"""Full nonlinear arm: balanced elimination of pair blocks and task-level QP.
No removal of original velocity penalties. Matrices in physical joint order
unless they have an explicit pair index."""
import sys
from pathlib import Path
from dataclasses import dataclass
import numpy as np
from scipy.optimize import nnls,brentq
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'nonlinear'))
from model import make_arm, circles, contacts, points, budget, jac, ALPHA, GAMMA


def T(a):
    return a.swapaxes(-1,-2)


def inverse2(a):
    det=a[:,0,0]*a[:,1,1]-a[:,0,1]*a[:,1,0]
    assert np.all(det>0)
    out=a[:,::-1,::-1].copy()
    out[:,0,1]*=-1
    out[:,1,0]*=-1
    return out/det[:,None,None]


def summarize(d,e,b):
    """Cyclic reduction: d[i]=Hii, e[i]=H(i,i+1 mod M); b contains all RHS."""
    stack=[]
    gram=np.zeros((b.shape[-1],b.shape[-1]))
    while len(d)>2:
        dl,dr=d[0::2],d[1::2]
        left,right=e[0::2],e[1::2]
        even,odd=b[0::2],b[1::2]
        inv=inverse2(dr)
        L,R=left@inv,T(right)@inv
        d=dl-L@T(left)-np.roll(R@right,1,axis=0)
        e=-L@right
        b=even-L@odd-np.roll(R@odd,1,axis=0)
        part=inv@odd
        gram+=np.sum(T(odd)@part,axis=0)
        stack.append((T(L),T(R),part))
    u=e[0]+e[1].T
    H=np.block([[d[0],u],[u.T,d[1]]])
    root=np.linalg.solve(H,b.reshape(4,-1))
    gram+=b.reshape(4,-1).T@root
    def recover(weights):
        ret=(root@weights).reshape(2,2,-1)
        for L,R,z in reversed(stack):
            odd=z@weights-L@ret-R@np.roll(ret,-1,axis=0)
            ret=np.stack((ret,odd),axis=1).reshape(-1,2,weights.shape[1])
        return ret
    return gram,recover


def tree_solve(d,e,b):
    return summarize(d,e,b)[1](np.eye(b.shape[2]))


@dataclass
class Result:
    x: np.ndarray
    cost: float
    lower: float
    iterations: int
    violation: float
    slope: float


class Arm:
    def __init__(self,q,centers):
        self.n=n=len(q)
        assert n>=8 and n&(n-1)==0
        h=n//2
        self.h=h
        theta=np.cumsum(q)
        self.w=.6+1.4*np.cos(theta[:h]-theta[h:])**2
        C,self.gap,self.normal,self.nearest=contacts(q,centers)
        J=jac(q)[:2]
        self.y=J[1]/np.linalg.norm(J[1])
        self.A=np.vstack((J[:1],C))*budget(n)
        self.perm=np.arange(n).reshape(2,h).T
        self.R=np.vstack((self.y,self.A))
        self.scale=np.linalg.norm(self.R,axis=1)
        self.rows=self.R/self.scale[:,None]
        if np.linalg.matrix_rank(self.rows)!=len(self.rows):
            raise ValueError('Dependent task rows: merge redundant rows or use full fallback')

    def cost(self,x):
        h=self.h
        a=x[:h]-x[h:]
        b=x[h:-1]-x[1:h]
        return float(x@x+.5*np.sum(np.diff(x)**2)+self.w@(a*a)+
                     (GAMMA/4)*(np.sum(a**4)+np.sum(b**4)))

    def system(self,x):
        """Return gradient and Hessian blocks using the folded interaction graph."""
        h=self.h
        a=x[:h]-x[h:]
        b=x[h:-1]-x[1:h]
        g=2*x.copy()
        adj=x[:-1]-x[1:]
        g[:-1]+=adj
        g[1:]-=adj
        p=2*self.w*a+GAMMA*a**3
        k=GAMMA*b**3
        g[:h]+=p
        g[h:]-=p
        g[h:-1]+=k
        g[1:h]-=k
        p=2*self.w+3*GAMMA*a*a
        k=3*GAMMA*b*b
        d=np.empty((h,2,2))
        d[:,0,0]=d[:,1,1]=4+p
        d[0,0,0]-=1
        d[-1,1,1]-=1
        d[:,0,1]=d[:,1,0]=-p
        d[:-1,1,1]+=k
        d[1:,0,0]+=k
        e=np.zeros_like(d)
        e[:-1,0,0]=e[:-1,1,1]=-1
        e[:-1,1,0]=-k
        e[-1,0,1]=-1
        return g,d,e

    def optimum(self,v,b,free=False,backend='tree'):
        """Minimise original F for a hand rate v, or with horizontal rate free.
        Each SQP subproblem has the original linear constraints. Use the exact
        Hessian, two-sided elimination, and a small dual QP with mixed signs."""
        I=np.r_[0,2:len(self.R)] if free else np.arange(len(self.R))
        rows=self.rows[I]
        t=np.r_[0.,v,b][I]/self.scale[I]
        eq=1 if free else 2
        x=np.zeros(self.n)
        for iteration in range(1,61):
            g,d,e=self.system(x)
            rhs=np.column_stack((g,rows.T))
            if backend=='tree':
                block,recover=summarize(d,e,rhs[self.perm])
            elif backend=='dense':
                H=np.zeros((self.n,self.n))
                for i in range(self.h):
                    J=self.perm[i]; B=self.perm[(i+1)%self.h]
                    H[np.ix_(J,J)]=d[i]
                    H[np.ix_(J,B)]=e[i]
                    H[np.ix_(B,J)]=e[i].T
                sol=np.linalg.solve(H,rhs)
            elif backend=='band':
                # Same physical graph, one banded solve with a rank-one
                # correction for the closing edge, for the speed baseline.
                from scipy.linalg import solveh_banded
                band=np.zeros((3,self.n))
                band[0]=np.diagonal(d,axis1=1,axis2=2).ravel()
                band[1,::2]=d[:,1,0]
                band[1,1:-1:2]=e[:-1,1,0]
                band[2,:-2]=-1
                link=np.zeros(self.n); link[1]=1.; link[-2]=-1.
                band[0]-=link*link
                U=solveh_banded(band,np.column_stack((rhs[self.perm].reshape(self.n,-1),link)),lower=True)
                X,c=U[:,:-1],U[:,-1]
                sol=(X-np.outer(c,(link@X)/(1+link@c))).reshape(self.h,2,-1).transpose(1,0,2).reshape(self.n,-1)
            else:
                raise ValueError(backend)
            if backend!='tree':
                block=rhs.T@sol
            G=block[1:,1:]
            r=t-rows@x+block[1:,0]
            Z=np.linalg.solve(G[:eq,:eq],np.column_stack((r[:eq],G[:eq,eq:])))
            S=G[eq:,eq:]-G[eq:,:eq]@Z[:,1:]
            L=np.linalg.cholesky((S+S.T)/2)
            mult=nnls(L.T,np.linalg.solve(L,r[eq:]-G[eq:,:eq]@Z[:,0]))[0]
            lam=np.r_[Z[:,0]-Z[:,1:]@mult,mult]
            weights=np.r_[-1.,lam]
            if backend=='tree':
                direction=recover(weights[:,None])[:,:,0].T.ravel()
            else:
                direction=sol@weights
            goal=x+direction
            if iteration==1:
                x=goal
                continue
            f=self.cost(x)
            slack=rows@x-t
            err=max(max(abs(slack[:eq])),max(-slack[eq:]))
            residual=g-rows.T@lam
            lower=f-lam@slack-.25*(residual@residual)
            if abs(f-lower)<1e-10*(1+f) and err<1e-9:
                return Result(x,f,lower,iteration,err,0. if free else lam[1]/self.scale[1])
            delta=goal-x
            step=1.
            while self.cost(x+step*delta)>f+.01*step*(g@delta)+1e-13:
                step*=.5
                if step<1e-11:
                    raise RuntimeError('line search')
            x=x+step*delta
        raise RuntimeError(('unresolved',f,lower,err))

    def envelope(self,b):
        """All v with cost <=1. A root tolerance is not a safety margin."""
        center=self.optimum(0,b,free=True)
        if center.cost>1+1e-9:
            return None
        if center.cost>=1-1e-9:
            raise RuntimeError('near-tangency: refine first')
        v0=float(self.A[0]@center.x)
        # x.x<=1 follows from K>=I.
        cap=self.scale[1]
        ends=[]
        calls=1
        for far in (-cap,cap):
            cache={}
            def residual(v):
                if v not in cache: cache[v]=self.optimum(v,b)
                return cache[v].cost-1.
            # Use smaller segments around the optimum before evaluating far-away costs.
            high=far
            for k in range(1,30):
                probe=v0+(far-v0)*min(1.,2.**(k-10))
                if residual(probe)>=0:
                    high=probe
                    break
            v=brentq(residual,min(v0,high),max(v0,high),xtol=2e-11)
            ends.append((v,cache[v].x))
            calls+=len(cache)
        return ends,calls
