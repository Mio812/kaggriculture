# -*- coding: utf-8 -*-
# 0915 夜:把 Ahmed V43 内嵌的 yhay81 0913 新路线(id 100-128, 28 条)并入我方路线库 → routes_tetsutani_v4b.json(id 64-91, noswitch, 自带终局),
#   state_keys 同 route_state_keys.py 口径;之后用 d6_table.py(ROUTES_FILE 覆盖)重算人群胜率表比较。用法: python intent/add_v43_routes.py
import os, sys, json, collections
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); import kagsim
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/intent'); from tape_states import farm_state
V = json.load(open('/mnt/d/kaggle/data/index/routes_tetsutani_v4.json')); R43 = json.load(open('/mnt/d/kaggle/data/index/routes_v43_ahmed_decoded.json'))
S43 = json.load(open('/mnt/d/kaggle/data/index/shops_v43_ahmed_decoded.json'))
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}; BOUNDS = (216, 288, 360, 432)
new_ids = sorted((int(k) for k in R43 if int(k) >= 100)); base = max(int(k) for k in V['routes']) + 1
idmap = {}; keys = dict(V['state_keys']); routes = dict(V['routes']); nosw = list(V.get('noswitch') or [])
print('base id', base, 'new routes', len(new_ids))
for i, rid43 in enumerate(new_ids):
    T = R43[str(rid43)]; rid = base + i; idmap[rid43] = rid
    g = kagsim.Game(1000003); k = {}
    for t in range(719):
        if t in BOUNDS:
            o = g.observe(0); fs = farm_state(o, 0); k[str(t)] = fs['tiles_nw'] + '|' + fs['farmer']
        g.step(T[t] if t < len(T) else PASS, PASS)
    money = g.observe(0)['farms'][0]['money']
    routes[str(rid)] = T; keys[str(rid)] = k; nosw.append(rid)
    same216 = [r for r, kk in V['state_keys'].items() if kk.get('216') == k['216']]
    print('  v43 %d -> rid %d | solo(默认店序) %.0f | 216 键 %s 同键旧路线 %d 个' % (rid43, rid, money, k['216'][:10], len(same216)))
V['routes'] = routes; V['state_keys'] = keys; V['noswitch'] = nosw
V['v43_idmap'] = {str(a): b for a, b in idmap.items()}; V['v43_shop_table'] = {'|'.join(x['shops']): idmap.get(int(x['route']), int(x['route'])) for x in S43}
V['source'] = str(V.get('source', '')) + ' + v4b(0915): 28 routes decoded from ahmedberatozer V43 payload (= yhay81 0913 routes, Apache-2.0), ids 64-91, noswitch'
json.dump(V, open('/mnt/d/kaggle/data/index/routes_tetsutani_v4b.json', 'w'))
print('wrote routes_tetsutani_v4b.json routes', len(routes))
