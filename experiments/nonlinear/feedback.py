"""High-rank nonlinear case. A local price-response loop on m+1 physical ports.
No joint vector, Jacobian or Hessian is returned to the coordinating layer.
"""
from study import sample, write
from model import *
from time import perf_counter_ns


class Plant:
    def __init__(self,K,D,A,y):
        self.K=K
        self.D=D
        self.A=A
        self.y=y
        self.x=np.zeros(len(y))
        self.calls=0
        self.steps=0

    def respond(self,price):
        self.calls+=1
        K,D,A,y=self.K,self.D,self.A,self.y
        load=A.T@price
        # Minimise F-load.x with y.x=0, using a local damped Newton method.
        M=np.zeros((len(y)+1,len(y)+1))
        M[:-1,-1]=M[-1,:-1]=y
        x=self.x.copy()
        for j in range(60):
            w=D@x
            g=2*K@x+4*GAMMA*D.T@(w**3)-load
            g-=y*(y@g)
            if np.linalg.norm(g)<2e-9: break
            M[:-1,:-1]=2*K+12*GAMMA*D.T@(w[:,None]**2*D)
            direction=np.linalg.solve(M,np.r_[-g,-y@x])[:-1]
            base=value(x,K,D)-load@x
            t=1.
            while value(x+t*direction,K,D)-load@(x+t*direction)>base+.01*t*(g@direction)+1e-14:
                t*=.5
                assert t>1e-12
            x+=t*direction
            self.steps+=1
        else:
            raise RuntimeError('inner equilibrium not resolved')
        assert abs(y@x)<1e-9
        self.x=x
        return A@x,value(x,K,D)


def coordinator(respond,target):
    """No access to K,D,A,y or joint commands."""
    def oracle(price):
        response,F=respond(price)
        return price@(response-target)-F, response-target
    opt=minimize(oracle,np.zeros(len(target)),jac=True,method='L-BFGS-B',
                 bounds=[(None,None)]+[(0.,None)]*(len(target)-1),
                 options={'ftol':2e-15,'gtol':1e-10,'maxiter':1000,'maxls':50})
    z,F=respond(opt.x)
    residual=z-target
    return F,max(abs(residual[0]),-min(residual[1:])),abs(opt.x@residual),opt.success


def main():
    rows=[]
    for m in [1,4,8]:
        for seed in range(6):
            K,D,A,y,V,b,*_=sample(64,m,seed+110)
            for factor in (.8,.98):
                scores=[]
                refs=[]
                for sign in [-1,1]:
                    target=factor*np.r_[sign*V,b]
                    plant=Plant(K,D,A,y)
                    t=perf_counter_ns()
                    f,violation,comp,flag=coordinator(plant.respond,target)
                    ms=(perf_counter_ns()-t)/1e6
                    reference=solve(K,D,A,y,target)[1]
                    scores.append(f); refs.append(reference)
                    row=dict(m=m,seed=seed+110,scale=factor,sign=sign,down=m+1,up=m+2,
                             rounds=plant.calls,local_newton=plant.steps,elapsed_ms=ms,
                             result=f,reference=reference,err=abs(f-reference),
                             violation=violation,complementarity=comp,success=flag)
                    rows.append(row)
                assert (max(scores)<=1)==(max(refs)<=1)
        write('feedback.csv',rows)
        group=[d for d in rows if d['m']==m]
        print(m,'min/median/max rounds',np.percentile([z['rounds'] for z in group],[0,50,100]),
              'max errors',*[max(z[k] for z in group) for k in ['err','violation','complementarity']],
              'successful optimizer exits',sum(z['success'] for z in group),flush=True)


if __name__=='__main__':
    main()
