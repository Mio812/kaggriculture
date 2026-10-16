# -*- coding: utf-8 -*-
# 从 tetsutani(restored_results54_horizon4, = yhay81 shop-router 0908/0909/0911 主干)解码出的 payload 装 13 条整局路线 + d6 店序路由表 + d27 终局切换,
#   写成 index/routes_tetsutani.json 供 dev_vT7.py 使用。R42 开局市场单覆盖照抄(BUY 13 / BUY 30 / SELL 30)。
import json, re, os, hashlib
RAW = '/mnt/d/kaggle/data/index/routes_tetsutani_raw.json'
MAIN = '/mnt/d/kaggle/kaggriculture/intel_notes/tetsutani_main.py'
data = json.load(open(RAW))
routes = {0: list(data['base'])}
for rid, patch in data['patches'].items():
    tape = list(routes[0])
    for t, a in patch:
        tape[t] = a
    routes[int(rid)] = tape
src = open(MAIN, encoding='utf-8').read()
m = re.search(r"state\['route'\]=(\{.*?\})\.get", src, re.S)
table_src = m.group(1)
table = eval(table_src)                                            # {('BAKERY','YARN_STORE'): 3, ...}
R42 = [['BUY_PRODUCT', 'WHEAT', 13], ['BUY_PRODUCT', 'WHEAT', 30], ['SELL', 'WHEAT', 30]]
for rid in routes:
    a0 = dict(routes[rid][0]); a0['market'] = [list(o) for o in R42]; routes[rid][0] = a0
out = {'routes': {str(k): v for k, v in routes.items()}, 'table': {'|'.join(k): v for k, v in table.items()}, 'endgame_step': 648, 'endgame_route': 2,
       'source': 'tetsutani/market-smart-farming-kaggriculture (restored_results54_horizon4) = yhay81 shop-router 0908/0909/0911 lineage; decoded 0914'}
json.dump(out, open('/mnt/d/kaggle/data/index/routes_tetsutani.json', 'w'))
print('routes', len(routes), 'table', len(table), 'e.g.', list(table.items())[:4])
for rid in sorted(routes):
    t = routes[rid]
    h = hashlib.md5(json.dumps(t[:144]).encode()).hexdigest()[:8]
    diff = sum(1 for i in range(719) if t[i] != routes[0][i])
    print('route %2d: 144-prefix %s, differs from base at %d steps' % (rid, h, diff))
