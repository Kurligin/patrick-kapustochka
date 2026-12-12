import json,re,sys
from pathlib import Path as P
items=json.loads(P('work/registry.json').read_text());d={r['id']:r['url'] for r in items};ptrs=[s for s in sys.argv[1:]] or P('work/order').read_text().split();head='# Ледокол идей 2026 · Кейс № 1 · Интерактивный учебный аудио/видеоподкаст\n\n';docs=[(P('work/sections')/(f+'.md')).read_text().strip() for f in ptrs];t=head+'\n\n'.join(docs)+'\n';t=re.sub(r'\((S\d\d\d)\)',lambda m:'('+d[m[1]].replace('(','%28').replace(')','%29')+')',t);P('product-brief-v2.md' if len(sys.argv)==1 else 'work/test.md').write_text(t)
