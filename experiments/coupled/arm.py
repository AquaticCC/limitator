"""n independent planar revolute joints. Angles in radians. NumPy only."""
import numpy as np


def posture(n, rng):
    # Vary absolute link headings smoothly, then convert to relative joint angles.
    t=(np.arange(n)+.5)/n
    z=rng.uniform(-1,1,6)
    headings=(.6+.18*z[0]+(1.8+.36*z[1])*t+
              (.35+.12*z[2])*np.sin(2*np.pi*t)+.12*z[3]*np.cos(2*np.pi*t)
              +.08*z[4]*np.sin(4*np.pi*t)+.05*z[5]*np.cos(6*np.pi*t))
    return np.diff(headings,prepend=0.)


def points(q):
    a=np.cumsum(q)
    return 4/len(q)*np.cumsum(np.stack([np.cos(a),np.sin(a)],axis=1),axis=0)


def jac(q, normal=(1.,0.)):
    """x,y of hand and directional velocity of middle joint."""
    n=len(q)
    p=points(q)
    before=np.vstack((np.zeros(2),p[:-1]))
    def rows(k):
        arm=p[k-1]-before[:k]
        result=np.zeros((2,n))
        result[:,:k]=np.vstack((-arm[:,1],arm[:,0]))
        return result
    return np.vstack((rows(n),np.array(normal)@rows(n//2)))


def metric(n, graph):
    """Return joint-speed metric and extra long edges, in zero-based indices."""
    K=np.eye(n)
    def add(i,j,w):
        K[i,i]+=w
        K[j,j]+=w
        K[i,j]-=w
        K[j,i]-=w
    for i in range(n-1):
        add(i,i+1,.5)
    if graph=='chain':
        pairs=[]
    elif graph in ('sparse','paired'):
        pairs=[(i,i+n//2) for i in range(0,n//2,4 if graph=='sparse' else 1)]
    else:
        raise ValueError(graph)
    for i,j in pairs:
        add(i,j,2.)
    return K,pairs


def budget(n):
    return .2*np.sqrt(32/n)


def response(J,K):
    return J@np.linalg.solve(K,J.T)


def three(G):
    # Eliminate hand y before the two active ports (hand x, elbow normal).
    H=G[np.ix_([0,2],[0,2])]-np.outer(G[[0,2],1],G[1,[0,2]])/G[1,1]
    return H[0,0],H[0,1],H[1,1]


def limit(G,V,r):
    """Maximum guaranteed elbow rate for all |v|<=V, hand vertical rate zero.
    Even singular restricted subsets are handled conservatively via bounds().
    """
    a,c,d=three(G)
    if a<=1e-13:
        return np.full_like(np.asarray(V,dtype=float),-np.inf)
    available=r*r-V**2/a
    s=d-c*c/a
    if s< -1.e-9:
        raise ArithmeticError('negative projected compliance')
    return np.where(available>=0,np.sqrt(np.maximum(available,0.)*max(0.,s))
                    -abs(c/a)*V,-np.inf)


def independent(J,K,V,r):
    """Reference in full joint coordinates, whitening and null-space projection.
    Uses neither the response matrix nor Schur elimination of task variables.
    """
    L=np.linalg.cholesky(K)
    W=np.linalg.solve(L,J.T).T
    y=np.linalg.lstsq(W[:2],np.array([1.,0.]),rcond=None)[0]
    Q=np.linalg.qr(W[:2].T,mode='complete')[0][:,2:]
    gain=np.linalg.norm(Q.T@W[2])
    spare=r*r-(y@y)*V**2
    return np.where(spare>=0,np.minimum((W[2]@y)*V,-(W[2]@y)*V)
                    +gain*np.sqrt(np.maximum(0.,spare)),-np.inf)


def bounds(J,K,idx,V,r):
    """Freeze unselected joints; outer relaxation drops all edges incident on them."""
    Kss=K[np.ix_(idx,idx)]
    U=np.linalg.solve(Kss,J[:,idx].T)
    lo=J[:,idx]@U
    # Unselected influence enters only via the aggregate J J^T. In the
    # experiment we compute it directly (all joint geometry must be available).
    JS=J[:,idx]
    internal=Kss-np.diag(Kss.sum(axis=1)-1)
    hi=JS@np.linalg.solve(internal,JS.T)+(J@J.T-JS@JS.T)
    if np.linalg.eigvalsh(lo)[0]<1e-10:
        return np.full_like(V,-np.inf),limit(hi,V,r)
    return limit(lo,V,r),limit(hi,V,r)


def command(J,K,v,b):
    """Minimum effort for prescribed two hand rates v and elbow rate >= b."""
    W=np.linalg.solve(K,J.T)
    G=J@W
    u=W[:,:2]@np.linalg.solve(G[:2,:2],v)
    if J[2]@u<b:
        u=W@np.linalg.solve(G,np.r_[v,b])
    return u

def three_probes(J,K):
    """Unit generalized loads, clamped vertical hand rate, read three rates."""
    n=len(K)
    system=np.zeros((n+1,n+1))
    system[:n,:n]=K
    system[n,:n]=system[:n,n]=J[1]
    rates=[]
    for j in [0,2]:
        u=np.linalg.solve(system,np.r_[J[j],0])[:n]
        assert abs(J[1]@u)<1e-10
        rates.append(J[[0,2]]@u)
    assert abs(rates[0][1]-rates[1][0])<1e-9
    return np.array([rates[0][0],rates[0][1],rates[1][1]])
