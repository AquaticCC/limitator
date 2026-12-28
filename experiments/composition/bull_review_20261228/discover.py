"""Metadata on related titles via OpenAlex and zbMATH. Never sends manuscript text."""
from citations import job,sources,out,datetime
from urllib.parse import quote
import time
queries={
'ball':'"bull graph" AND ("online coloring" OR "online multicoloring" OR "online colouring")',
'game':'"token graph" AND ("online-perfect" OR "online coloring" OR "online colouring")',
'graph':'"online coloring a token graph"',
'blow':'"online coloring" AND ("blowups" OR "blow-ups") AND ("Wigal" OR "Milans")',
'ratio':'("online multicoloring" OR "incremental frequency allocation") AND ("bull" OR "Milans" OR "7/6")',
'name':'"Wigal" AND "token graph" AND "Milans"'
}
with open(out/'lookup.tsv','a') as f:
    def log(item):
        r=job(item)
        print(*r[:2],flush=True)
        print(datetime.datetime.now().astimezone().isoformat(),*r,sep='\t',file=f,flush=True)
    log(('s2_arxiv',sources['s2_arxiv']))
    log(('zbmath','https://api.zbmath.org/v1/document/_search?search_string='+quote('doi:10.1007/s00373-019-02125-z')))
    for name,q in queries.items():
        url='https://api.openalex.org/works?search='+quote(q,safe='')+'&select=id,title,doi,publication_year&per_page=100'
        log(('oa_'+name,url))
        time.sleep(0.35)
