from pathlib import Path as P
from urllib.parse import unquote,urlsplit,parse_qs
import re,json,unicodedata
items=json.loads(P('registry.json').read_text());enc={};candidates={}
for r in items:
 link=r['url'];url=unquote(link).lower().split('#')[0];h=urlsplit(url).netloc;p=urlsplit(url).path;keys=[]
 for pat in [r'10\.\d{4,9}/[a-z0-9._();-]+(?:/[a-z0-9._();-]+)?',r'(?:\b|\W)(ej\d{6,8}|ed\d{5,8}|pmc\d{5,9})(?:\W|$)',r'arxiv\.org/(?:abs|pdf|html)/(\d{4}\.\d+)']:
  for e in re.findall(pat,url):keys.append(e.removesuffix('.pdf'))
 if ('github' in h or 'huggingface.co' in h) and (p.endswith('readme.md') or len(p.strip('/').split('/'))==2):keys.append('/'.join(p.strip('/').split('/')[:2]))
 if h in ['platform.openai.com','developers.openai.com']:keys.append(p.replace('/api/docs','/docs').rstrip('/'))
 if 'support.google.com' in h:keys.append(p)
 if 'docs.livekit.io' in h:keys.append('lk-'+p.split('/')[-1])
 title=re.sub(r'\[[^\]]+\]','',r['title']).lower().strip();
 if len(title)>19:keys.append(title)
 for k in keys:
  if len(k)<4:continue
  q=enc.get(k);enc[k]=r
  if q and q['id']!=r['id']:candidates[(r['id'],q['id'])]=(r['url'],q['url'])
print('Check manually: ',len(candidates));print('\n'.join(str(k)+' '+' '.join(str(d)[:107] for d in v) for k,v in candidates.items())[:3100]);
