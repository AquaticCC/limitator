"""Rebuild the bounded-cost interface on the previous nonlinear hard cases.
The requested speed magnitude is NOT passed to the synthesis routine."""
from subspace import *
from study import sample
from test_pressure import OLD
import csv


def synth(a,b):
    center=a.optimum(0.,b,free=True)
    if center.lower>1.: return None
    endpoints=a.envelope(b)
    assert endpoints is not None
    raw=np.array([u for u,_ in endpoints[0]])
    vs=raw+(raw.mean()-raw)*1e-8
    table,_=build(a,b,[(v,None) for v in vs],.004)
    B,W,chosen,history=compress(a,b,table)
    assert table[0][1].slope<0<table[-1][1].slope
    outer=[v+(1-x.lower)/x.slope for v,x in [table[0],table[-1]]]
    return table,B,W,history,outer


def check():
    rows=[]
    with (OLD/'pressure.csv').open() as f:
        for entry in csv.DictReader(f):
            m,seed=int(entry['m']),int(entry['seed'])
            K,D,A,y,V,b,q,c,_=sample(64,m,seed)
            k=float(entry['true_scale'])*float(entry['factor'])
            V*=k; b*=k
            a=Arm(q,c)
            ref=float(entry['full_cost'])
            info=synth(a,b)
            if info is None:
                state='no_velocity'; rank=ub=0
            else:
                table,B,W,hist,outer=info
                speeds=np.array([v for v,x in table])
                rank=B.shape[1]; ub=hist[-1][1]
                if -V>=speeds[0] and V<=speeds[-1]:
                    state='accept'
                    for v in [-V,V]:
                        j=np.clip(np.searchsorted(speeds,v)-1,0,len(speeds)-2)
                        t=(v-speeds[j])/(speeds[j+1]-speeds[j])
                        x=B@((1-t)*W[j]+t*W[j+1])
                        assert max(abs(a.R[:2]@x-[0,v]))<1e-8 and max(b-A[1:]@x)<1e-8
                        assert a.cost(x)<=1+1e-9
                elif -V<outer[0] or V>outer[1]:
                    state='outside'
                else: state='refine'
            assert state!='refine' and (state=='accept')==(ref<=1)
            rows.append(dict(m=m,seed=seed,factor=entry['factor'],status=state,rank=rank,ub=ub,reference=ref))
            if len(rows)%8==0:
                write('challenge.csv',rows)
                print(len(rows),rows[-1],flush=True)


if __name__=='__main__':
    check()
