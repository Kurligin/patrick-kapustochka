"""Independent recomputation for the primary decision: approved clips + model planning. No platform, no external calls."""
from pathlib import Path as P
import sys,math,json
sys.path.insert(0,str(next(P('.').glob('06-*/'))))
import economics as e
# One reference policy as in 06, one module/12 months; no online TTS in B0. All units rubles, minutes.
rows=[]
for n in [100,1000,10000]:
 D=.60*n;starts=.88*n; lessons= D+(starts-D)/3; minutes=12*lessons; releases=3;qa=60
 backup=sum((1+(i-1)//4)*(.03+20*60*.000048+.002)+.0001*starts*i/12 for i in range(1,13));storage=12*79+backup*1.3
 slots=max(1,math.ceil(minutes*10/105600/5));infra=5480*12*slots+storage
 employees=minutes*15;human=starts*.05*10*20+.8*n*.2*8*30
 price=(6000*31.01+400*206.50)/1e6;alt=(6000*45.01+400*185.06)/1e6
 micro=price*(lessons+qa);package=150*(math.ceil(1.485*(lessons/2+40)/150)+math.ceil(1.485*(lessons/2+20)/150))
 F=32900+2*9100+8000+12*2000+human+employees
 A=51600+2*16250+24000+12*4000+infra+human+employees
 B0=55200+2*15100+32000+12*6000+infra+human+employees+micro
 B=B0+package;build=5*14*6*1800
 ref={k:e.calc(k,n)['total'] for k in ['F','A','B']};ref['B0']=e.calc('B',n,e.replace(e.BASE,b_tts=0))['total']
 ours=dict(F=F,A=A,B=B,B0=B0)
 for m in ours:assert math.isclose(ours[m],ref[m],abs_tol=.01),(n,m,ours[m],ref[m])
 out=dict(n=n,D=D,minutes=minutes,slots=slots,backup=backup,storage=storage,infra=infra,employees=employees,human=human,B0_api=micro,B0_alt=alt*(lessons+qa),B_tts=package,**ours,B0_minus_F=B0-F,B0_minus_A=B0-A,B0_plus_build=B0+build,break_even_pp_600=(B0-F)/6/n,delta_5pp=(B0-F)/(.05*n),min_mentor=(B0-F)/30/n)
 print('n',n,{k:round(v,3) for k,v in out.items() if k not in ('backup','storage','n')});
 for m in ['F','A','B0','B','C2','C1']:
  x=e.calc(m if m!='B0' else 'B',n,e.BASE if m!='B0' else e.replace(e.BASE,b_tts=0));print(m,*(round(x[k],2) for k in ['new','change','api_per_min','full_per_min','full_per_d','total','all_api']))
 out['per_finish']={}
 for k in ('quiet','base','stress','shared_vm','finish50','wait2','peak50','updates6','extra_qa','rework','build'):
  x=e.calc('B',n,e.replace(e.BASE,b_tts=0,**e.SHOCKS[k]));out['per_finish'][k]=round(x['full_per_d'],2)
 print(out['per_finish']);rows.append(out)
P('work/verified-costs.json').write_text(json.dumps(rows,indent=2))
