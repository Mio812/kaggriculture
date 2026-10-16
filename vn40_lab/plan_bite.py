# -*- coding: utf-8 -*-
"""计划是否真的承重: 把一份计划的目标改掉, 看执行器的实际轨迹跟不跟着走。
用法: python plan_bite.py <tape> <plan> '<transform json>'
transform: {"plant":{"STRAWBERRY":0.5}, "herd":{"COW":2.0}, "hands":0.7}  —— 乘性缩放(四舍五入)
"""
import json, os, sys
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/vn40_lab')
import track_gate as TG

TAPE = sys.argv[1]
PLAN = sys.argv[2]
TR = json.loads(sys.argv[3]) if len(sys.argv) > 3 else {}
OUT = '/mnt/d/kaggle/kaggriculture/vn40_lab/plans/_bite.json'

p = json.load(open(PLAN))
for e in p['days']:
    for c, k in (TR.get('plant') or {}).items():
        if c in e['plant']:
            e['plant'][c] = int(round(e['plant'][c] * k))
    for s, k in (TR.get('herd') or {}).items():
        if s in e['herd']:
            e['herd'][s] = int(round(e['herd'][s] * k))
    if 'hands' in TR and e.get('hands') is not None:
        e['hands'] = int(round(e['hands'] * TR['hands']))
json.dump(p, open(OUT, 'w'), indent=1)

base = TG.play_with_plan('vN40a.py', TAPE, PLAN)
bite = TG.play_with_plan('vN40a.py', TAPE, OUT)
print('原计划   me=%8.0f op=%8.0f diff=%+8.0f' % (base['me'], base['op'], base['diff']))
print('改计划   me=%8.0f op=%8.0f diff=%+8.0f   transform=%s' % (bite['me'], bite['op'], bite['diff'], TR))
print()
pl = {int(e['day']): e for e in p['days']}
print('  %-14s %s' % ('day', ' '.join('%3d' % d for d in range(29))))
for c in ('STRAWBERRY', 'MELON', 'WHEAT'):
    print('  %-14s %s' % ('计划' + c[:5], ' '.join('%3d' % pl[d]['plant'].get(c, 0) for d in range(29))))
    for tag, r in (('原', base), ('改', bite)):
        got = {x['day']: x for x in r['dev'] if 'plant_got' in x}
        print('  %-14s %s' % (tag + '实际' + c[:5], ' '.join(('%3d' % (got[d]['plant_got'].get(c, 0) + got[d]['seeds'].get(c, 0)) if d in got else '  .') for d in range(29))))
for s in ('COW', 'SHEEP'):
    print('  %-14s %s' % ('计划' + s[:5], ' '.join('%3d' % pl[d]['herd'].get(s, 0) for d in range(29))))
    for tag, r in (('原', base), ('改', bite)):
        got = {x['day']: x for x in r['dev'] if 'herd_got' in x}
        print('  %-14s %s' % (tag + '实际' + s[:5], ' '.join(('%3d' % got[d]['herd_got'].get(s, 0) if d in got else '  .') for d in range(29))))
print('  %-14s %s' % ('计划hands', ' '.join('%3d' % (pl[d].get('hands') or 0) for d in range(29))))
for tag, r in (('原', base), ('改', bite)):
    got = {x['day']: x for x in r['dev'] if 'hands_got' in x}
    print('  %-14s %s' % (tag + '实际hands', ' '.join(('%3d' % got[d]['hands_got'] if d in got else '  .') for d in range(29))))
