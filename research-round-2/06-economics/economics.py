#!/usr/bin/env python3
"""Сценарии, не замеры. Python 3.9+, stdlib. Нет сети, записи файлов и внешних зависимостей.
python3 -B economics.py [--json | --check | --people 1000]
Срез 12.12.2026; ключи тарифов в sources.tsv. Ввод — параметры ниже или функция calc.
Рубли, человеко-часы, секунды, десятичные GB. Период: первые 12 месяцев, один курс.
"""
import argparse
import json
from dataclasses import dataclass, replace, asdict
from math import ceil, isclose

# Публичные ориентиры, не котировка. Timeweb [I1–I3], Selectel [L1–L3].
VM_MONTH, BACKUP10_MONTH, RESTORE_GB = 5480., 79., 1.3
IN_M, OUT_M = 31.01, 206.5  # без попаданий в кэш, O включает платное рассуждение
# Звукограм [T1–T4], обычный голос. Сценарий тратит только базовые пакеты.
TTS_RUB_1000, PACK_TOKENS, PACK_RUB = 1., 150., 150.
# OpenAI [O1–O4]: USD/1M, вход, кэшированный вход, выход. [O5]: срез, не прогноз.
AUDIO, TEXT, FX = (32., .40, 64.), (4., .40, 24.), 82.7937
AWS_EXAMPLE = .01  # [S1]: за минуту streaming в крупном примере, не включено

# Ниже — только иллюстрации; F — сильная альтернатива в уже работающей LMS.
# Часы (методист/контент, эксперт, оба голоса с правами, инженер), в т.ч. DOC.
# Строка: выпуск, частичная правка, ввод (инженер ч), сопровождение (ч/мес), минуты клипов.
DOC = ((2., 1., 0., 1.), (.5, .5, 0., .5))
HOURS = {
    'F':  ((12,4,3,3), (3,1,1,1),   4,1,16),
    'A':  ((18,6,4,6), (5,2,1.5,2),12,2,20),
    'B':  ((16,7,4,8), (3,2,1,3),  16,3,20),
    'C2': ((12,8,1,12),(3,3,.5,4), 24,4, 2),
    'C1': ((12,8,1,16),(3,3,.5,5), 32,5, 2),
}
RATES = (1200.,2000.,1500.,2000.)
SCENARIOS = tuple(HOURS)
SIZES = (100,1000,10000)

@dataclass(frozen=True)
class Params:
    adoption: float = .80       # U/P, уникальные начавшие за год из назначенных
    finish: float = .75         # D/U, завершение у человека не более одного
    retries: float = .10        # дополнительные незавершённые попытки / U
    edits: int = 2              # частичные изменения, равномерно, см. release_months
    qa: int = 20                # стендовых полных эквивалентов на выпуск
    lost: float = .10           # лишняя генерация и передача относительно полезной
    stt_again: float = .10      # лишние полные записи вопросов, не новые вопросы
    voice: float = 1.
    draft: float = 1.           # лишние незаконченные планы / полный эквивалент
    b_complex: float = 1.       # доля вопросов, ушедших с правил на планирование B
    b_tts: float = 1.           # доля новых фраз B, для которых покупаем синтез
    tts_rate: float = TTS_RUB_1000
    chars_second: float = 15.   # символы для синтеза, не токены LLM
    context: float = 1.         # множитель текстового входа на попытку
    hist: float = 12000.        # повторно переданные аудиотокены C1, обе роли вместе
    cached_hist: float = .50
    fx: float = FX
    peak: float = 10.           # отношение пика к среднему в 220*8 рабочих часов
    slots: int = 5              # одновременно на условный сервер, НЕ измерение
    vm_factor: float = 1.       # отношение внутреннего тарифа к ориентиру
    labour: float = 1.          # коэффициент всех ставок, включая время учеников
    extra_qa_h: float = 0.      # дополнительное время эксперта на каждый выпуск
    tickets: float = .05        # обращений в поддержку на попытку
    escalations: float = .20    # разборов с наставником на начавшего
    extra_minutes: float = 0.   # ожидание/накладные минуты на полный эквивалент
    other: float = 0.           # отдельная цена внедрения/разработки/лицензии в год 1

BASE = Params()

def div(n,d):
    return n/d if d else None

def rub(hours,p):
    return sum(h*r for h,r in zip(hours,RATES))*p.labour

def up(x):
    return ceil(x-1e-10)  # без ложной ступени при 2.0000000000000004

