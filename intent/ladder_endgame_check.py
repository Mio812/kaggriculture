# -*- coding: utf-8 -*-
# 0926: 天梯负局收官段(d27 h0 → 终局)双方逐品类卖出件数/收入与钱差变化(kagsim_tel2 双方真实动作重放, 遥测差分)
import sys, os, json, glob
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/engine/kagsim_tel2'); import kagsim
D = sys.argv[1]; MY = {'Z-A', 'MioValentine'}; PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
P = ['WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER']
tot = {}
for fp in sorted(glob.glob(os.path.join(D, '1*.json'))):
    J = json.load(open(fp)); names = J['info'].get('TeamNames') or []; ST = J['steps']
    mine = [s for s in (0, 1) if names and names[s] in MY]
    if len(mine) != 1: continue
    me = mine[0]; op = 1 - me
    acts = [[((ST[t + 1][s].get('action') if t + 1 < len(ST) else None) or PASS) for t in range(719)] for s in (0, 1)]
    kagsim.set_shop_schedule(ST[-1][0]['observation']['town']['unlocked_shops']); g = kagsim.Game(int(J['info']['seed']))
    snap = None
    for t in range(719):
        if t == 648:
            f = g.observe(0)['farms']; snap = (f[me]['money'] - f[op]['money'], g.telemetry(me), g.telemetry(op))
        g.step(acts[0][t], acts[1][t])
    f = g.observe(0)['farms']; kagsim.set_shop_schedule([]); a, b = g.telemetry(me), g.telemetry(op)
    d0, a0, b0 = snap
    rev = {it: (a['sell_rev_by_item'][it] - a0['sell_rev_by_item'][it]) - (b['sell_rev_by_item'][it] - b0['sell_rev_by_item'][it]) for it in P}
    units = {it: ((a['sold_by_item'][it] - a0['sold_by_item'][it]), (b['sold_by_item'][it] - b0['sold_by_item'][it])) for it in P}
    fin = f[me]['money'] - f[op]['money']
    for it in P: tot[it] = tot.get(it, 0) + rev[it]
    big = sorted(P, key=lambda it: abs(rev[it]), reverse=True)[:3]
    print('%s %-14s d27 起钱差 %+6.0f → 终局 %+6.0f (收官 %+5.0f) | 收官收入差最大: %s' % (os.path.basename(fp)[:-5], names[op][:14], d0, fin, fin - d0,
          ' · '.join('%s %+.0f (件 %d/%d)' % (it[:5], rev[it], units[it][0], units[it][1]) for it in big)))
print('收官收入差合计(我−对手, 15 局):', {it[:5]: round(v) for it, v in tot.items() if abs(v) > 100})
