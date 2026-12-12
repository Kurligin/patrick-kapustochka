"""Independent checks of the local prose tables only. No imports from other studies."""
from math import ceil, sqrt, fsum
from pathlib import Path
# 06, lines 97-167; (production hours, update hours, install, monthly, unique min of recordings)
roles=(1200,2000,1500,2000)
settings={'F':[(12,4,3,3),(3,1,1,1),4,1,16], 'A':[(18,6,4,6),(5,2,1.5,2),12,2,20], 'B':[(16,7,4,8),(3,2,1,3),16,3,20], 'C2':[(12,8,1,12),(3,3,.5,4),24,4,2], 'C1':[(12,8,1,16),(3,3,.5,5),32,5,2]}
def labor(h):return fsum(t*r for t,r in zip(h,roles))
def lm(i,o):return (i*31.01+o*206.50)/1e6
def native(uncached=6000,cached=6000):return (32*(660+uncached)+cached*.4+64*13200+45000*4+3600*24)*82.7937/1e6
per={'F':(0,0),'A':(0,0),'B':(lm(6000,400),99*.015),'C2':(lm(46500,3640),660*.015),'C1':(native(),0)}
def cost(p,m,extra=0,added_minutes=0):
 u=.8*p;n=1.1*u;d=.75*u;w=d+(n-d)/3;minutes=(12+added_minutes)*w
 h,hr,inst,ops,unique=settings[m]
 # count price for entire year; do not recycle package balances between halves
 t,s=per[m];api=(w+60)*t+sum(150*ceil((w/2+test)*s/150) for test in (40,20))
 tech=ops*12*2000; ment=.2*u*8*30; sup=.05*n*10*20
 infra=0
 if m!='F':
  # one full backup read monthly, three full versions, no compression, GB decimal
  volumes=[]
  for month in range(1,13):
   versions=1+(month>=5)+(month>=9)
   volumes.append(((30+unique*60*.048)*versions+.1*(n*month/12+20*versions))/1000)
  assert 2*max(volumes)<10
  infra=12*5480*ceil(10*minutes/(220*8*60*5))+12*79+sum(volumes)*1.3
 total=fsum((extra,labor(h),2*labor(hr),inst*2000,api,tech,ment,sup,infra,minutes*15))
 return [total,total/d,api,total-minutes*15-labor(h)-2*labor(hr)-inst*2000-60*(s+t)-extra,total-minutes*15,total/n,total/minutes]
def run():
 rows=Path('06.md').read_text().splitlines()[168:183];checks=0
 for row in rows:
  p,m,service,sd,y,t,tn,tm,td=[a.strip().replace(' ','').replace(',','.') for a in row.split('|')[1:-1]];p=int(p)
  T,D,api,S,Y,TN,TM=cost(p,m)
  for x,fmt in [(T,t),(D,td),(S,service),(S/(p*.6),sd),(Y,y),(TN,tn),(TM,tm)]:
   prec=.005 if '.' in fmt else .5
   if abs(x-float(fmt))>prec+1e-6: print('DIFF',p,m,x,fmt)
   else:checks+=1
 print('06 table cells within displayed rounding:',checks,'/105')
 print('Per eq.',per,'B before cancels',lm(4500,360))
 for p in (100,1000,10000):
  F,A,B=[cost(p,m)[0] for m in 'FAB'];print(p,'T/K=F at q_F=.4, A,B; B vs A@.4',*(round(x,4) for x in [.4*A/F,.4*B/F,.4*B/A]),'delta BF AF BA',*(round(x,2) for x in [B-F,A-F,B-A]),'Δm/tutor per P',round((B-F)/(30*p),4),'cost_extra2',round(cost(p,'B',added_minutes=2)[0]-B,3))
  print('B per completion incl. assumed development in year 1',round(cost(p,'B',756000)[1],2),'Api B',round(cost(p,'B')[2],3),'Δq for price=600/K',round((B-F)/(p*600),4))
 print('B, P=1000: allocation of 25% instead of full node per year',.75*12*5480,'savings/complete',.75*12*5480/600)
 print('F,A,B',*(cost(1000,m)[0] for m in 'FAB'))
 for step in (0,1.5,2):print('at 10k ΔB-F + wait',step,round(cost(10000,'B',added_minutes=step)[0]-cost(10000,'F')[0],2))
 print('B-F at 10000: break-even time if +5pp x 600', (300000-(cost(10000,'B')[0]-cost(10000,'F')[0]))/(6933.33333333*15)*60,'s slack')
 print('B vs A: added successes needed at 600', ceil((cost(1000,'B')[0]-cost(1000,'A')[0])/600))
 print('Successes needed B at p=1000 to match F at .4',ceil(400*cost(1000,'B')[0]/cost(1000,'F')[0]))
 print('adverse: two extra minutes, p before and after new node',*(round(220*8*60*5/(10*.693333333333*mins),3) for mins in (12,14)))
 print('C1 history sensitivity: if 30 turns alternating, each own previous output in full only, 440 tokens/turn',2*sum(range(15))*440,'not 12000; no-cache effect vs prior',native(92400,0)-native())
 print('A B at qF=.4, adoption thresholds at 1k',*((.4*cost(1000,m)[0]/cost(1000,'F')[0]-.4)/.8 for m in 'AB'))
 print('F vs A vs B at 1k if nonstarters never affected: no effect on others + outcome cannot exceed 0.6 when K limited to D. q req per starter', .4*cost(1000,'B')[0]/cost(1000,'F')[0]/.8)
 print('Cloud v1',*(.024*i+.0015*o for i,o in [(77.31,306.68),(45.01,185.06)]))
 for unit in (1000,2000):print('02 one, two streams',unit,59+max(0,unit-100)*.37,397+max(0,unit-1250)*.32,99+max(0,unit-1100)*.095,99+max(0,2*unit-1100)*.095)
 print('04 envelope, ASCII bytes, 120/88, total static/dynamic at high other', 16000*.020*2,120/88,120/88+.98,120/88+1.63)
 print('F tail and balanced-cell sensitivity in PAIGE 03')
 cells=[[5.85,7.3,5.95],[4.75,5.70,4.80],[6.10,6.70,7.15]];sd=[[1.35,1.45,1.57],[1.62,1.38,1.57],[1.45,1.38,1.27]]
 g=sum(map(sum,cells))/9;res=sum(x*x for row in sd for x in row)/9
 f=20*sum((x-sum(row)/3-sum(t[j] for t in cells)/3+g)**2 for row in cells for j,x in enumerate(row))/(4*res)
 for v in [2.27,f]:x=171/(171+4*v);print(v,x**85.5*(1+85.5*(1-x)))
 print('Bastani relative',-.054/.321,'upper zero 20,60,100 n',*(1-.05**(1/n) for n in [20,60,100]),'03 margin',1.96*sqrt(.5/25),'paired 3-0',2*(.5**3))
 print('conditional N if p=.4/.45, z=.975,.8',ceil(((1.96*sqrt(2*.425*.575)+.842*sqrt(.4*.6+.45*.55))/.05)**2))
 print('R-7 intersections',[(s,a) for s in ('<','=','>','?') for a in ('yes','no','?') if (s=='>' or a=='yes') and (s=='?' or a=='?')])
 assert checks==105
if __name__=='__main__':run()