def unit(mode,p):
    """Один полный эквивалент (сумма трёх сегментов); 04 §8 + явные накладные."""
    native = mode=='C1'
    b, cascade = mode=='B', mode=='C2'
    active = mode!='F'
    u = 60*p.voice*(1+p.stt_again) if active else 0.
    d = p.draft*(p.b_complex if b else 1.) if b or cascade else 0.
    calls = 3*p.b_complex if b else (30. if cascade or native else 0.)
    it = (calls+d)*1500*p.context
    ot = calls*120+d*40
    # Потерянная аудиочасть уже в оплаченных планах: не добавляем те же токены ещё раз.
    gen = (1+p.lost)*(90*p.b_complex*p.b_tts if b else (600. if cascade or native else 0.))
    chars = 0. if native else gen*p.chars_second
    synth = chars*p.tts_rate/1000
    text = (it*IN_M+ot*OUT_M)/1e6
    new_audio = history = 0.
    if native:
        text = (it*TEXT[0]+ot*TEXT[2])*p.fx/1e6
        new_audio = (10*u*AUDIO[0]+20*gen*AUDIO[2])*p.fx/1e6
        history = p.hist*((1-p.cached_hist)*AUDIO[0]+p.cached_hist*AUDIO[1])*p.fx/1e6
    return dict(u=u, i=it, o=ot, plans=calls+d, gen=gen, chars=chars, tts=synth,
                text=text, audio=new_audio, history=history,
                api=text+synth+new_audio+history)

