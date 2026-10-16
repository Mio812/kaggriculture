# -*- coding: utf-8 -*-
# 从番茄块来源录带里抽出「加雇两人」的逐步位置与动作(d18-29):kagsim 按原局种子回放(对手 PASS 即可, 农场动作不依赖对手), 记录 hands[11], hands[12] 的 (x,y) 与动作。
import os, sys, json, collections
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); import kagsim
P = json.load(open(sys.argv[1])); T = P['tape']; seed = int(P['seed']); UNITS = [int(x) for x in os.environ.get('UNITS', '12,13').split(',')]
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
g = kagsim.Game(seed); log = []
for t in range(719):
    o = g.observe(0); f = o['farms'][0]
    pos = [list(f['farmer'])] + [list(h) for h in (f.get('hands') or [])]
    a = T[t]; units = [a.get('farmer') or ['PASS']] + list(a.get('hands') or [])
    for u in UNITS:
        if u < len(units):
            log.append({'t': t, 'u': u, 'pos': pos[u] if u < len(pos) else None, 'act': units[u]})
    g.step(a, PASS)
    if t == 432: q432 = f.get('unlocked_quadrants')
print('seed', seed, 'unlocked_quadrants at 432:', q432, 'money at 432', g.observe(0)['farms'][0]['money'])
by_day = collections.defaultdict(list)
for r in log:
    if r['pos'] is not None and r['act'][0] != 'PASS': by_day[r['t'] // 24].append(r)
tiles = collections.Counter()
for d in sorted(by_day):
    acts = collections.Counter((r['act'][0]) for r in by_day[d])
    plant = [(r['u'], tuple(r['pos'])) for r in by_day[d] if r['act'][0] == 'PLANT']
    for r in by_day[d]:
        if r['act'][0] in ('PLANT', 'WATER', 'HARVEST', 'FERTILIZE'): tiles[tuple(r['pos'])] += 1
    print('d%2d %s %s' % (d, dict(acts), ('PLANT at ' + str(plant)) if plant else ''))
print('工作格(被 PLANT/WATER/HARVEST/FERTILIZE 的格):', sorted(tiles.items()))
# 每天首步位置(出生格)与最后位置
for d in range(18, 30):
    rs = [r for r in log if r['t'] // 24 == d and r['pos'] is not None]
    if rs: print('d%2d 出生格 %s 末位 %s' % (d, [r['pos'] for r in rs[:2]], [r['pos'] for r in rs[-2:]]))
json.dump(log, open('/mnt/d/kaggle/data/index/patches/block_%s.json' % os.path.basename(sys.argv[1]).split('_')[0], 'w'))
