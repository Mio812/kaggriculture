# -*- coding: utf-8 -*-
# 劳动校准账(0914):同一局里逐日对比 执行器实际用掉的步数(动作 + 走路 + 空转, 按单位)vs 逐日 LP 对同一农场状态的工时模型
#   (作物线 hours[tau] + 畜群 3+alpha/头 + LOGI/单位)。给出 eff 与分项系数的校准依据。
# 用法: VX_PLAN=.. python intent/labor_ledger.py <agent.py> <opp tape> [seed]
import os, sys, json, collections
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools'); sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/ceiling_lab')
import kagsim, grand_arena as GA
import daily_lp as DL
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
MOVES = ('NORTH', 'SOUTH', 'EAST', 'WEST')
LINE_OF = {'WHEAT': 'WHEAT', 'MELON': 'MELON', 'CARROT': 'CARROT', 'TOMATO': 'TOMATO', 'STRAWBERRY': 'STRAW'}
ag = sys.argv[1]; opp = json.load(open(sys.argv[2])); seed = int(sys.argv[3]) if len(sys.argv) > 3 else int(opp['seed'])
a = GA.load_agent(ag, 'lbl'); sp = int(opp.get('seat', 0)); me = 1 - sp
CL = DL.crop_lines()
g = kagsim.Game(seed)
day_acts = collections.Counter(); day_units = 0; lp_hours = 0.0; lp_anim = 0.0; lp_crop = 0.0; n_anim = 0; n_crop = 0
tot = collections.Counter()
print('%-3s %5s | %5s %5s %5s %5s | %6s %6s %6s %6s | %s' % ('day', 'units', 'acts', 'moves', 'pass', 'used', 'LP_h', 'LP_ani', 'LP_crp', 'ratio', '畜/作物格 | 动作分类'))
for i in range(720):
    o = g.observe(me); day, hour = o['day'], o['hour']
    if hour == 0 and day > 0:
        used = day_acts['acts'] + day_acts['moves']
        print('d%02d %5d | %5d %5d %5d %5d | %6.1f %6.1f %6.1f %6.2f | %2d/%2d | %s' % (
            day - 1, day_units, day_acts['acts'], day_acts['moves'], day_acts['pass'], used, lp_hours, lp_anim, lp_crop, used / max(1.0, lp_hours), n_anim, n_crop,
            ' '.join('%s:%d' % (k[:4], v) for k, v in sorted(day_acts.items()) if k not in ('acts', 'moves', 'pass'))))
        for k, v in day_acts.items():
            tot[k] += v
        tot['LP'] += lp_hours; tot['LPa'] += lp_anim; tot['LPc'] += lp_crop
        day_acts = collections.Counter()
    if hour == 0:
        f = o['farms'][me]
        n_anim = 0; n_crop = 0; lp_anim = 0.0; lp_crop = 0.0
        for row in f['tiles']:
            for t in row:
                if isinstance(t, dict):
                    if t.get('animal'):
                        n_anim += 1; lp_anim += 3.0 + DL.MOVE_ALPHA * 1.0
                    elif t.get('kind') == 'PLANT' and t.get('crop') in LINE_OF:
                        n_crop += 1
                        L = LINE_OF[t['crop']]
                        tau = day - int(t.get('planted_day', day))
                        lp_crop += CL[L]['hours'].get(tau, 0.0)
        day_units = 1 + len(f.get('hands') or [])
        lp_hours = lp_anim + lp_crop + DL.MOVE_FIXED * day_units
    if i == 719:
        break
    try:
        A = a.agent(o)
    except Exception as e:
        A = dict(PASS)
    for u in [A.get('farmer')] + list(A.get('hands') or []):
        if not u:
            continue
        op = u[0]
        if op == 'PASS':
            day_acts['pass'] += 1
        elif op in MOVES:
            day_acts['moves'] += 1
        else:
            day_acts['acts'] += 1; day_acts[op] += 1
    if hour == 1:
        day_units = 1 + len(o['farms'][me].get('hands') or [])          # 雇工 h1 才出生
        lp_hours = lp_anim + lp_crop + DL.MOVE_FIXED * day_units
    b = opp['tape'][i] if i < len(opp['tape']) else PASS
    g.step(b, A) if sp == 0 else g.step(A, b)
print('季合计: acts %d moves %d pass %d used %d | LP %.0f (畜 %.0f 作物 %.0f) | used/LP %.2f | moves/acts %.2f' % (
    tot['acts'], tot['moves'], tot['pass'], tot['acts'] + tot['moves'], tot['LP'], tot['LPa'], tot['LPc'], (tot['acts'] + tot['moves']) / max(1.0, tot['LP']), tot['moves'] / max(1.0, tot['acts'])))
print('动作分类合计:', {k: v for k, v in sorted(tot.items()) if k not in ('acts', 'moves', 'pass', 'LP', 'LPa', 'LPc')})
