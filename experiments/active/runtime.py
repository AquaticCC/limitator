"""Same-pose repeated queries. Single-threaded NumPy and SciPy, no network."""
from test_pressure import *
from time import perf_counter_ns
import platform,scipy

def main():
    print(platform.platform(),platform.python_version(),np.__version__,scipy.__version__)
    rows=[]
    for n in [32,64,128,256,512,1024]:
        for seed in range(20,24):
            with np.load(HERE/'interfaces'/f'n{n}_m4_s{seed}.npz') as f:
                a=Arm(f['pose'],f['centers'])
                B,W,V,b=(f[k] for k in ('joint_basis','port_table','speeds','b'))
            def lookup(v):
                j=np.clip(np.searchsorted(V,v)-1,0,len(V)-2)
                t=(v-V[j])/(V[j+1]-V[j])
                return B@((1-t)*W[j]+t*W[j+1])
            methods=['band','tree','interface']
            for i,v in enumerate(np.linspace(V[0],V[-1],12)):
                record=dict(n=n,seed=seed,v=v)
                for method in methods[i%3:]+methods[:i%3]:
                    start=perf_counter_ns()
                    if method=='interface':
                        for _ in range(100): x=lookup(v)
                        duration=(perf_counter_ns()-start)*1e-8
                    else:
                        sol=a.optimum(v,b,backend=method)
                        duration=(perf_counter_ns()-start)*1e-6
                        x=sol.x
                        record[method+'_iterations']=sol.iterations
                    record[method+'_ms']=duration
                    record[method+'_cost']=a.cost(x)
                    assert max(abs(a.R[:2]@x-[0,v]))<1e-8 and max(b-a.A[1:]@x)<1e-8
                assert abs(record['band_cost']-record['tree_cost'])<1e-7
                assert record['interface_cost']<=min(1.,record['band_cost']+.01)+1e-8
                if i>0: rows.append(record)
        write('runtime.csv',rows)
        print(n,*[float(np.median([r[m+'_ms'] for r in rows if r['n']==n])) for m in methods])

if __name__=='__main__':main()
