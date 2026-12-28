"""Elbow-only virtual keep-out experiment. No hardware commands. Python 3 + NumPy."""
import csv
from dataclasses import dataclass
from pathlib import Path
import numpy as np
from verify import fk

HERE = Path(__file__).resolve().parent
TOL = 1e-10
REQUEST, REJECT = "ASK_SIDE", "REJECT"


@dataclass(frozen=True)
class Scene:
    a: float = 1.5       # fixed tip height 2a
    limit: float = 1.9   # limit on the span of either two-link section
    radius: float = .75  # elbow-only keep-out radius, includes margin

    def __post_init__(self):
        assert self.a < self.limit <= 2
        assert self.limit-self.a < self.radius < self.h
        assert self.radius <= self.a

    @property
    def h(self):
        return np.sqrt(self.limit**2 - self.a**2)

    @property
    def top(self):
        return (self.h**2 - self.radius**2)/(2*self.a)

    def reach(self, offset):
        # Largest guaranteed symmetric amplitude at this elbow height.
        return np.sqrt(self.limit**2-(self.a-offset)**2) - np.sqrt(self.radius**2-offset**2)

    @property
    def bounds(self):
        return (self.h-self.radius, self.reach(self.top), 2*self.h)


@dataclass(frozen=True)
class Plan:
    mode: str
    elbow: tuple = ()


def plan(scene, p, hint=None):
    """Upper layer gives a symmetric tip envelope. No future sign unless requested."""
    assert p >= 0 and hint in (None, -1, 1)
    low, auto, cap = scene.bounds
    if p > cap+TOL:
        return Plan(REJECT)
    if p > auto+TOL:
        if hint is None:
            return Plan(REQUEST)
        # Split slack between separation and extension when possible.
        x = (max(scene.radius, p-scene.h) + scene.h)/2
        return Plan("BRANCH", (hint*x, scene.a))
    if p <= low+TOL:
        lift = 0.
        x = (scene.radius+scene.h-p)/2
    else:
        # Smallest feasible lift by monotonicity, then use interior slack.
        lo, hi = 0., scene.top
        for _ in range(52):
            mid = (lo+hi)/2
            if scene.reach(mid) >= p:
                hi = mid
            else:
                lo = mid
        lift = (hi+scene.top)/2
        x_min = np.sqrt(scene.radius**2-lift**2)
        x_max = min(np.sqrt(scene.limit**2-(scene.a+lift)**2),
                    np.sqrt(scene.limit**2-(scene.a-lift)**2)-p)
        x = (x_min+x_max)/2
    return Plan("SLIDE" if lift == 0 else "LIFT", (x, scene.a+lift))


def two_link(v):
    r = np.linalg.norm(v, axis=-1)
    if not np.all((r>0) & (r<=2+TOL)):
        raise ValueError("Invalid span")
    phi = np.arctan2(v[...,1], v[...,0])
    offset = np.arccos(np.clip(r/2,0,1))
    return np.stack((phi+offset,phi-offset),axis=-1)


def inverse(tip, elbow):
    headings = np.concatenate((two_link(elbow), two_link(tip-elbow)),axis=-1)
    return np.diff(headings,axis=-1,prepend=0.)


def forward(q):
    phi = np.cumsum(q,axis=-1)
    return np.cumsum(np.stack([np.cos(phi),np.sin(phi)],axis=-1),axis=-2)


def trajectory(s, p, side, cmd, samples=121):
    """Three smooth phases: prepare, obstacle rises, hand moves. No sign leak."""
    assert cmd.elbow and side in (-1,1)
    t = np.linspace(0.,3.,samples)
    def progress(start):
        u = np.clip(t-start,0,1)
        return u*u*(3-2*u)
    origin = np.array([0.,s.a])
    elbow = origin + progress(0)[:,None]*(np.array(cmd.elbow)-origin)
    obstacle = np.stack((0*t,s.a*progress(1)),axis=-1)
    hand = np.stack((side*p*progress(2),2*s.a+0*t),axis=-1)
    q = inverse(hand,elbow)
    points = forward(q)
    err = np.linalg.norm(points[:,3]-hand,axis=1)
    e = points[:,1]
    clearance = np.linalg.norm(e-obstacle,axis=1)-s.radius
    slack = s.limit-np.maximum(np.linalg.norm(e,axis=1),np.linalg.norm(points[:,3]-e,axis=1))
    assert np.max(err)<TOL and np.max(np.abs(e-elbow))<TOL
    assert min(clearance)>=-TOL and min(slack)>=-TOL
    return t, q, points, obstacle, err, clearance, slack


