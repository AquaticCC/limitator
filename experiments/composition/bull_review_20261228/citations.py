"""Query public bibliographic identifiers and forward citations. Writes metadata only."""
import json,urllib.request,urllib.error,datetime,pathlib,concurrent.futures,time
doi="10.1007/s00373-019-02125-z"
api="https://api.semanticscholar.org/graph/v1/paper/"
sources={
"openalex":"https://api.openalex.org/works/https://doi.org/"+doi,
"openalex_citations":"https://api.openalex.org/works?filter=cites:W2778253600&per_page=200",
"crossref":"https://api.crossref.org/works/"+doi,
"opencitations":"https://api.opencitations.net/index/v2/citations/doi:"+doi,
"s2_doi":api+"DOI:"+doi+"?fields=title,year,externalIds,citationCount,citations.title,citations.year,citations.externalIds",
"s2_arxiv":api+"ARXIV:1712.08699?fields=title,year,externalIds,citationCount,citations.title,citations.year,citations.externalIds",
"opencitations_arxiv":"https://api.opencitations.net/index/v2/citations/doi:10.48550/arxiv.1712.08699",
"datacite":"https://api.datacite.org/dois/10.48550/arxiv.1712.08699",
"openalex_title":"https://api.openalex.org/works?filter=title.search:Online%20Coloring%20a%20Token%20Graph&select=id,doi,title,publication_year,cited_by_count&per_page=100"
}
out=pathlib.Path("sources")
out.mkdir(exist_ok=True)
def job(item):
    name,url=item
    fn=out/(name+".json")
    if fn.exists():return (name,"saved",url)
    if name=='s2_arxiv':time.sleep(3)
    if name=='opencitations_arxiv':time.sleep(2)
    try:
        req=urllib.request.Request(url,headers={"User-Agent":"LiteratureCheck/1.0","Accept":"application/json"})
        with urllib.request.urlopen(req,timeout=22) as f:
            data=json.load(f)
        fn.write_text(json.dumps(data,ensure_ascii=False,indent=2))
        return (name,"OK",url)
    except Exception as e:return (name,str(e),url)
if __name__=='__main__':
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        with open(out/'lookup.tsv','a') as log:
            for rec in pool.map(job,sources.items()):
                print(*rec,flush=True)
                print(datetime.datetime.now().astimezone().isoformat(),*rec,sep='\t',file=log,flush=True)
