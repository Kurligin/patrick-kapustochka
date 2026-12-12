"""Illustrative large-sample precision, not a local effect, not a power guarantee."""
from statistics import NormalDist
from math import ceil,sqrt
N=NormalDist(); za=N.inv_cdf(.975);zb=N.inv_cdf(.8)
for p in (.45,.6,.75):
 for delta in (.05,.1,.15):
  q=p+delta; m=(p+q)/2;n=((za*sqrt(2*m*(1-m))+zb*sqrt(p*(1-p)+q*(1-q)))/delta)**2
  print(f'p={p:.0%} q={q:.0%} delta={delta*100:.0f}pp n/arm≈{ceil(n)}')
for n in (30,50,100):print(n,'error-free independent trials: exact one-sided 95% upper limit',f'{1-.05**(1/n):.1%}')
x=171/(171+4*2.27);print('F(4,171)=2.27, upper-tail p:',x**85.5*(1+85.5*(1-x)))
