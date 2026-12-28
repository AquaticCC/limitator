"""Read-only checks on Stage 11 data; no external solver required."""
from pathlib import Path
import csv
from laminar import family, laminar, signature, choose, step, accepts
from validate import take, win, implied
from bull import bounds
from scale import full_adversary

def rows(name,n):
    with Path(__file__).with_name(name+'.csv').open() as f: data=list(csv.DictReader(f))
    assert len(data)==n
    return data

def total(data,k):
    return sum(int(r[k]) for r in data)

def main():
    obs=rows('residuals',9)
    assert total(obs,'states')==36864 and total(obs,'edges')==225536 and total(obs,'cut_tests')==51932
    for r in obs:
        assert int(r['classes'])=={'-':729,'01':810 if r['N']=='2' else 320,
          '12':810,'02':810,'012':783}.get(r['groups'],855)
    obs=rows('crossings',228)
    assert all(r['best']=='2' and r['feasible']=='3' and r['min_messages']=='2' for r in obs)
    table=rows('minimax',25)
    for r in table:
        w,s=int(r['width']),int(r['spares'])
        assert (r['winning']=='True')==(s>=(w//2+2)//3)
        if w<=6:assert win(s,(0,)*7+(w+s,))==(r['winning']=='True')
    assert total(table,'all_residual_tests')==11496 and total(table,'winning_residual')==6671
    checks=rows('closure',4)
    assert total(checks,'states')==797011 and total(checks,'transitions')==3812957
    blocks=rows('blocks',3)
    assert (blocks[0]['sizes'],blocks[0]['states'],blocks[0]['attempts'],blocks[0]['accepted'])==('2+1+1','93829','1032119','486776')
    assert [(r['sizes'],int(r['reported']),int(r['accepted'])) for r in blocks[1:]]==[('2+3+4',1009,2730),('16+16+32',1072,13333)]
    from validate_blocks import stress
    assert stress((16,16,32))['reported']==1072
    scale=rows('scale',6)
    assert total(scale,'steps')==120000
    for r in scale:
        assert int(r['spare'])==((int(r['width'])+4)//6 if r['method']=='cross' else 0)
        assert float(r['max_us'])>=float(r['p99_us'])>0 and float(r['fallback_us'])==0
        assert abs(float(r['mean_us'])-sum(float(r[k+'_us']) for k in ('decide','exec','cert')))<1e-6
    # Same local totals, different availability of a joint job.
    H=family(2,[(0,1)])
    s1=((3,0),(3,0));s2=((3,0),(0,3));req=(H[-1],False)
    assert signature(s1,H)[0]==signature(s2,H)[0]
    assert accepts(signature(s1,H),H,[req]) and not accepts(signature(s2,H),H,[req])
    # With crossing groups even the two pair intersection counts can agree.
    A,B=frozenset([0,1]),frozenset([1,2])
    H=family(3,[A,B]);assert not laminar(H)
    s1=((3,0),(3,3),(3,0));s2=((3,0),(3,3),(0,3))
    assert signature(s1,H)==signature(s2,H)
    for st,truth in ((s1,False),(s2,True)):
        assert (take(take(st,(A,False),0),(B,False),1) is not None)==truth
    # Three individual coordinates are indispensable in this measurement family.
    for index,good,bad in [(0,(0,1,3,6),(1,1,2,6)),
                           (1,(1,2,4,6),(2,2,4,5)),
                           (2,(2,3,5,6),(2,2,5,7))]:
        signatures=[]
        for masks,ok in ((good,True),(bad,False)):
            hist=tuple(masks.count(i) for i in range(8))
            assert win(1,hist)==implied(1,hist)==ok
            signatures.append(tuple(sum(u&k==u for k in masks) for u in (1,4,2,3,6,7)))
        assert [i for i,(a,b) in enumerate(zip(*signatures)) if a!=b]==[index+3]
    full_adversary()
    print('Stage 11 records, concrete witnesses, minimax spot checks and concrete adversarial runs passed.')
    print('Symbolic log is separate. Re-run symbolic.py with z3-solver to verify its formulas.')
if __name__=='__main__':main()
