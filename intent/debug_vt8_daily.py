# -*- coding: utf-8 -*-
# vT8 逐日诊断:每天打印 我方钱/对手钱、DP 卖单量 vs 路线先验卖量(同天)、日末仓存、当天被截的卖单(want>avail)。
import os, sys, json, time, collections
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA
seed = int(os.environ.get('SEED', '1000003')); opp_env = dict(kv.split('=', 1) for kv in os.environ.get('OPP_ENV', '').split(',') if '=' in kv)
for k in list(os.environ):
    if k.startswith('VT7_'): os.environ.pop(k)
B = GA.load_agent('/mnt/d/kaggle/kaggriculture/dev_vT8.py', 'b8')
for k, v in opp_env.items(): os.environ[k] = v
A = GA.load_agent('/mnt/d/kaggle/kaggriculture/dev_vT7.py', 'a7') if opp_env else None
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
ST = json.load(open(os.environ['STREAMS_FILE']))
g = kagsim.Game(seed)
day_sell = collections.Counter(); day_route = collections.Counter(); day_opp = collections.Counter(); short = 0
route_id = None
for i in range(719):
    ob = g.observe(0); oa = g.observe(1)
    b = B.agent(ob); a = A.agent(oa) if A else PASS
    if i == 144: route_id = B._state['route']; pri = ST['routes'][str(route_id)]
    for m in (b.get('market') or []):
        if m and len(m) > 2 and m[0] == 'SELL': day_sell[m[1]] += int(m[2])
    for m in (a.get('market') or []):
        if m and len(m) > 2 and m[0] == 'SELL' and m[1] in ('MILK', 'WOOL', 'STRAWBERRY'): day_opp[m[1]] += min(int(m[2]), 999)
    if route_id is not None:
        for it in ('MILK', 'WOOL', 'STRAWBERRY', 'EGG'):
            day_route[it] += pri['route_sold'][it].get(str(i), 0)
    g.step(b, a)
    if i % 24 == 23 and i >= 143:
        o = g.observe(0); f = o['farms']; shed = o['private']['shed']
        carry = dict(B._state.get('carry', {}))
        print('d%2d 我 %6.0f 对 %6.0f | DP卖 奶%3d 毛%3d 莓%3d 蛋%3d | 路线先验卖 奶%3d 毛%3d 莓%3d 蛋%3d | 对手挂 奶%3d 毛%3d 莓%3d | 仓 麦%3d 奶%2d 毛%2d 莓%2d 肥%2d 总%3d | carry %s' % (
            i // 24, f[0]['money'], f[1]['money'], day_sell['MILK'], day_sell['WOOL'], day_sell['STRAWBERRY'], day_sell['EGG'],
            day_route['MILK'], day_route['WOOL'], day_route['STRAWBERRY'], day_route['EGG'], day_opp['MILK'], day_opp['WOOL'], day_opp['STRAWBERRY'],
            shed.get('WHEAT', 0), shed.get('MILK', 0), shed.get('WOOL', 0), shed.get('STRAWBERRY', 0), shed.get('FERTILIZER', 0), sum(v for k, v in shed.items() if k not in ('COW', 'SHEEP', 'GOOSE')), {k: v for k, v in carry.items() if v}))
        day_sell.clear(); day_route.clear(); day_opp.clear()
