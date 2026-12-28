"""Four-link kinematic experiment. Run with Python 3 and NumPy, no network."""
from itertools import product
from math import pi
import numpy as np

BASE = np.array([0., pi/2, 0., 0.])
ANCHOR = [0, 3]
INNER = [1, 2]


def stiffness(c):
    edges = np.array([1., c, 1.])
    return 3*np.eye(4) - np.diag(edges, 1) - np.diag(edges, -1)


def probe(K, nodes):
    # Synthetic normalized Euler data. It is a matrix oracle, not a robot sensor.
    return np.linalg.det(K + np.diag(np.isin(np.arange(len(K)), nodes).astype(float)))


def recover(K):
    n = len(K)
    L = probe(K, [])
    P = np.array([probe(K, [i])/L for i in range(n)])
    C = np.diag(P-1)
    count = 1 + n
    for i in range(n-1):  # known path; edge weights may vanish
        sq = P[i]*P[i+1] - probe(K, [i, i+1])/L
        count += 1
        C[i, i+1] = C[i+1, i] = np.sqrt(sq if sq > 1e-13 else 0.)
    for gap in range(2, n):
        for i in range(n-gap):
            j = i+gap
            C[i, j] = C[j, i] = C[i, j-1]*C[j-1, j]/C[j-1, j-1]
    return C, count


def decoder(K):
    B = np.zeros((4,2))
    B[ANCHOR] = np.eye(2)
    B[INNER] = -np.linalg.solve(K[np.ix_(INNER, INNER)], K[np.ix_(INNER, ANCHOR)])
    return B


def fk(q):
    angles = np.cumsum(q)
    return np.array([np.cos(angles).sum(), np.sin(angles).sum(), np.cos(angles[:2]).sum()])


def jac(q):
    angles = np.cumsum(q)
    s, c = np.sin(angles), np.cos(angles)
    return np.array([-np.cumsum(s[::-1])[::-1], np.cumsum(c[::-1])[::-1],
                     [-s[0]-s[1], -s[1], 0., 0.]])


def tensor_check(B, groups):
    labels = np.array(list(product((0, 1), repeat=2)))
    vals = labels @ B.T
    # Local action labels determine exactly the tuple of incident indices.
    for i, group in enumerate(groups):
        for a,b in product(range(4), repeat=2):
            assert (abs(vals[a,i]-vals[b,i]) < 1e-10) == all(labels[a,k] == labels[b,k] for k in group)
    spans = [np.ptp([i for i,g in enumerate(groups) if k in g]) for k in range(2)]
    # Each crossing binary index contributes one bit to the flattening rank.
    sizes = [2**len(g) for g in groups]
    T = np.zeros(sizes)
    for row in labels:
        T[tuple(sum(int(row[k]) << j for j,k in enumerate(g)) for g in groups)] = 1.
    ranks = [int(np.linalg.matrix_rank(T.reshape(int(np.prod(sizes[:i])), -1))) for i in range(1,4)]
    assert abs(sum(np.log2(ranks))-sum(spans)) < 1e-10
    return ranks, sum(spans)


def solve(B, goal):
    # Constrained to the column space throughout. Local least squares only.
    m = len(goal)
    z = np.zeros(B.shape[1])
    for step in range(21):
        q = BASE + B @ z
        r = goal - fk(q)[:m]
        if np.linalg.norm(r) < 1e-10 or step == 20:
            break
        dz = np.linalg.lstsq(jac(q)[:m] @ B, r, rcond=None)[0]
        if np.linalg.norm(dz) < 1e-13:
            break
        z += dz
    return np.linalg.norm(r), np.linalg.norm(B@z), step


def trial(B, goals):
    err, motion, iters = np.array([solve(B,g) for g in goals]).T
    print(f'{int((err<1e-8).sum()):3d}/{len(err)}   max.err={max(err):.3g}   mean.step={np.mean(iters):.2f}   mean.|dq|={np.mean(motion):.6f}')


