# -*- coding: utf-8 -*-
# vT7 各路线在 144/216 步的农场状态键(与 tape_states.py 同口径), 对照人群主干键 8ce01e427b/ec858a3b58;并统计状态索引里各 144 键的席位数。
import os, sys, json, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/intent'); sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import tape_states as TS, kagsim, grand_arena as GA
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
R = json.load(open(os.environ['ROUTES_FILE']))
for rid in ['0', '2', '5']:
    T = R['routes'][rid]
    g = kagsim.Game(1000003); keys = {}
    for i in range(217):
        if i in (144, 216):
            k = TS.farm_state(g.observe(0), 0); keys[i] = k['tiles_nw'] + '/' + k['farmer']
        g.step(T[i], PASS)
    print('route', rid, 'k144', keys[144], 'k216', keys[216])
S = json.load(open('/mnt/d/kaggle/data/index/tape_states.json'))
c = collections.Counter(v['144']['tiles_nw'] + '/' + v['144']['farmer'] for v in S.values() if v.get('144'))
print('状态索引 144 键 前 6:', c.most_common(6), '总席位', sum(c.values()))
