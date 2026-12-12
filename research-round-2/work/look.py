import sys,subprocess,re,hashlib,datetime,os,json
from pathlib import Path as P
from bs4 import BeautifulSoup as B
from urllib.parse import urlencode,quote_plus
from concurrent.futures import ThreadPoolExecutor
C=P('checks');C.mkdir(exist_ok=True)
def get(key,url,force=False):
 p=C/(key+'.txt');q=p.with_suffix('.meta');
 if not force and p.exists() and q.exists() and json.loads(q.read_text())['url']==url:return p.read_text()
 r=subprocess.run(['curl','-LsS','--max-time','22','--max-filesize','12000000','-w','\n%{http_code} %{url_effective}',url],capture_output=True);raw,_,tail=r.stdout.rpartition(b'\n');status=tail.decode().split(' ')[0];d=dict(url=url,status=status,final=tail.decode()[4:],time=datetime.datetime.now().astimezone().isoformat(),sha=hashlib.sha256(raw).hexdigest());q.write_text(json.dumps(d,ensure_ascii=False));
 if status!='200' or not raw:print(key,'unavailable',status,r.stderr.decode()[:110]);return ''
 if raw.startswith(b'%PDF'):t=subprocess.run(['pdftotext','-','-'],capture_output=True,input=raw).stdout.decode(errors='replace')
 elif raw.lstrip()[:1] in (b'{',b'['):t=raw.decode('utf-8',errors='replace')
 else:
  soup=B(raw,'html.parser',from_encoding='utf-8');t=' '.join(soup.stripped_strings)
  p.with_suffix('.links').write_text('\n'.join(' '.join(a.stripped_strings)[:130]+'\t'+a.get('href','') for a in soup.select('a[href]')))
 p.write_text(t);return t

def show(key,url,rx='',n=3,s=165):
 a=get(key,url);a=re.sub(r'\s+',' ',a);print(key,len(a),a[:95],*([a[max(0,m.start()-80):m.end()+s] for m in list(re.finditer(rx,a,re.I))[:n]] if rx else []),sep=' | ')
if __name__=='__main__':
 with ThreadPoolExecutor(4) as pool:list(pool.map(lambda l:show(*l.strip().split('\t')),sys.stdin))
