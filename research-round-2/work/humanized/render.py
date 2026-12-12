import re,sys,json,html
from pathlib import Path as P
import markdown
from bs4 import BeautifulSoup as BS
from playwright.sync_api import sync_playwright
root=P('work/humanized');md=P('product-brief-v2-humanized.md').read_text();pages=re.split(r'^## ',md,flags=re.M)[1:];sections=[];nav=[];ids={}
# Give the tariffs their own page, without adding an extra research section.
ix=next(i for i,t in enumerate(pages) if '### Сколько стоят сервер и хранение' in t)
a,b=pages[ix].split('### Сколько стоят сервер и хранение');pages[ix]=a;intro,detail=b.strip().split('\n\n',1)
pages.insert(ix+1,'По каким тарифам мы считали\n<!-- Приложение  /  Тарифы | Тарифы и объёмы | dense -->\n\n'+intro+'\n\n### Сколько стоят сервер и хранение\n\n'+detail)
for i,t in enumerate(pages,1):
 h,body=t.split('\n',1);label,short,*opts=re.search(r'<!-- (.+?) -->',body).group(1).split(' | ');body=re.sub(r'<!-- (.+?) -->','',body,1);opts=' '.join(opts);num=f'{i:02}';h=re.sub(r'^\d+\s+[/·]\s*','',h);slug='p'+num
 if i>1:nav.append(f'<a href="#{slug}"><b>{num}</b> {short}</a>')
 soup=BS(markdown.markdown(body.strip(),extensions=['tables','fenced_code','attr_list','sane_lists']),'html.parser')
 for p in soup.select('p,li,td,th,h3,blockquote'):
  # Keep common prepositions, numeric groups, units and currency with their neighbours.
  for node in list(p.find_all(string=True, recursive=False)):
   v=str(node);v=re.sub(r'(?<![а-яА-ЯёЁa-zA-Z0-9])([ВвКкСсУуИиОоЯяАа]|[Нн]а|[Пп]о|[Зз]а|[Ии]з|[Оо]т|[Вв]о|[Кк]о|[Дд]о|[Нн]е|[Нн]о|[Сс]о|[Оо]б|[Ии]х|[Ее]ё) +(?=\S)',r'\1'+chr(160),v);v=re.sub(r'(?<=\d) (?=\d{3}\b|₽|тыс\.|млн|[пчс]\b|мс\b|ГБ|ГГц)',chr(160),v);v=v.replace(' ₽',chr(160)+'₽');node.replace_with(v)
 for tab in soup.select('table'):
  th=tab.find_all('th');tab['class']='cols'+str(len(th));
 for pre in soup.select('pre'):
  s=pre.get_text().strip().splitlines();
  if not s or not s[0].startswith('Схема'):continue
  tag='<figure><div class="fig-label">'+html.escape(s[0])+'</div>'
  for ln in s[1:]:
   if not ln:continue
   tag+='<div class="flow">'
   for e in re.split('( → | ↔ )',ln):
    z=html.escape(e.strip()).split(' · ',1)
    if z[0] in ('↔','→'):tag+='<div class="arr">'+z[0]+'</div>'
    else:tag+='<div class="station"><b>'+z[0]+'</b>'+('<span>'+z[1]+'</span>' if len(z)>1 else '')+'</div>'
   tag+='</div>'
  pre.replace_with(BS(tag+'</figure>','html.parser'))
 for x in soup.select('p'):
  if x.get_text().startswith(('Источник','Данные:','Примечание.','Сверка:','Основание:','Уверенность:','Читать:','Граница:')):x['class']='small'
 header=f'<header><b><a href="#p01">Ледокол идей</a></b><span>2026 &nbsp; / &nbsp; Кейс 01 &nbsp; / &nbsp; Для команды</span><span>{num} &nbsp; / &nbsp; {len(pages):02}</span></header>'
 foot=f'<footer><span>Учебный подкаст &nbsp; · &nbsp; Бриф 02</span><a href="#p01">К разделам ↑</a><a href="#p{i+1:02}">Далее →</a></footer>' if i<len(pages) else '<footer><span>Учебный подкаст &nbsp; · &nbsp; Бриф 02</span><a href="#p01">К разделам ↑</a><b>Конец</b></footer>'
 sections.append(f'<section class="{opts}" id="{slug}">{header}<div class="rail"><span>{label}</span></div><h2>{h}</h2><main>{soup}</main>'+('[[NAV]]' if i==1 else '')+foot+'</section>')
htmlstr='<!doctype html><html lang="ru"><head><meta charset="utf-8"><title>Ледокол идей · Интерактивный учебный подкаст · Поправка в эфире · Для команды</title><style>'+P('work/print.css').read_text()+ (root/'reading.css').read_text()+'</style></head><body>'+''.join(sections).replace('[[NAV]]','<nav>'+''.join(nav)+'</nav>')+'</body></html>'
fn=(root/'print.html');fn.write_text(htmlstr)
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome',headless=True);page=b.new_page(viewport={'width':1024,'height':1400});page.emulate_media(media='print');page.goto(fn.resolve().as_uri());page.evaluate('document.fonts.ready');
 rows=page.evaluate('''() => [...document.querySelectorAll('section')].map(e=>{let box=x=>x.getBoundingClientRect(); let f=box(e.querySelector('footer')); let elements=[...e.querySelectorAll('main,nav,td,th,p,li,h2,h3,figure,pre')];return [e.id,Math.round((f.top-Math.max(...elements.map(x=>box(x).bottom)))/3.7795*10)/10,elements.filter(x=>x.scrollWidth>x.clientWidth+1 || box(x).right>f.right+2).map(x=>x.textContent.slice(0,40)),Math.min(...elements.map(x=>parseFloat(getComputedStyle(x).fontSize)))]})''');print(*rows,sep='\n');(root/'layout.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2));page.pdf(path='product-brief-v2-humanized.pdf',prefer_css_page_size=True,print_background=True,tagged=True,outline=True);b.close()
