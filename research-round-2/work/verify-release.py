"""Read-only release checks. Run with python3 -B from research-round-2/."""
from pathlib import Path as P
import re, json,subprocess as sp,hashlib,sys,html,datetime as dt
from urllib.parse import unquote
from PyPDF2 import PdfReader
from bs4 import BeautifulSoup as BS
assert __debug__
def read(x):return P(x).read_text()
def data(x):return json.loads(read(x))
def sha(x):return hashlib.sha256(P(x).read_bytes()).hexdigest()
def out(*args):return sp.check_output(args).decode('utf-8')
manifest=read('work/input.sha256').splitlines()
for l in manifest:
 h,f=l.split('  ',1);assert sha(f)==h,f
print('V1 and task text checksums:',len(manifest),'OK')
dirs=sorted(P().glob('0?-*'));assert len(dirs)==7;events=[];periods=[];reports=[]
for i,d in enumerate(dirs,1):
 st=data(d/'status.json');assert (st['exit'],st['status'],st['model'],st['effort'],st['speed'])==(0,'reviewed','gpt-6.3-astra','max','default')
 assert all((d/f).stat().st_size>0 for f in ('task.md','TZ.txt','report.md','sources.tsv'))
 assert sha('work/TZ.txt')==sha(d/'TZ.txt')
 if i in (4,6,7):assert sha(d/'v1.md')==sha('../final/ledokol-case-brief.md')
 else:assert not (d/'v1.md').exists()
 f=d/'report.md';r=read(f);reports.append(f);assert 'три вещи' in r.lower() and len(r)==st.get('published_characters',st['characters']),str(f)
 if i<7: assert sha(dirs[-1]/f'{i:02}.md')==st.get('original_sha256',sha(f))
 if i==4:assert r.count('```mermaid')>=4
 a,b=(dt.datetime.fromisoformat(st[k]) for k in ('start','end'));assert b>a;periods.append((a,b));events.extend([(a,1),(b,-1)])
assert sha(dirs[5]/'architecture.md')==sha(reports[3]);assert max(x[1] for x in periods[:6])<=periods[-1][0]
peak=count=0
for _,k in sorted(events):count+=k;peak=max(peak,count)
assert peak==3 and count==0;print('7 reports and session packets, max concurrency 3, input copies and 4 Mermaid blocks OK')
registry=data('work/registry.json');trace=[l.split('\t') for l in read('work/crosswalk.tsv').splitlines()];ids={x['id'] for x in registry};assert len(ids)==len(registry)==len({x['url'] for x in registry});assert {t[2] for t in trace}==ids;assert not read('work/format-errors.txt')
assert read('work/registry-preview.md')==read('sources.md')
for i,d in enumerate(dirs,1):assert {t[1] for t in trace if t[0]==f'{i:02}'}=={l.split('\t')[0] for l in read(d/'sources.tsv').splitlines() if l.strip()}
print(len(trace),'rows;',len(ids),'source IDs; 7 TSV fully indexed')
validator=P.home()/'.freehand/skills/research/validate_json.py'
cards=list(P('results').glob('*.json'))
assert len(cards)==8 and all(data(f) for f in cards)
if validator.is_file():
 print(out(sys.executable,'-B',str(validator),'-f','fields.yaml','-d','results','-q')[-150:].strip())
else:
 print('8 JSON cards readable; optional local schema validator not installed')
print(out(sys.executable,'-B',str(dirs[5]/'economics.py'),'--check').strip());print(out(sys.executable,'-B','work/qa-data.py').splitlines()[0])
for f in ('changes-from-v1.md','first-test.md','product-brief-v2.md','sources.md','PROGRESS.md'):
 for path in re.findall(r'\]\(([^ )]+)',read(f)):
  if path.startswith(('http://','https://','#','<')):continue
  assert P(unquote(path.split('#')[0])).exists(),(path,f)
md=read('product-brief-v2.md');assert not re.search(r'\(S\d{3}\)',md)
pdf='product-brief-v2.pdf';doc=PdfReader(pdf);tree=BS(read('work/print.html'),'html.parser');layout=data('work/layout.json');sections=tree.select('section');n=len(sections)
assert n==len(doc.pages)==len(layout)==len(read('work/order').split())==len(re.findall('^## ',md,flags=re.M))
assert all(x[1]>0 and not x[2] for x in layout) and doc.outline
assert all(594<p.mediabox.width<597 and 840<p.mediabox.height<845 for p in doc.pages)
assert all(doc.get_destination_page_number(doc.named_destinations['/p%02d'%i])==i-1 for i in range(1,n+1))
def url(u):return html.unescape(unquote(u)).rstrip('/')
ext={url(a['href']) for a in tree.select('a[href]') if a['href'].startswith('http')};links=set();inside=[]
for page in doc.pages:
 for ref in page['/Annots']:
  a=ref.get_object()
  if '/Dest' in a:inside.append(str(a['/Dest']))
  else:links.add(url(a['/A']['/URI']))
assert ext==links and len(inside)>n and set(inside)==set(doc.named_destinations)
print('PDF:',n,'A4 pages,',len(links),'unique external URLs,',len(inside),'working internal link targets. Min. gap before footer (mm)',min(x[1] for x in layout))
text=out('pdftotext','-raw',pdf,'-').split('\f');norm=lambda t:re.sub('[^а-яёa-z0-9]','',t.lower());num=0
for i,t in enumerate(sections):
 page=norm(text[i]);assert '�' not in text[i]
 for u in t.select('td,th,p,li,h2,h3,.station'):
  assert norm(u.get_text()) in page,(i+1,u.get_text()[:70]);num+=1
font=out('pdffonts',pdf).splitlines()[2:];assert all(x.split()[-5]=='yes' and x.split()[-3]=='yes' for x in font);print('Text on correct PDF page:',num,'blocks including',len(tree.select('td,th')),'table cells;',len(tree.select('figure')),'schemes;',len(font),'embedded font subsets with Unicode. OK')
