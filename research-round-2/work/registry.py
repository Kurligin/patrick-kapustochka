import json,re,html
from urllib.parse import urlsplit,unquote,urlencode,parse_qsl
from pathlib import Path as P
from collections import Counter,defaultdict
items={};trace=[];errors=[];aliases={};dirs={d.name[:2]:d for d in sorted(P('.').glob('0*-*'))};names=['Проверки оркестратора','Проблема и продукт','Рынок и альтернативы','Обучение','Стек и инженерия','Взаимодействие и публикация','Затраты и внедрение','Проверки критика']
def standard(url):
 u=urlsplit(url.strip());h=u.netloc.lower().removeprefix('www.');p=unquote(u.path).rstrip('/');params=sorted([(a,b) for a,b in parse_qsl(u.query) if not a.startswith('utm_') and a.lower() not in ('ref','lang','hl','srsltid','locale','error','fbclid','ref_src','ref_topic')]);
 if h in ('doi.org','dx.doi.org','api.crossref.org') or '/doi/' in p:
  x=re.search(r'(10\.\d{4,9}/.+)',p,re.I)
  if x:return 'doi:'+x[1].lower().removesuffix('.pdf')
 if h in ('arxiv.org','export.arxiv.org'):
  a=re.search(r'(\d{4}\.\d{4,5})',p)
  if a:return 'arxiv:'+a[1]
 if h=='support.google.com':p=p.replace('notebooklm/','gemininotebook/')
 if h=='support.zendesk.com':p=re.sub(r'(/articles/\d+).*',r'\1',p)
 if h.endswith('github.com'):p=p.removesuffix('.git')
 if h=='raw.githubusercontent.com':h='github.com';p=re.sub(r'^(/[^/]+/[^/]+)/(refs/heads/)?',r'\1/blob/',p)
 return h+p+('?'+urlencode(params) if params else '')
if P('work/aliases.tsv').exists():
 for l in P('work/aliases.tsv').read_text().splitlines():
  if l and not l.startswith('#'):
   a,b=l.split('\t');aliases[standard(a)]=standard(b)
def key(u):return aliases.get(standard(u),standard(u))
def add(k,line):
 row=line.strip().split('\t');
 if not line.strip():return
 if len(row)!=4:errors.append(str((k,row))[:240]);return
 link,title,claim,kind=map(str.strip,row)
 if k=='00' and not link.startswith('http'):
  x=json.loads(P('work/checks/'+link+'.meta').read_text());assert x['status']=='200';link=x['final'] if link in ['zdon','zdsource','zdupdate','zdcustom','livecancel','realtime'] else x['url']
 if not link.startswith(('https://','http://')) or not title or not claim or not kind:errors.append(str((k,row))[:160]);return
 ke=key(link);rec=items.setdefault(ke,{'id':f'S{len(items)+1:03}','url':link,'title':title,'claims':[], 'k':[]})
 if k not in rec['k']:rec['k'].append(k)
 if not any(x[0]==claim for x in rec['claims']):rec['claims'].append((claim,kind,k))
 trace.append((k,link,rec['id']))
for k,f in [('00',P('work/primary.tsv'))]+[(k,v/'sources.tsv') for k,v in dirs.items()]:
 if f.exists():
  for line in f.read_text().splitlines():add(k,line)