def main():
    J = jac(BASE)
    eps = 1e-6
    fd = np.array([(fk(BASE+e)-fk(BASE-e))/(2*eps) for e in eps*np.eye(4)]).T
    assert np.max(abs(J-fd)) < 1e-8
    families = {}
    for c in (1,0):
        K = stiffness(c)
        C, count = recover(K)
        rec = np.linalg.inv(C)
        error = abs(rec-K).max()
        assert error < 1e-10
        B = decoder(K)
        P = np.eye(4)[ANCHOR]
        assert np.allclose(C@P.T@np.linalg.inv(P@C@P.T),B,rtol=0,atol=1e-10)
        assert np.allclose((K@B)[INNER],0)
        labels = [[0],[0,1],[0,1],[1]] if c else [[0],[0],[1],[1]]
        ranks, cost = tensor_check(B, labels)
        print('center coupling', c, 'probes', count, 'max error', f'{error:.3g}')
        print('det K', round(np.linalg.det(K)), 'cut ranks', ranks,'ATG cost',cost,
              'det JB',round(np.linalg.det(J[:2]@B),6))
        print(B)
        families['connected' if c else 'split'] = B
    B = families['connected']
    v = np.array([0.,1.,-1.,-1.])
    assert np.allclose(J@v,[0,0,-1])
    expanded = np.column_stack((B,v))
    assert np.linalg.matrix_rank(J@expanded)==3
    families.update({'expanded':expanded,'full':np.eye(4)})
    # A new task, with desired endpoint fixed and elbow moved to the left.
    r = np.array([0.,0.,-.01])
    for key,H in families.items():
        A = J@H
        residual = np.linalg.norm(r-A@np.linalg.lstsq(A,r,rcond=None)[0])
        print(key, 'linear elbow residual', f'{residual:.9g}')
    angles = np.arange(360)*pi/180
    targets = fk(BASE)[:2] + .01*np.column_stack((np.cos(angles),np.sin(angles)))
    extra = np.column_stack((targets, fk(BASE)[2] + .01*np.where(np.arange(360)%2,1,-1)))
    for title,goals in [('tip',targets),('tip + elbow',extra)]:
        for name,D in families.items():
            print(f'{title:12s} {name:10s}',end=' ')
            trial(D, goals)
        chosen = []
        for goal in goals:
            A = J[:len(goal)] @ B
            target = goal - fk(BASE)[:len(goal)]
            lost = np.linalg.norm(target - A @ np.linalg.lstsq(A, target, rcond=None)[0])
            chosen.append(expanded if lost > 1e-8 else B)
        runs = [solve(H,g) for H,g in zip(chosen,goals)]
        print('adaptive: released',sum(H is expanded for H in chosen),'success',sum(int(row[0]<1e-8) for row in runs))
        assert max(row[0] for row in runs)<1e-8
    print('Straight posture: rank of tip Jacobian =', np.linalg.matrix_rank(jac(np.zeros(4))[:2]))
    # One collision of local action values breaks the original local relabeling.
    assert np.isclose((B@[1.,0.])[1], (B@[0.,3.])[1])
    # Independent nonuniform test on larger paths.
    rng = np.random.default_rng(42)
    for n in [4,8,16,32,64]:
        s = rng.uniform(.5,1,n-1)
        K = np.diag(rng.uniform(2.5,4,n))-np.diag(s,1)-np.diag(s,-1)
        C,count = recover(K)
        R = np.linalg.inv(C)
        print('n',n, 'probes',count,'max error',f'{np.abs(R-K).max():.3g}')
        assert np.abs(R-K).max()<1e-9


    # Even-length virtual chains: test the local rank and finite precision limit.
    for n in (4,8,16,32,64):
        for mid in (1,0):
            e = np.ones(n-1)
            e[n//2-1] = mid
            K = 3.*np.eye(n) - np.diag(e,1) - np.diag(e,-1)
            H = np.zeros((n,2))
            H[[0,-1]] = np.eye(2)
            H[1:-1] = -np.linalg.solve(K[1:-1,1:-1], K[1:-1][:,[0,-1]])
            Jn = np.array([np.r_[1-n, np.arange(1-n,0)],np.r_[1.,np.zeros(n-1)]])
            assert np.linalg.det(Jn@H)>0
            weight = (n-2)*(1+mid)
            print('links', n, 'center', mid, 'W',weight,'det JB',f'{np.linalg.det(Jn@H):.6f}', 'far coefficient',f'{H[-2,0]:.6g}')


if __name__ == '__main__':
    main()
