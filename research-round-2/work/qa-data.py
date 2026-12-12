from pathlib import Path as P
import re,math,json,sys,datetime as dt,itertools
sys.path.insert(0,str(next(P('.').glob('06-*/'))))
import economics as e
# number and denominator comparisons against two source tables, without pushing edits back to the reports
files=['cost','calculation'];labels=['F','A','B0','B','C2','C1'];base=e.BASE
b0=e.replace(base,b_tts=0)
def data(label,n):return e.calc('B' if label=='B0' else label,n,b0 if label=='B0' else base)
def lines(slug):return [[v.replace('*','').strip() for v in x.strip('|').split('|')] for x in P('work/sections/'+slug+'.md').read_text().splitlines() if x.startswith('|')][2:]
def n(a):return float(a.replace(' ','').replace(',','.'))
for slug in files:assert len(lines(slug))==6
checks=0
for ix,m in enumerate(labels):
 assert lines('cost')[ix][0].replace('₀','0').replace('₂','2').replace('₁','1').startswith(m)
 a=data(m,1000); expected=[round(data(m,p)['total']) for p in (100,1000,10000)]+[round(a['full_per_min'],2),round(a['full_per_d'])];got=list(map(n,lines('cost')[ix][1:]));assert got==expected,(m,expected,got);checks+=5
 entries=lines('calculation')[ix]; got=list(map(n,entries[1].split('/')));ex=[round(a['new']),round(a['change'])];assert got==ex,(m,got,ex);checks+=2
 t=entries[4];assert n(t)==round(a['api_per_min'],len(t.split(',')[1]) if ',' in t else 0),(m,t,a['api_per_min']);checks+=1
 if m!='B':
  for i,key in enumerate(entries[2:4]):assert tuple(map(n,key.split('/')))==e.HOURS['B' if m=='B0' else m][i],(m,key);checks+=4
print('Calendar and labour model:',checks,'numbers consistent.')
a=data('B0',1000);f=data('F',1000);delta=a['total']-f['total'];k=delta/50;print('B0 relative to F:',round(delta,2),'RUB; +5pp gives',round(k,2),'RUB/additional successful participant before build; B0 relative to A:',round(a['total']-data('A',1000)['total'],2))
for s in ('quiet','stress','finish50','updates6'):print(s,round(e.calc('B',1000,e.replace(b0,**e.SHOCKS[s]))['full_per_d'],2))
print('Exposure ceiling r=0.1; conditional gain needed for +.05:', .05/.1)
print('Cost equality per confirmed outcome at F success of .40: B0 requires',.4*a['total']/f['total'])
print('If all three questions are bypassed by rules, tokens saved',a['all_api'])
# Purely logical inspection of the fictional R-7 example. No product test.
amb=[(s,p) for s,p in itertools.product(['below','exact','above','?'],['yes','no','?']) if (s=='above' or p=='yes') and '?' in (s,p)];assert len(amb)==2;print('R-7 intersections',amb)
