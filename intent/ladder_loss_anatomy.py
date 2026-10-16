# -*- coding: utf-8 -*-
# 0926: 天梯回放逐局钱差解剖 —— 用双方真实动作(steps[t+1].action, 录带错位规则)在 kagsim_tel2 里原种子原店序重放(先核对终局钱逐美元),
#   按 d6 对手类型(self / lock / nonmirror)分组: 逐品类收入差、分类支出差、双方畜出逃/封顶丢失、逐日钱差。
#   用法: python intent/ladder_loss_anatomy.py <ladder_dir> [MY_NAMES]
import sys, os, json, glob, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/engine/kagsim_tel2'); import kagsim
D = sys.argv[1]; MY = set((sys.argv[2] if len(sys.argv) > 2 else 'Z-A,MioValentine').split(','))
P = ['WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER']
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
def cell(x):
    if x is None: return None
    if not isinstance(x, dict): return (str(x),)
    if x.get('kind') == 'WEED': return None
    return (x.get('kind'), x.get('crop') or x.get('animal') or x.get('building') or '', x.get('planted_day'), x.get('placed_day'), x.get('yield_units'))
G = collections.defaultdict(list)
for fp in sorted(glob.glob(os.path.join(D, '1*.json'))):
    J = json.load(open(fp)); names = J['info'].get('TeamNames') or []; ST = J['steps']
    mine = [s for s in (0, 1) if names and names[s] in MY]
    if len(mine) != 1: continue
    me = mine[0]; op = 1 - me
    seed = J['info'].get('seed'); shops = ST[-1][0]['observation']['town']['unlocked_shops']
    acts = [[((ST[t + 1][s].get('action') if t + 1 < len(ST) else None) or PASS) for t in range(719)] for s in (0, 1)]
    kagsim.set_shop_schedule(shops); g = kagsim.Game(int(seed)); daily = []
    for t in range(719):
        if t == 144:
            o = g.observe(0)['farms']
            nd = sum(1 for y in range(10) for x in range(10) if cell(o[me]['tiles'][y][x]) != cell(o[op]['tiles'][y][x])); lead = o[me]['money'] - o[op]['money']
        g.step(acts[0][t], acts[1][t])
        if t % 24 == 23 or t == 718:
            f = g.observe(0)['farms']; daily.append(f[me]['money'] - f[op]['money'])
    fin = g.observe(0)['farms']; kagsim.set_shop_schedule([])
    orig = ST[-1][0]['observation']['farms']
    ok = abs(fin[me]['money'] - orig[me]['money']) < 0.5 and abs(fin[op]['money'] - orig[op]['money']) < 0.5
    typ = 'nonmirror' if nd > 0 else ('self' if abs(lead) < 0.5 else ('lock' if lead >= 1 else 'behind'))
    a, b = g.telemetry(me), g.telemetry(op)
    d = {'rev_' + it: a['sell_rev_by_item'][it] - b['sell_rev_by_item'][it] for it in P}
    d['n_' + 'WOOL'] = a['sold_by_item']['WOOL'] - b['sold_by_item']['WOOL']
    for k in ('spend_seed', 'spend_animal', 'spend_product', 'spend_land', 'hire_paid'): d[k] = -(a[k] - b[k])
    d['esc_me'] = sum(a['animal_escaped'].values()); d['esc_op'] = sum(b['animal_escaped'].values())
    d['cap_me'] = sum(a['animal_cap_lost'].values()); d['cap_op'] = sum(b['animal_cap_lost'].values())
    d['margin'] = fin[me]['money'] - fin[op]['money']
    G[typ].append((os.path.basename(fp)[:-5], names[op], ok, d, daily))
for typ, L in G.items():
    n = len(L)
    print('==== %s: %d 局(重放逐美元复现 %d)' % (typ, n, sum(1 for x in L if x[2])))
    for ep, nm, ok, d, daily in L:
        print('  %s %-18s 差 %+6.0f | 出逃 我 %d 对 %d | 封顶丢 我 %d 对 %d | d9 %+5.0f d15 %+5.0f d21 %+5.0f d27 %+5.0f' % (ep, nm[:18], d['margin'], d['esc_me'], d['esc_op'], d['cap_me'], d['cap_op'], daily[9], daily[15], daily[21], daily[27]))
    keys = ['rev_' + it for it in P] + ['spend_seed', 'spend_animal', 'spend_product', 'spend_land', 'hire_paid']
    avg = {k: sum(x[3][k] for x in L) / n for k in keys}
    print('  均值(我−对手): ' + ' · '.join('%s %+.0f' % (k.replace('rev_', '').replace('spend_', 's_')[:9], v) for k, v in avg.items() if abs(v) >= 50))
