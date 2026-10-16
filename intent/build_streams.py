# -*- coding: utf-8 -*-
# 为 vT8(DP 卖单层)预计算每条路线的先验流:arrivals[item][step](路线农场动作的可卖入仓流, 单跑重建)与 opp[item][step](同路线带 lead2 壳的镜像对手卖出流)。
#   用法: ROUTES_FILE=.. python intent/build_streams.py [SEED=1000003] → index/vt8_streams.json
import os, sys, json
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/intent')
import sell_dp as SD
kv = dict(a.split('=', 1) for a in sys.argv[1:] if '=' in a)
seed = int(kv.get('SEED', '1000003'))
ROUTES_FILE = os.environ.get('ROUTES_FILE', '/mnt/d/kaggle/data/index/routes_tetsutani.json'); os.environ['ROUTES_FILE'] = ROUTES_FILE
AG = '/mnt/d/kaggle/kaggriculture/dev_vT7.py'
R = json.load(open(ROUTES_FILE)); n_routes = len(R['routes'])
out = {'seed': seed, 'routes': {}}
for r in range(n_routes):
    S = SD.extract_streams(AG, {'VT7_FORCE_ROUTE': str(r)}, seed)
    O = SD.extract_streams(AG, {'VT7_FORCE_ROUTE': str(r), 'VT7_SELL_FIRST': '1', 'VT7_SELL_LEAD': '1', 'VT7_LEAD_N': '2', 'VT7_LEAD_XDRAIN': '1'}, seed)
    out['routes'][str(r)] = {'arrivals': {it: {str(t): q for t, q in S['arrivals'][it].items() if q} for it in SD.DP_ITEMS},
                             'opp': {it: {str(t): q for t, q in O['sold'][it].items() if q} for it in SD.DP_ITEMS},
                             'route_sold': {it: {str(t): q for t, q in S['sold'][it].items() if q} for it in SD.DP_ITEMS},
                             'route_hold': {it: {str(t): q for t, q in S['hold'][it].items() if q} for it in SD.DP_ITEMS},
                             'solo_money': S['money'], 'mismatch': S['mismatch']}
    tot = {it: sum(S['arrivals'][it].values()) for it in SD.DP_ITEMS}
    print('route %2d solo %.0f mismatch %d arrivals %s' % (r, S['money'], S['mismatch'], tot), flush=True)
json.dump(out, open('/mnt/d/kaggle/data/index/vt8_streams.json', 'w'))
print('wrote index/vt8_streams.json')
