from pathlib import Path as P
import re,json,collections as C
root=P('work/humanized');v1=P('product-brief-v2.md').read_text();f=root/'edition.md';s=f.read_text();order=P('work/order').read_text().split();db={r['id']:r['url'] for r in json.loads(P('work/registry.json').read_text())}
assert len(order)==len(re.findall('^## ',s,re.M))
for slug in order:
 orig=(P('work/sections')/(slug+'.md')).read_text();code=re.findall('```.*?```',orig,re.S);
 if code:s=s.replace('{{diagram:'+slug+'}}',code[0]);
 if slug in ['cost','calculation']:
  rows=[r for r in orig.splitlines() if r.startswith('|')];rows[0]={'cost':'| Вариант урока | 100 человек | 1 000 | 10 000 | ₽/мин | ₽/урок |','calculation':'| Вариант | Выпуск / правка, ₽ | Часы на выпуск | Часы на правку | Запросы, ₽/мин |'}[slug]
  if slug=='cost':
   for k,v in enumerate(['F · Готовая СДО','A · Готовый сценарий','B₀ · ИИ и записи','B · ИИ и синтез речи','C₂ · Текст с озвучкой','C₁ · Обмен звуком'],2):
    row=rows[k].split('|');row[1]=' '+v+' ';rows[k]='|'.join(row)
  s=s.replace('{{table:'+slug+'}}','\n'.join(rows))
assert '{{' not in s
s=v1.split('\n')[0]+'\n\n'+re.sub(r'\((S\d\d\d)\)',lambda m:'('+db[m[1]].replace('(','%28').replace(')','%29')+')',s)
def links(t):return C.Counter(re.findall(r'\]\((https?://[^)]+)\)',t))
assert links(s)==links(v1),(links(s)-links(v1),links(v1)-links(s));assert re.findall('```.*?```',v1,re.S)==re.findall('```.*?```',s,re.S)
assert not re.search('[—–]',re.sub('```.*?```|\]\(http[^)]+\)','',s,flags=re.S))
P('product-brief-v2-humanized.md').write_text(s)
print('All 24 chapters; link targets:',sum(links(s).values()),'of them unique:',len(links(s)),'; preserved 4 diagrams')
