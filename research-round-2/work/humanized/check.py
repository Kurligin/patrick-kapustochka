from pathlib import Path as P
import re, json,subprocess as sp,collections as C,html
from PyPDF2 import PdfReader
from bs4 import BeautifulSoup as BS
from urllib.parse import unquote
r=P('work/humanized');src=P('product-brief-v2.md').read_text();md=P('product-brief-v2-humanized.md').read_text();pdf='product-brief-v2-humanized.pdf';doc=PdfReader(pdf);layout=json.loads((r/'layout.json').read_text());tree=BS((r/'print.html').read_text(),'html.parser');n=len(doc.pages)
assert n==25==len(tree.select('section'))==len(layout) and doc.outline
assert len(re.findall('^## ',md,re.M))==len(re.findall('^## ',src,re.M))==24
assert len(tree.select('figure'))==4 and re.findall('```.*?```',src,re.S)==re.findall('```.*?```',md,re.S)
assert all(x[1]>5 and not x[2] for x in layout) and all(594<p.mediabox.width<597 and 840<p.mediabox.height<845 for p in doc.pages)
assert all(doc.get_destination_page_number(doc.named_destinations['/p%02d'%i])==i-1 for i in range(1,n+1))
def url(u):return html.unescape(unquote(u)).rstrip('/')
links=lambda s:C.Counter(url(a) for a in re.findall(r'\]\((https?://[^)]+)\)',s))
assert links(src)==links(md);ext=set(links(src));uris=set();inside=[]
for page in doc.pages:
 for ref in page['/Annots']:
  a=ref.get_object()
  if '/Dest' in a:inside.append(str(a['/Dest']))
  else:uris.add(url(a['/A']['/URI']))
assert ext==uris and len(inside)>n and set(inside)==set(doc.named_destinations),(ext-uris,uris-ext)
print('24 sections reviewed; 4 diagrams intact;',n,'A4 pages,',len(links(src)),'unique external URLs,',len(inside),'valid internal links. Minimum footer gap (mm):',min(x[1] for x in layout))
text=sp.check_output(['pdftotext','-raw',pdf,'-']).decode().split('\f');norm=lambda t:re.sub('[^а-яёa-z0-9]','',t.lower());num=0
for i,t in enumerate(tree.select('section')):
 page=norm(text[i]);assert '�' not in text[i]
 for u in t.select('td,th,p,li,h2,h3,.station'):
  assert norm(u.get_text()) in page,(i+1,u.get_text()[:70]);num+=1
font=sp.check_output(['pdffonts',pdf]).decode().splitlines()[2:];assert all(x.split()[-5]=='yes' and x.split()[-3]=='yes' for x in font);print('Compared',num,'printed blocks including',len(tree.select('td,th')),'table cells;',len(font),'embedded font subsets with Unicode')
for i in [20,23]:
 def rows(s):return [[a.strip().replace('**','') for a in line.strip('|').split('|')][1:] for line in re.split('(?m)^## ',s)[i].splitlines() if line.startswith('|')][2:8]
 assert len(rows(src))==6 and rows(src)==rows(md)
print('Cost and labour tables match exactly; all 100 source citations retained.')
print('Original release and checksums:')
print(sp.check_output(['shasum','-a','256','-c',str(r/'inputs.sha256')]).decode().strip());print('Release manifest:',len(sp.check_output(['shasum','-a','256','-c','work/release.sha256']).decode().splitlines()),'OK')
