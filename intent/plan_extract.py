# -*- coding: utf-8 -*-
# 本体 E0(0914):把血统路线「反编译」成计划(不含走位):每格的种植事件(日, 作物)与收割日、畜栏建造/放畜(日, 格, 畜种)、每日雇工数、每日采购(种子/麦/肥/地/畜)、每日卖单。
#   用单机重放取每单位动作时所站的格。输出 index/plan_route<RID>.json;并打印计划摘要, 作为编译器(E1)的输入与对照基准。
import os, sys, json, collections
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); import kagsim
V = json.load(open('/mnt/d/kaggle/data/index/routes_tetsutani_v4.json')); ROUTES = {int(k): v for k, v in V['routes'].items()}
NOSW = set(V.get('noswitch') or []); END_STEP = int(V.get('endgame_step', 648)); END_ROUTE = int(V.get('endgame_route', 2))
RID = int(os.environ.get('RID', '0')); T = ROUTES[RID] if (RID in NOSW or RID >= 13) else ROUTES[RID][:END_STEP] + ROUTES[END_ROUTE][END_STEP:]
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
g = kagsim.Game(1000003)
plant = collections.defaultdict(list); harvest = collections.defaultdict(list); build = []; place = []; fert = collections.defaultdict(list); water = collections.Counter(); feed = collections.Counter(); care = collections.Counter(); collect = collections.Counter()
hires = collections.Counter(); buys = collections.defaultdict(list); sells = collections.defaultdict(list); moves = 0; passes = 0; acts_by_day = collections.Counter()
for t in range(719):
    o = g.observe(0); f = o['farms'][0]; pos = [tuple(f['farmer'])] + [tuple(h) for h in f['hands']]
    a = T[t] if t < len(T) else PASS; d = t // 24; h = t % 24
    for u, act in enumerate([a.get('farmer') or ['PASS']] + list(a.get('hands') or [])):
        if not act or u >= len(pos): continue
        op = act[0]; xy = pos[u]
        if op == 'PLANT': plant[xy].append((d, act[1] if len(act) > 1 else '?'))
        elif op == 'HARVEST': harvest[xy].append(d)
        elif op in ('BUILD_COOP', 'BUILD_PASTURE'): build.append((d, h, xy, op))
        elif op == 'PLACE' and len(act) > 1 and act[1] in ('COW', 'SHEEP', 'GOOSE'): place.append((d, h, xy, act[1]))
        elif op == 'FERTILIZE': fert[xy].append(d)
        elif op == 'WATER': water[d] += 1
        elif op == 'FEED': feed[d] += 1
        elif op == 'CARE': care[d] += 1
        elif op == 'COLLECT_FERTILIZER': collect[d] += 1
        elif op in ('NORTH', 'SOUTH', 'EAST', 'WEST'): moves += 1
        elif op == 'PASS': passes += 1
        if op != 'PASS': acts_by_day[d] += 1
    for m in (a.get('market') or []):
        if not m: continue
        if m[0] == 'HIRE': hires[d] += 1
        elif m[0] in ('BUY_SEED', 'BUY_PRODUCT', 'BUY_ANIMAL', 'BUY_LAND'): buys[d].append([h] + list(m))
        elif m[0] == 'SELL' and len(m) > 2 and int(m[2]) < 500: sells[d].append([h, m[1], int(m[2])])
    g.step(a, PASS)
f = g.observe(0)['farms'][0]; tel = g.telemetry(0)
plan = {'rid': RID, 'money_solo': f['money'], 'produced': tel['produced_by_item'], 'plant': {'%d,%d' % xy: ev for xy, ev in plant.items()}, 'harvest': {'%d,%d' % xy: ds for xy, ds in harvest.items()},
        'build': build, 'place': place, 'fertilize': {'%d,%d' % xy: ds for xy, ds in fert.items()}, 'hires': dict(hires), 'buys': {str(d): v for d, v in buys.items()}, 'sells': {str(d): v for d, v in sells.items()},
        'daily': {str(d): {'water': water[d], 'feed': feed[d], 'care': care[d], 'collect': collect[d], 'acts': acts_by_day[d]} for d in range(30)}, 'moves': moves, 'passes': passes}
json.dump(plan, open('/mnt/d/kaggle/data/index/plan_route%d.json' % RID, 'w'))
print('路线 %d 单机钱 %.0f 产量 %s' % (RID, f['money'], {k: v for k, v in tel['produced_by_item'].items() if v}))
print('种植事件 %d 格 %d 次;收割 %d 次;建栏 %d 放畜 %d;施肥 %d 次;雇工/日 %s' % (len(plant), sum(len(v) for v in plant.values()), sum(len(v) for v in harvest.values()), len(build), len(place), sum(len(v) for v in fert.values()), dict(sorted(hires.items()))))
print('走 %d PASS %d;每日动作 %s' % (moves, passes, dict(sorted(acts_by_day.items()))))
crop_days = collections.Counter((c, d) for ev in plant.values() for d, c in ev)
print('按日种植(作物:日→次):', {c: sorted([(d, n) for (cc, d), n in crop_days.items() if cc == c]) for c in ('WHEAT', 'STRAWBERRY', 'MELON', 'CARROT')})
print('放畜:', place)