P('work/by-url.tsv').write_text(''.join(f'{r["id"]}\t{r["url"]}\t{r["title"]}\n' for r in items.values()));P('work/crosswalk.tsv').write_text(''.join('\t'.join(i)+'\n' for i in trace))
P('work/registry.json').write_text(json.dumps(list(items.values()),ensure_ascii=False,indent=2));P('work/format-errors.txt').write_text('\n'.join(errors));print('raw',len(trace),'grouped',len(items),'errors',len(errors),'by agent',Counter(a for a,_,_ in trace));print(*errors[:4],sep='\n')
intro=f'''# Источники · Ледокол идей, кейс 01

Срез 12.12.2026. **{len(items)} записей** после сведения {len(trace)} использований. Не {len(items)} независимых подтверждений: у одного поставщика может быть несколько документов, в одной работе — несколько метрик. Функции и цены сверялись по указанным материалам, не покупкой и не тестом внешних аккаунтов. Дата чтения не равна дате релиза. Ссылки на меняющиеся документы следует повторно открыть перед пилотом. Проверка 00 дополнительно: [авторская аннотация S084](work/checks/Weinstock.txt), проверены также карточки критика S370, S372–375, S377–380.

## Самый короткий путь к основаниям решения

- [Фактическая граница доставки](#S079) · [вопросы в подкасте](#S084) · [сравнение случаев](#S006) · [контрпример](#S007) · [два голоса](#S048) · [самообъяснение](#S050).
- [Google](#S015) · [D-ID](#S054) · [код OpenMAIC](#S038) · [Moodle](#S370) · [входящий вопрос LiveContext](#S046) · [авторский инструмент](#S012).
- [Голосовой ход](#S019) · [усечение реплики](#S020) · [Vosk](#S026) · [GigaAM](#S031) · [изоляция](#S030) · [сервер](#S064) · [языковая модель](#S075) · [пакет озвучки](#S071).
- [Канон](product-brief-v2.md) · [таблицы и формулы](06-economics/report.md) · [проверка допущений](07-independent-review/report.md) · [как повторить расчёты](work/QA.md).

## Как читать

- **00** — текст проверен при синтезе оркестратором. **01–07** — чтение первоисточника или явно указанного доступного фрагмента соответствующим исследователем; не каждый источник перепроверен вторым человеком или моделью. Поисковые сниппеты не служат основанием. Первое появление определяет рубрику, все коды — где использовался документ.
- Одно и то же исследование, представленное на нескольких площадках, не следует считать несколькими опытами. Нормализованы адреса, якоря, DOI и известные зеркала. Разные условия, тарифы, документы, версии кода и обзоры могут иметь отдельные ссылки. [Соответствия исходных URL и ID](work/crosswalk.tsv). S049 и S206 — доступный препринт и карточка конференции одной работы PAIGE; считать одной работой, различать версии. S039 и S040 частично используют общую выборку. S018 и S212 — публикация и исправление аффилиации, не два эксперимента. Для ERIC, OpenAlex и PubMed иногда дана машиночитаемая аннотация, а не полный текст. Границы и разногласия важнее числа записей. Расчёты и редакционные гипотезы не превращены в факты.
- **Локальные первичные входы:** [полный текст задания](work/TZ.txt), исходный DOCX из Downloads, [контрольные суммы](work/input.sha256). Для сопоставления: [V1](../final/ledokol-case-brief.md), [первый обзор](../ledokol-podcast-research/report.md), [варианты](../report.md), [рецензия](../jury-review.md). Они не являются внешней проверкой. [Методические расчёты](work/method-note.md).

''';blocks=[]
def clean(x):return x.replace('|','\\|').replace('<','&lt;').replace('>','&gt;')
for i,t in enumerate(names):
 k=f'{i:02}';a=[x for x in items.values() if x['k'][0]==k]
 if not a:continue
 intro+=f'- [{k} · {t}](#g{k}) · {len(a)} новых записей\n';blocks.append(f'\n<a id="g{k}"></a>\n\n## {k} / {t}\n\n')
 for r in a:
  tit=clean(r['title']).replace('[','\\[').replace(']','\\]');cs=[];link=r['url'].replace(' ','%20');
  for claim,kind,ak in r['claims']:
   cs.append('**'+ak+'**: '+clean(claim)+' — *'+clean(kind)+'*')
  blocks.append(f'- <a id="{r["id"]}"></a>**{r["id"]}** [{tit}](<{link}>) ({", ".join(r["k"])}) · '+ ' / '.join(cs)+'\n')
P('work/registry-preview.md').write_text(intro+'\n'+''.join(blocks))
