"""Run the five local read-only checks and isolate the Stage 10 D controller."""
import csv
import os
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch
for key in ('OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS','OMP_NUM_THREADS'):
    os.environ[key]='1'
ROOT=Path(__file__).resolve().parents[1]
for d in ['audit_patches','bifurcation','solver_opt','small_model_pilot','direct_construct']:
    out=subprocess.run([sys.executable,'-B','check.py'],cwd=ROOT/d,check=True,text=True,stdout=subprocess.PIPE)
    print(d,out.stdout.strip().splitlines()[-1])
dd=ROOT/'direct_construct'
sys.path.insert(0,str(dd))
import exp2_lifecycle_online_and_switching as exp
import model9,model10
def forbidden(*args,**kwargs):
    raise AssertionError('Called a blocked reference solver or sparse LU entry point')
with (dd/'direct_online_lifecycle.csv').open() as f:
    cases=[r for r in csv.DictReader(f) if r['method']=='D_l3_online']
assert len(cases)==9 and len({(r['n'],r['topo']) for r in cases})==9
keys=['steps','full_solver_calls','l3_unroll_calls','reuse_4d_pct','max_cost','max_cert_gap','min_gap']
print('n topo',*keys)
with patch.object(exp.GraphArm,'optimum',forbidden),patch.object(model9,'splu',forbidden),patch.object(model10,'splu',forbidden):
    for row in cases:
        rec,_=exp.run_online_lifecycle(int(row['n']),row['topo'],row['method'],qref_traj=None)
        assert rec['full_solver_calls']==0 and rec['steps']==400
        assert all(abs(float(rec[k])-float(row[k]))<=1e-6 for k in keys)
        print(rec['n'],rec['topo'],*[rec[k] for k in keys])
print('Matched 9/9 stored D runs without reference trajectories or the blocked calls.')
