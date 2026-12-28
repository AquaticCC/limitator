"""Verify the saved review data, including an independent enumeration count.
No dependency on the other scripts or installed external solvers."""
from pathlib import Path
from collections import defaultdict
import json,csv,hashlib
base=Path(__file__).resolve().parent
def check():
    src=base/'sources'
    rows=[{k:int(v) for k,v in r.items()} for r in csv.DictReader((base/'game.csv').open())]
    assert len(rows)==47
    # Count histograms of the twelve independent sets by a different method.
    # A color class has clique-load monomial 1, L, C, R, 2 LC, LR, 2 CR, 3 LCR.
    # Each of the twelve classes contributes its own geometric series.
    counts={(0,0,0,0):1}
    for l,c,r in [(0,0,0),(1,0,0),(0,1,0),(0,0,1),(1,1,0),(1,0,1),
                  (0,1,1),(1,1,1),(1,1,0),(1,1,1),(0,1,1),(1,1,1)]:
        new=defaultdict(int)
        for (P,L,C,R),value in counts.items():
            for k in range(19-P):
                new[(P+k,L+l*k,C+c*k,R+r*k)]+=value
        counts=new
    expected=defaultdict(int)
    for (P,L,C,R),val in counts.items():
        for w in range(max(L,C,R),16):expected[P,w]+=val
    for row in rows:
        w,P,s=(row[k] for k in ('w','P','s'))
        assert row['states']==expected[P,w],row
        assert row['initial_win']==int(P>=w+(w+4)//6)
        assert row['inside_scope']==int(s>=1 and w<=6*s+1)
        assert row['false_negative']==0
        assert bool(row['false_positive'])==(w>6*s+1)
    for w in range(1,16):
        trials=[r for r in rows if r['w']==w]
        assert [r['s'] for r in trials]==list(range((w+4)//6+1+int(w<=8)))
    raw=(base/'proof.log').read_text().splitlines()
    zraw=(base/'z3.log').read_text().splitlines()
    assert sorted(raw[1:])==sorted(zraw[1:])
    assert len(raw)==40 and set(raw[1:])=={p.stem+' sat unsat' for p in (base/'smt').glob('*.smt2')}
    for scope in ('all','inside','outside'):
        sel=[r for r in rows if scope=='all' or r['inside_scope']==int(scope=='inside')]
        print(scope,'pairs',len(sel),*(f'{k}={sum(r[k] for r in sel)}' for k in ('states','won','legal_requests','reply_classes','false_positive','false_negative')))
    print('All 47 histogram counts match the independent generating function.')
    print('39 symbolic checks match in both logs. This check does not invoke a solver.')
    def obj(name):return json.loads((src/(name+'.json')).read_text())
    assert obj('openalex_citations')['meta']['count']==obj('crossref')['message']['is-referenced-by-count']==obj('s2_doi')['citationCount']==obj('datacite')['data']['attributes']['citationCount']==0
    assert obj('opencitations_arxiv')==obj('opencitations')==[]
    assert obj('s2_doi')['externalIds']['ArXiv']=='1712.08699'
    assert obj('zbmath')['result'][0]['identifier']=='1434.05099'
    print('Archived metadata agrees on identifiers and recorded forward counts.')
if __name__=='__main__':check()
