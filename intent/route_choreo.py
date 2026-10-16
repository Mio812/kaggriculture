# -*- coding: utf-8 -*-
# Track 3 地基(0914):路线编舞解剖 —— 单机跑路线 rid, 逐步记每个单位的位置与动作 ⇒ 每格的照料序列(日, 时, 动作, 单位)。
#   问:同一格是否总由同一单位照料(局部编辑可行)?麦格的周期(种→浇→收→再种)是几天?单位每天的格集合是否固定?
#   用法: RID=0 python intent/route_choreo.py
import os, sys, json, collections
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); import kagsim
V = json.load(open('/mnt/d/kaggle/data/index/routes_tetsutani_v4.json')); ROUTES = {int(k): v for k, v in V['routes'].items()}
rid = int(os.environ.get('RID', '0')); T = ROUTES[rid]
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
g = kagsim.Game(1000003)
tile_log = collections.defaultdict(list)        # (x,y) -> [(day, hour, op, arg, unit)]
unit_tiles = collections.defaultdict(lambda: collections.defaultdict(set))   # day -> unit -> tiles acted on
ACTS = {'PLANT', 'WATER', 'HARVEST', 'FERTILIZE', 'FEED', 'CARE', 'COLLECT_FERTILIZER', 'PLACE', 'DIG', 'BUILD_COOP', 'BUILD_PASTURE'}
for t in range(719):
    o = g.observe(0); f = o['farms'][0]; pos = [tuple(f['farmer'])] + [tuple(h) for h in f['hands']]
    a = T[t] if t < len(T) else PASS
    units = [a.get('farmer') or ['PASS']] + list(a.get('hands') or [])
    for u, act in enumerate(units):
        if u < len(pos) and act and act[0] in ACTS:
            tile_log[pos[u]].append((t // 24, t % 24, act[0], act[1] if len(act) > 1 else '', u))
            unit_tiles[t // 24][u].add(pos[u])
    g.step(a, PASS)
# 统计:每格的照料单位数;麦格周期;每单位每日格集合稳定性
multi = 0; single = 0; cycles = []
for xy, L in tile_log.items():
    us = set(e[4] for e in L)
    if len(us) > 1: multi += 1
    else: single += 1
    plants = [e for e in L if e[2] == 'PLANT' and e[3] == 'WHEAT']
    for i in range(len(plants) - 1): cycles.append(plants[i + 1][0] - plants[i][0])
print('路线 %d: 有动作的格 %d, 单一照料单位的格 %d, 多单位的格 %d' % (rid, len(tile_log), single, multi))
if cycles: print('麦格补种间隔(天)分布:', sorted(collections.Counter(cycles).items()))
# 单位每日格集合的稳定性(相邻两天同一单位下标的格集合 Jaccard)
jac = []
for d in range(6, 29):
    for u in unit_tiles[d]:
        a_, b_ = unit_tiles[d][u], unit_tiles[d + 1].get(u, set())
        if a_ and b_: jac.append(len(a_ & b_) / len(a_ | b_))
print('相邻日同下标单位的格集合 Jaccard 均值 %.2f (n=%d)' % (sum(jac) / max(1, len(jac)), len(jac)))
# 样例:两块麦格与一块草莓格的完整序列
for xy, L in sorted(tile_log.items(), key=lambda kv: -len(kv[1]))[:3]:
    print('格 %s (%d 次动作):' % (xy, len(L)), ' '.join('d%dh%d:%s%s/u%d' % (e[0], e[1], e[2][:3], e[3][:2], e[4]) for e in L[:40]))
# 每日各单位动作数(工时利用)
busy = collections.Counter(); passes = collections.Counter()
for t in range(719):
    a = T[t] if t < len(T) else PASS
    for u, act in enumerate([a.get('farmer') or ['PASS']] + list(a.get('hands') or [])):
        if act and act[0] == 'PASS': passes[t // 24] += 1
        else: busy[t // 24] += 1
print('每日 PASS 单位小时(d6-29):', ' '.join('%d:%d' % (d, passes[d]) for d in range(6, 30)))
