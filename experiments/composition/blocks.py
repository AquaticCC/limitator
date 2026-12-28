"""Lift the three-resource controller to three independent laminar modules.
The wrapper is reusable with any synchronous whole-machine controller having
the same decide/execute interface. Physical machine labels need not be ordered.
"""
from laminar import Implicit
from scale import Bridge

class Modules:
    def __init__(self,w,sizes,groups):
        self.top=Bridge(w)
        self.P=w+self.top.s
        self.local=[Implicit(n,self.P,tuple(h)+(tuple(range(n)),)) for n,h in zip(sizes,groups)]
        self.binding=[{} for _ in sizes]
        self.count=[0]*len(sizes)
        self.where={'A':(0,1),'B':(1,2)}
        self.sizes=sizes

    def run(self,job):
        """Either A/B, or (module, (support, small)). Returns physical assignments.
        None means the requested load exceeds the original width promise."""
        cmd=None
        if isinstance(job,str):
            top_job=job
            active=self.where[job]
            parts=[(b,(frozenset(range(self.sizes[b])),False)) for b in active]
        else:
            b,req=job
            parts=[job]
            A,small=req
            prev=min(self.local[b].S[i] for i in A)
            new=prev-(1 if small else 3)
            if new<0:return None
            # The root drops precisely when this request needs a fresh virtual label.
            peak=(self.P-self.count[b])
            top_job='xyz'[b] if new//3<peak else None
        if top_job is not None:
            cmd=self.top.decide(top_job)
            if cmd is None:return None
            physical=self.top.execute(top_job,cmd)
        out=[]
        for b,req in parts:
            leaf=self.local[b]
            j=leaf.decide(req)
            assert j is not None
            if cmd is not None:
                assert j==self.P-self.count[b] and j not in self.binding[b]
                self.binding[b][j]=physical
                self.count[b]+=1
            k=self.binding[b][j]
            leaf.execute(req,j)
            out.append((b,req,k))
        return out

    def certify(self):
        self.top.certify()
        for b,leaf in enumerate(self.local):
            leaf.certify()
            assert self.count[b]==self.P-min(leaf.S)//3
            assert self.count[b]==len(self.binding[b])==len(set(self.binding[b].values()))
            assert self.top.state[(0,2,1)[b]]==self.top.w-self.count[b]
