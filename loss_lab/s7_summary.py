# -*- coding: utf-8 -*-
"""S7: 四局横向汇总 —— 「他们做了什么我们没做」的公共项。"""
import json
import os
import pickle
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core
import s2_econ
import s3_profile

EPS = ['105870797', '105828238', '105827275', '105820809']
NAMES = {'105870797': 'Scuba Cat(1378)', '105828238': 'Harris Bashir(1267)',
         '105827275': 'CuddleYokai(1085)', '105820809': 'jingyang tu(1139)'}
S4 = pickle.load(open('/mnt/d/kaggle/kaggriculture/loss_lab/cache/s4b.pkl', 'rb'))

print('== 逐品「净$ 差」(我们 - 他们), 净$ = 售入 - 该品采购 ==')
print('%-12s %s' % ('item', ' '.join('%16s' % NAMES[e][:16] for e in EPS)))
rows = {}
tot = Counter()
DAT = {}
for ep in EPS:
    A = s2_econ.analyse(ep)
    DAT[ep] = A
    me, op = A['me'], A['op']
    for it in core.ITEMS:
        d = ((A['rev_item'][me][it] - S4[ep]['cat'][me]['BUY_' + it]) -
             (A['rev_item'][op][it] - S4[ep]['cat'][op]['BUY_' + it]))
        rows.setdefault(it, {})[ep] = d
        tot[it] += d
for it in sorted(core.ITEMS, key=lambda i: tot[i]):
    if all(abs(rows[it].get(e, 0)) < 1 for e in EPS):
        continue
    print('%-12s %s   sum %+9.0f' % (it, ' '.join('%16.0f' % rows[it].get(e, 0) for e in EPS), tot[it]))
print('%-12s %s   sum %+9.0f' % ('SUM(item)', ' '.join('%16.0f' % sum(rows[i].get(e, 0) for i in core.ITEMS) for e in EPS),
                                 sum(tot.values())))
print('%-12s %s' % ('非品支出差', ' '.join('%16.0f' % (
    -( (S4[e]['cat'][S4[e]['me']]['HIRE'] + S4[e]['cat'][S4[e]['me']]['SEED'] + S4[e]['cat'][S4[e]['me']]['ANIMAL'] +
        S4[e]['cat'][S4[e]['me']]['LAND'] + S4[e]['cat'][S4[e]['me']]['AMBIG'])
      - (S4[e]['cat'][S4[e]['op']]['HIRE'] + S4[e]['cat'][S4[e]['op']]['SEED'] + S4[e]['cat'][S4[e]['op']]['ANIMAL'] +
         S4[e]['cat'][S4[e]['op']]['LAND'] + S4[e]['cat'][S4[e]['op']]['AMBIG']))) for e in EPS)))
print('%-12s %s' % ('实际钱差', ' '.join('%16.0f' % (DAT[e]['out']['money'][DAT[e]['me']] - DAT[e]['out']['money'][DAT[e]['op']]) for e in EPS)))

print('\n== 产能/结构 (OURS -> THEM) ==')
hdr = ['麦产', '麦卖', '麦买', '奶产', '毛产', '莓产', '瓜产', '肥产', '肥卖', '总产件', '总卖件']
print('%-20s %s' % ('', ' '.join('%12s' % h for h in hdr)))
for ep in EPS:
    A = DAT[ep]
    me, op = A['me'], A['op']
    vals = []
    for s in (me, op):
        vals.append([A['prod_item'][s]['WHEAT'], A['units_item'][s]['WHEAT'], S4[ep]['units'][s]['WHEAT'],
                     A['prod_item'][s]['MILK'], A['prod_item'][s]['WOOL'], A['prod_item'][s]['STRAWBERRY'],
                     A['prod_item'][s]['MELON'], A['prod_item'][s]['FERTILIZER'], A['units_item'][s]['FERTILIZER'],
                     sum(A['prod_item'][s].values()), sum(A['units_item'][s].values())])
    print('%-20s %s' % (NAMES[ep][:20], ' '.join('%5d->%-6d' % (a, b) for a, b in zip(vals[0], vals[1]))))

print('\n== 劳动力 (OURS -> THEM) ==')
print('%-20s %11s %11s %11s %11s %11s %11s %11s' % (
    '', 'MOVE%', 'ACT%', 'ACT:WATER', 'ACT:PLANT', 'ACT:HARVEST', 'MOVE:CARE', 'DROP+PLACE走'))
for ep in EPS:
    with open('/mnt/d/kaggle/kaggriculture/loss_lab/cache/%s.pkl' % ep, 'rb') as f:
        D = pickle.load(f)
    R, H = D['R'], D['out']['H']
    R = dict(R)
    U = s3_profile.unit_hours(R, H)
    me, op = R['me'], R['op']
    cells = []
    for s in (me, op):
        uh = U[s]['uh']
        mv = sum(v for k, v in uh.items() if k.startswith('MOVE'))
        ac = sum(v for k, v in uh.items() if k.startswith('ACT'))
        t = mv + ac + uh['PASS']
        cells.append((100.0 * mv / t, 100.0 * ac / t, uh['ACT:WATER'], uh['ACT:PLANT'], uh['ACT:HARVEST'],
                      uh['MOVE:CARE'], uh['MOVE:DROP'] + uh['MOVE:PLACE']))
    a, b = cells
    print('%-20s %5.1f->%-5.1f %5.1f->%-5.1f %5d->%-5d %5d->%-5d %5d->%-5d %5d->%-5d %5d->%-5d' % (
        NAMES[ep][:20], a[0], b[0], a[1], b[1], a[2], b[2], a[3], b[3], a[4], b[4], a[5], b[5], a[6], b[6]))
