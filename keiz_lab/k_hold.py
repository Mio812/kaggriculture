# 纯 JSON 读盘: 逐小时的 持仓(仓+背包) / 市场下单意图 / 工数 / 现金, 双席. 不跑引擎.
import os, sys, json, glob, collections
OUT = '/mnt/d/kaggle/kaggriculture/keiz_lab/data'
TEAM = sys.argv[1] if len(sys.argv) > 1 else 'keiz'
EPS = sys.argv[2:]
ITEMS = ['WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER']

for e in EPS:
    f = e if e.endswith('.json') else '/mnt/d/kaggle/data/live_gold/%s.json' % e
    rep = json.load(open(f, encoding='utf-8'))
    info = rep['info']
    names = info['TeamNames']
    me = names.index(TEAM)
    steps = rep['steps']
    ep = os.path.basename(f).split('.')[0]
    rows = {0: [], 1: []}
    for si in range(719):
        d, h = divmod(si, 24)
        for p in (0, 1):
            ob = steps[si][p]['observation']
            fm = ob['farms'][p]
            pv = ob['private']
            bag = collections.Counter()
            for iv in pv['inventories']:
                for k, v in iv.items():
                    bag[k] += v
            act = steps[si + 1][p].get('action') or {}
            so = collections.Counter(); bo = collections.Counter(); hire = 0; land = 0
            ani = collections.Counter(); sd = collections.Counter()
            for mo in (act.get('market') or []):
                if not mo:
                    continue
                op = mo[0]
                q = int(mo[2]) if len(mo) >= 3 else 1
                if op == 'SELL':
                    so[mo[1]] += q
                elif op == 'BUY_PRODUCT':
                    bo[mo[1]] += q
                elif op == 'BUY_ANIMAL':
                    ani[mo[1]] += q
                elif op == 'BUY_SEED':
                    sd[mo[1]] += q
                elif op == 'HIRE':
                    hire += 1
                elif op == 'BUY_LAND':
                    land += 1
            rows[p].append({'d': d, 'h': h, 'money': fm['money'], 'hands': len(fm['hands']),
                            'hires_today': fm.get('hires_today', 0),
                            'shed': {i: pv['shed'].get(i, 0) for i in ITEMS if pv['shed'].get(i, 0)},
                            'bag': {i: bag[i] for i in ITEMS if bag[i]},
                            'px': {i: ob['market']['prices'][i] for i in ITEMS},
                            'minv': {i: ob['market']['inventory'][i] for i in ITEMS},
                            'sell_o': dict(so), 'buyp_o': dict(bo), 'hire_o': hire, 'land_o': land,
                            'ani_o': dict(ani), 'seed_o': dict(sd), 'n_orders': len(act.get('market') or [])})
    json.dump({'ep': ep, 'me': me, 'names': names, 'rows': rows}, open(os.path.join(OUT, ep + '_hold.json'), 'w'))
    print('hold', ep, 'me=', me)
