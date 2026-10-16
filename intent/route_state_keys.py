# -*- coding: utf-8 -*-
# J1c 地基(0914):每条路线单机(对手 PASS)跑到 216/288/360 步, 记农场状态键(tiles_nw + farmer 位置哈希, 与 tape_states.farm_state 同口径),
#   写入 index/routes_tetsutani_v4.json(= v3 + state_keys);线上在 216/288/360 用同函数算自家键 ⇒ 键相同的路线才是可续接候选(动作前缀兼容)。
#   同时报:每个键下候选数分布(候选 ≥2 的键才有再选择的空间)。
import os, sys, json, collections
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); import kagsim
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/intent'); from tape_states import farm_state
SRC = sys.argv[1] if len(sys.argv) > 1 else '/mnt/d/kaggle/data/index/routes_tetsutani_v3.json'; DST = sys.argv[2] if len(sys.argv) > 2 else '/mnt/d/kaggle/data/index/routes_tetsutani_v4.json'
V3 = json.load(open(SRC)); ROUTES = {int(k): v for k, v in V3['routes'].items()}
NOSW = set(V3.get('noswitch') or []); END_STEP = int(V3.get('endgame_step', 648)); END_ROUTE = int(V3.get('endgame_route', 2))
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
BOUNDS = (216, 288, 360, 432)
keys = {}
for rid, T in sorted(ROUTES.items()):
    g = kagsim.Game(1000003); k = {}
    for t in range(max(BOUNDS) + 1):
        if t in BOUNDS:
            o = g.observe(0); fs = farm_state(o, 0); k[str(t)] = fs['tiles_nw'] + '|' + fs['farmer']
        g.step(T[t] if t < len(T) else PASS, PASS)
    keys[str(rid)] = k
V3['state_keys'] = keys
json.dump(V3, open(DST, 'w'))
for b in BOUNDS:
    c = collections.Counter(k[str(b)] for k in keys.values())
    multi = [(kk, n) for kk, n in c.items() if n >= 2]
    print('step %d: 不同键 %d 个; 候选≥2 的键 %d 个, 覆盖路线 %d/%d; 最大簇 %s' % (b, len(c), len(multi), sum(n for _, n in multi), len(keys), c.most_common(3)))
print('wrote', DST)
