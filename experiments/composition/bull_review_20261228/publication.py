"""Look up public metadata only. No login data, paper text or preprint is uploaded."""
import urllib.request,datetime,re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote
from citations import out,job
class Page(HTMLParser):
    def __init__(self):
        super().__init__();self.tags=[];self.text=[];self.skip=False
    def handle_starttag(self,tag,attrs):
        d=dict(attrs)
        if tag=='meta' and d.get('name') in ['citation_title','citation_doi','citation_firstpage','citation_lastpage','citation_publication_date','citation_journal_title','citation_volume','citation_issue']:
            self.tags.append((d['name'],d.get('content')))
        if tag in ['style','script']:self.skip=True
    def handle_endtag(self,t):
        if t in ['style','script']:self.skip=False
    def handle_data(self,d):
        if not self.skip:self.text.append(d.strip())
url='https://link.springer.com/article/10.1007/s00373-019-02125-z'
with open(out/'publisher.txt','w') as f:
    print(datetime.datetime.now().astimezone().isoformat(),url,file=f)
    try:
        with urllib.request.urlopen(url,timeout=18) as resp:
            doc=Page()
            doc.feed(resp.read().decode('utf8',errors='replace'))
        print(doc.tags,file=f)
        txt=' '.join(doc.text)
        for x in ('bull','asymptotic','token graph','Corollary 9','Theorem 4','access','Citations'):
            print(x,txt.lower().count(x.lower()),file=f)
        for k in doc.text:
            if re.search(r"^\d+ (?:Citations?|citation)",k) or 'Preview' in k[:15]:print(k[:50],file=f)
    except Exception as e:print(e,file=f)
with open(out/'lookup.tsv','a') as f:
    for name,q in [('zb_bull','"bull graph" & "online coloring"'),('zb_token','"token graph" & "online coloring"'),('zb_cite','rf:1434.05099'),('zb_mult','"online multicoloring" & "bull"')]:
        url='https://api.zbmath.org/v1/document/_search?search_string='+quote(q,safe='')+'&results_per_page=20'
        rec=job((name,url))
        print(datetime.datetime.now().astimezone().isoformat(),*rec,sep='\t',file=f,flush=True)
        print(rec,flush=True)
