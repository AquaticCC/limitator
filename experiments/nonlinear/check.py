"""Audit the saved observations without overwriting the original CSVs."""
from pathlib import Path
import csv, numpy as np
folder=Path(__file__).resolve().parent
def rows(table,n):
    with (folder/(table+'.csv')).open() as f:
        a=list(csv.DictReader(f))
    assert len(a)==n
    return a
q=rows('queries',1536)
assert all((float(d['full_cost'])<=1)==(float(d['compressed_cost'])<=1) for d in q)
assert all(int(d['rank'])==min(int(d['n'])-1,1+int(d['p'])+int(d['m'])) for d in q)
assert max(float(d['cost_error']) for d in q)<1e-8
assert max(float(d['violation']) for d in q)<1e-8
for d in rows('placement',40):
    assert int(d['rank'])==(5 if d['same_link']=='True' else 7)
    assert abs(float(d['full'])-float(d['reduced']))<1e-7
assert all(int(d['retained'])==63 for d in rows('pressure',96))
with (folder/'refinement.csv').open() as f:
    ref=list(csv.DictReader(f))
assert len([d for d in ref if d['decision']!='refine'])==240
for d in ref:
    truth=float(d['truth'])
    assert float(d['lower'])<=truth+1e-6 and truth<=float(d['upper'])+1e-6
    if d['decision']!='refine': assert (d['decision']=='pass')==(truth<=1)
assert max(float(d['err']) for d in rows('feedback',72))<1e-6
assert max(abs(float(d['direct'])-float(d['probe'])) for d in rows('timing',288))<1e-7
for d in rows('movement',24):
    assert float(d['peak_cost'])<=1
    assert (float(d['min_gap'])>0)==(d['avoid']=='True')
assert np.load(folder/'frames.npz')['q'].shape==(82,64)
print('Saved observations verified.')
