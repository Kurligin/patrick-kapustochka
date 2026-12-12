from urllib.parse import urlencode
from concurrent.futures import ThreadPoolExecutor
import subprocess,sys,json,os
from pathlib import Path as P
D=P('literature');D.mkdir(exist_ok=True)
def search(q):
 name,kind,query=q.strip().split('|');url={'cr':'https://api.crossref.org/works?'+urlencode({'query.title':query,'rows':7,'select':'DOI,title,abstract,published,author,link'}),'oa':'https://api.openalex.org/works?'+urlencode({'search':query,'per_page':8,'select':'id,title,doi,publication_year,open_access,abstract_inverted_index'}),'er':'https://api.ies.ed.gov/eric/?'+urlencode({'search':query,'rows':8,'format':'json'})}[kind];
 p=D/(name+'.json');
 if not p.exists():
  raw=subprocess.run(['curl','-LsS','--max-time','18',url],capture_output=True).stdout
  try:j=json.loads(raw);p.write_bytes(raw)
  except:print(name,raw[:100]);return
 j=json.loads(p.read_bytes());a=j.get('message',{}).get('items',[]) if kind=='cr' else j.get('results',[]) if kind=='oa' else j.get('response',{}).get('docs',[]);print(name,[(t.get('DOI',t.get('doi',t.get('id'))),str(t.get('title'))[:92]) for t in a][:6] or str(j)[:100]);
with ThreadPoolExecutor(2) as pool:list(pool.map(search,sys.stdin))