def calc(mode,people,p=BASE):
    """Первая годовая когорта, математические ожидания; дробные люди в стресс-сценариях."""
    assert mode in HOURS and people>=0 and 0<=p.edits<12 and p.slots>0
    assert all(0<=a<=1 for a in (p.adoption,p.finish,p.voice,p.b_complex,p.b_tts,p.cached_hist))
    assert min(asdict(p).values())>=0
    fresh,change,deploy,run,clips = HOURS[mode]
    u = people*p.adoption
    done = u*p.finish
    starts = u*(1+p.retries)
    partial = starts-done
    eq = done+partial/3
    minutes = (12+p.extra_minutes)*eq
    x = unit(mode,p)
    release_months = [1+12*i//(p.edits+1) for i in range(1+p.edits)]
    qa_total = p.qa*len(release_months)
    # Абонемент 186 дней; два независимых полугодовых бюджета, без переноса остатков.
    # Ровный поток слушателей по месяцам, QA в месяце релиза. Бонусы не закладываем.
    halves = [eq/2+p.qa*sum((m-1)//6==half for m in release_months) for half in (0,1)]
    used = x['tts']*(eq+qa_total)
    packs = [up(x['tts']*h/PACK_TOKENS) for h in halves]
    paid = sum(packs)*PACK_RUB
    unused = paid-used
    # QA на каждую версию оценена по потреблению. В эксплуатации только разница до пакета.
    costs = [rub(h,p)+p.extra_qa_h*RATES[1]*p.labour+p.qa*x['api'] for h in (fresh,change)]
    versions = costs[0]+p.edits*costs[1]
    install = deploy*RATES[3]*p.labour+p.other
    peak = p.peak*minutes/(220*8*60)
    servers = 0 if mode=='F' else max(1,up(peak/p.slots))
    # Две ротационные копии данных на конец каждого месяца; тест чтения одной в месяц.
    # 30 MB на версию вместе с индексом и 0.1 MB на попытку/пробу; без сырого микрофона.
    def data(month):
        n=sum(m<=month for m in release_months)
        return n*(.030+clips*60*48000/1e9) + .0001*(starts*month/12+n*p.qa)
    backup_gb = 2*data(12)
    if backup_gb>10 and mode!='F':
        raise ValueError('Пересчитайте тариф бэкапа: превышены 10 GB')
    restores = sum(data(m) for m in range(1,13))
    compute = servers*VM_MONTH*12*p.vm_factor
    storage = 0 if mode=='F' else BACKUP10_MONTH*12 + restores*RESTORE_GB
    # Трафик клиента: выход (PCM 24 кГц, 2 байта, лишняя передача и 2 MB на 2D),
    # вход (PCM 16 кГц, 2 байта); сверху 20% транспортного запаса. QA отдельно от учеников.
    out_gb = (48000*600*(1+p.lost)*eq+2e6*starts)*1.2/1e9
    in_gb = 32000*x['u']*eq*1.2/1e9
    stt_cpu_h = x['u']*(eq+qa_total)*.25/3600 if mode in ('A','B','C2') else 0.
    api_run = eq*x['api']+unused
    ops = run*12*RATES[3]*p.labour
    tickets = starts*p.tickets*10/60*1200*p.labour
    mentor = u*p.escalations*8/60*1800*p.labour
    service = compute+storage+api_run+ops+tickets+mentor
    learner = minutes/60*900*p.labour
    budget = versions+install+service
    total = budget+learner
    return dict(mode=mode,P=people,U=u,N=starts,D=done,partial=partial,W=eq,minutes=minutes,
                questions=(0 if mode=='F' else eq*3),usage=x,qa_eq=qa_total,release_months=release_months,
                tts_packs=packs,tts_paid=paid,tts_used=used,tts_unused=unused,
                new=costs[0],change=costs[1],versions=versions,install=install,peak=peak,servers=servers,
                compute=compute,storage=storage,backup_gb=backup_gb,restores_gb=restores,
                client_egress=out_gb,client_ingress=in_gb,stt_cpu_h=stt_cpu_h,
                api_run=api_run,all_api=api_run+qa_total*x['api'],ops=ops,tickets=tickets,mentor=mentor,
                service=service,learner=learner,budget=budget,total=total,
                api_per_min=div(x['api'],12+p.extra_minutes),run_per_min=div(service,minutes),
                full_per_min=div(total,minutes),per_start=div(total,starts),run_per_d=div(service,done),
                budget_per_d=div(budget,done),full_per_d=div(total,done),per_person=div(total,people))

def compare(x,f,q=.40,mentor_hour=1800.):
    """Только пороги. q — условная доля K в контроле среди назначенных, НЕ эффект."""
    assert x['P']==f['P'] and x['P']>0
    extra = x['total']-f['total']
    return dict(delta=extra,delta_per_assigned=extra/x['P'],
                mentor_min=extra/x['P']*60/mentor_hour, q_for_equal_cost_per_K=q*x['total']/f['total'],
                value_per_extra_K_if_5pp=extra/x['P']/.05)

# Меняем по одному параметру либо указываем группу связанных изменений явно.
SHOCKS = {
    'base':{}, 'start40':dict(adoption=.40), 'finish50':dict(finish=.50),
    'rework':dict(retries=.30,lost=.50,stt_again=.30,draft=3),
    'light':dict(b_complex=.25), 'no_tts_B':dict(b_tts=0),
    'pro_voice':dict(tts_rate=5), 'ctx4':dict(context=4), 'extra_qa':dict(extra_qa_h=4),
    'updates0':dict(edits=0), 'updates6':dict(edits=6), 'peak50':dict(peak=50),
    'shared_vm':dict(vm_factor=.25), 'wait2':dict(extra_minutes=2),
    'lower_labour':dict(labour=.7), 'higher_labour':dict(labour=1.3),
    'low_history':dict(hist=0), 'high_history':dict(hist=48000,cached_hist=0),
    'fx20':dict(fx=FX*1.20), 'build':dict(other=5*14*6*1800),
    'quiet':dict(labour=.7,edits=0,peak=5,b_complex=.25),
    'stress':dict(labour=1.3,edits=6,peak=50,tts_rate=5,context=4,extra_qa_h=4,
                  lost=.50,draft=3,retries=.30,stt_again=.30,hist=48000,cached_hist=0),
}

def grid(sizes):
    out=[]
    for n in sizes:
        f=calc('F',n)
        for mode in SCENARIOS:
            x=calc(mode,n)
            out.append({**x,**compare(x,f)})
    return out

def sensitivity(n):
    return {k:{mode:calc(mode,n,replace(BASE,**changes))['full_per_d']
               for mode in SCENARIOS if not(mode=='F' and k=='build')}
            for k,changes in SHOCKS.items()}

def reference():
    clean=replace(BASE,lost=0,draft=0,stt_again=0,hist=0)
    return dict(doc=[rub(h,BASE) for h in DOC],B_clean=unit('B',clean),
                B_draft=unit('B',replace(clean,draft=1)),
                B_exchange_clean=unit('B',clean)['api']/3, B_exchange=unit('B',BASE)['api']/3,
                C1_new_usd=unit('C1',clean)['audio']/FX,
                aws_example_usd_for_66s=3*1.1*(ceil(20)/60)*AWS_EXAMPLE)

def thresholds(n):
    """Illustrative values only. One source of benefit at a time; no double counting."""
    f,a,b = (calc(m,n) for m in 'FAB')
    d=compare(b,f)
    t=calc('B',n,replace(BASE,extra_minutes=2))
    no_tts=calc('B',n,replace(BASE,b_tts=0))
    return dict(B_minus_A=b['total']-a['total'], B_minus_F=d['delta'],
                claimed_share_of_F_mentor=d['delta']/f['mentor'],
                licence_ceiling_if_5pp_600=n*.05*600-d['delta'],
                B_delay_2min_delta=t['total']-b['total'],
                B_no_tts_total=no_tts['total'], B_no_tts_all_api=no_tts['all_api'],
                B_cost_per_K_if_40pct=b['total']/(n*.40),
                production_only_equal_edits=(b['new']-a['new'])/(a['change']-b['change']),
                annual_mentor_minutes_F=f['mentor']/30)

def verify():
    ref=reference()
    assert ref['doc']==[6400.,2600.]
    assert isclose(ref['C1_new_usd'],.7872)
    assert isclose(ref['B_clean']['text'],.213885)
    assert isclose(ref['B_draft']['text'],.26866)
    assert isclose(ref['aws_example_usd_for_66s'],.011)
    assert isclose(unit('B',BASE)['tts'],1.485)
    assert isclose(unit('C2',BASE)['text'],(46500*31.01+3640*206.50)/1e6)
    for n in SIZES:
        for m in SCENARIOS:
            x=calc(m,n)
            assert isclose(x['N'],.88*n) and isclose(x['D'],.6*n) and isclose(x['minutes'],8.32*n)
            assert x['tts_unused']>=-1e-7 and x['tts_unused']<300
            assert x['servers']==(0 if m=='F' else 1+(n==10000))
            v=x['usage']
            assert isclose(x['all_api'],(v['api']-v['tts'])*(x['W']+60)+x['tts_paid'])
            assert isclose(x['total'],x['service']+x['learner']+x['new']+2*x['change']+x['install'])
            assert isclose(x['full_per_d']*x['D'],x['full_per_min']*x['minutes'])
            if m in ('A','F'): assert x['all_api']==0
            if m=='C1': assert v['tts']==x['stt_cpu_h']==0
            for c in SHOCKS.values():
                y=calc(m,n,replace(BASE,**c))
                assert y['total']>0 and y['full_per_d']>0
    assert calc('B',100,replace(BASE,finish=0))['full_per_d'] is None
    assert calc('C2',100,replace(BASE,adoption=0))['full_per_min'] is None
    assert calc('B',100,replace(BASE,b_tts=0))['tts_paid']==0
    assert calc('A',6346)['servers']==1 and calc('A',6347)['servers']==2
    assert calc('B',100)['tts_packs']==[1,1]
    print('OK: профиль 04, тарифная арифметика, пакеты, ступень мощности, балансы, нулевые знаменатели, все сценарии')

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--json',action='store_true',help='Подробные строки и чувствительность в stdout')
    parser.add_argument('--check',action='store_true')
    parser.add_argument('--people',type=int,help='Назначенные в год; базовая сетка 100, 1000, 10000')
    a=parser.parse_args()
    if a.check: return verify()
    if a.people is not None and a.people<=0: parser.error('Укажите положительный размер когорты')
    sizes=[a.people] if a.people else SIZES
    rows=grid(sizes)
    if a.json:
        print(json.dumps(dict(date='2026-12-12',params=asdict(BASE),reference=reference(),rows=rows,
                              shocks=SHOCKS,sensitivity_per_d={n:sensitivity(n) for n in sizes},
                              thresholds={n:thresholds(n) for n in sizes}),
                         ensure_ascii=False,indent=2,allow_nan=False))
        return
    print('RUB; первый год. Легенда, первоисточники и рамки: report.md, sources.tsv')
    keys='P mode U N D minutes new change install service budget total full_per_min full_per_d delta_per_assigned mentor_min q_for_equal_cost_per_K'.split()
    print(' '.join(keys))
    for row in rows:
        print(' '.join(f'{row[k]:.3f}' if isinstance(row[k],float) else str(row[k]) for k in keys))
    n=a.people or 1000
    print(f'Чувствительность полной стоимости завершения при P={n}:')
    for k,s in sensitivity(n).items(): print(k,' '.join(f'{m}={x:.2f}' for m,x in s.items()))

if __name__=='__main__': main()