def grid_check(s, count=1201):
    """Independent Cartesian search, no threshold formula. Screen final poses on
    the right. Convexity makes the far-side maximal reach a shared-pose test."""
    X = np.linspace(0.,s.limit, count)
    y = np.linspace(2*s.a-s.limit,s.limit,count)
    xx, yy = X[None,:], y[:,None]
    mask = (xx**2+yy**2<=s.limit**2+1e-14) & (xx**2+(yy-s.a)**2>=s.radius**2-1e-14)
    span = np.sqrt(np.maximum(0.,s.limit**2-(2*s.a-yy)**2))
    # Compute maxima separately at fixed height, opposite side and same side.
    mid = count//2
    return np.array([np.max((span-xx)[mid,mask[mid]]),
                     np.max((span-xx)[mask]),np.max((span+xx)[mask])])


def main():
    s = Scene()
    print('span, keepout, bounds:',s.limit,s.radius,s.bounds)
    print('Without 0.1 span margin:', Scene(limit=2.).bounds)
    print('Initial q:',inverse(np.array([0.,3.]),np.array([0.,1.5])))
    low,auto,cap=s.bounds
    assert [plan(s,p).mode for v in s.bounds for p in (v-1e-7,v,v+1e-7)] == [
        'SLIDE','SLIDE','LIFT','LIFT','LIFT',REQUEST,REQUEST,REQUEST,REJECT]
    # An unprepared elbow would be exactly at the center of the keep-out disk.
    assert np.linalg.norm(np.array([0.,s.a])-np.array([0.,s.a])) < s.radius
    for i, p in enumerate((low,auto,cap,.3,.6,1.2,2.5,2.7)):
        cmd=plan(s,p)
        print(f'P={p:.9f}',cmd.mode, np.round(cmd.elbow,6))
        if cmd.mode!=REJECT:
            for sign in (-1,1):
                chosen=plan(s,p,sign) if cmd.mode==REQUEST else cmd
                _,q,points,*_=trajectory(s,p,sign,chosen)
                for j in (0,40,80,120):
                    assert np.allclose(fk(q[j]),[*points[j,3],points[j,1,0]],atol=1e-12,rtol=0)
    # A one-bit message sent too late cannot change elbows at the barrier.
    assert plan(s,1.2).mode==REQUEST
    right=plan(s,1.2,1)
    assert np.linalg.norm(np.array(right.elbow)-[-1.2,3])>s.limit
    counts={}
    rows=[]
    max_error=0.
    worst_grid=np.zeros(3)
    npaths=0
    for radius in (.55,.65,.75,.85,.95):
        sc=Scene(radius=radius)
        grid=grid_check(sc)
        gap=np.array(sc.bounds)-grid
        worst_grid=np.maximum(worst_grid,abs(gap))
        assert np.all(gap >= -1e-10) and max(gap)<.005
        print(f'R={radius:.2f} analytic {np.round(sc.bounds,6)}  grid {np.round(grid,6)}')
        for hundredths in range(281):
            p=hundredths/100
            start=plan(sc,p)
            key=start.mode
            counts[key]=counts.get(key,0)+1
            trials=[]
            if key!=REJECT:
                for sign in (-1,1):
                    cmd=plan(sc,p,sign) if key==REQUEST else start
                    data=trajectory(sc,p,sign,cmd)
                    trials.append(data)
                    max_error=max(max_error,max(data[4]))
                    npaths+=1
                if key!=REQUEST:
                    # Entire prefix is identical even with opposite future signs.
                    assert np.array_equal(trials[0][1][:81],trials[1][1][:81])
            rows.append((radius,p,key, len(trials),
                         max(max(t[4]) for t in trials) if trials else '',
                         min(min(t[5]) for t in trials) if trials else '',
                         min(min(t[6]) for t in trials) if trials else ''))
    print('scenarios',len(rows),counts,'paths',npaths,'max.tip.error',max_error)
    print('grid max absolute gaps', worst_grid)
    with (HERE/'autonomy_sweep.csv').open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['R','P','decision','paths','max_tip_error','min_elbow_margin','min_span_margin'])
        w.writerows(rows)


if __name__=='__main__':
    main()
