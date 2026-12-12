from look import *
src=next(P('..').glob('06-*/sources.tsv')).read_text().splitlines();
keys=['I1','I2','I3','I4','L1','L2','L3','T1','T2','T4','O5','X2','S1'];
def item(k):
 u=next(l.split('\t')[0] for l in src if f'[{k}] ' in l);s=re.sub(r'\s+',' ',get('verify06'+k,u));print(k,len(s),' '.join(s[max(0,m.start()-21):m.start()+84] for m in list(re.finditer('запросы к|речи|на сайт|трафик|USD|Qwen|токен|NVMe|0.024|НДС',s,re.I))[:1]));
with ThreadPoolExecutor(4) as pool:list(pool.map(item,keys))
