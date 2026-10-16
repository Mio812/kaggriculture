# -*- coding: utf-8 -*-
# 负局差分(0915 夜):同骨架对手, 每局逐品类 产/卖/收入/支出/丢弃 的双方差, 加畜群与买地时刻 ⇒ 「差一点」到底差在哪一层。用法: python intent/loss_diff.py <replay.json>...
import os, sys, json, collections
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); import kagsim
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
ITEMS = ('WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER')
agg = collections.defaultdict(float); n = 0
for rp in sys.argv[1:]:
    J = json.load(open(rp)); ST = J['steps']; seed = int(J['info']['seed']); names = J['info'].get('TeamNames') or ['?', '?']
    my = 1 if 'Mio' in str(names[1]) else 0; op = 1 - my
    acts = lambda s: [((ST[t + 1][s].get('action') if t + 1 < len(ST) else None) or PASS) for t in range(719)]
    A, B = acts(0), acts(1); g = kagsim.Game(seed)
    herd = [collections.Counter(), collections.Counter()]; land = [[], []]; hires = [0, 0]; sells_h = [collections.Counter(), collections.Counter()]
    for t in range(719):
        for s, ac in ((0, A[t]), (1, B[t])):
            for m in (ac.get('market') or []):
                if not m: continue
                if m[0] == 'BUY_ANIMAL': herd[s][m[1]] += int(m[2])
                if m[0] == 'BUY_LAND': land[s].append(t // 24)
                if m[0] == 'HIRE': hires[s] += 1
                if m[0] == 'SELL' and len(m) > 2: sells_h[s][t % 24] += 1
        g.step(A[t], B[t])
    o = g.observe(0); f = o['farms']; tel = [g.telemetry(0), g.telemetry(1)] if hasattr(g, 'telemetry') else None
    money = [f[0]['money'], f[1]['money']]; margin = money[my] - money[op]
    # production/sales from the final observation via kagsim telemetry if available
    row = {'ep': os.path.basename(rp)[:9], 'opp': names[op][:14], 'margin': margin, 'herd_my': dict(herd[my]), 'herd_op': dict(herd[op]), 'land_my': land[my], 'land_op': land[op], 'hires': (hires[my], hires[op])}
    if tel:
        for it in ITEMS:
            row['P_' + it[:4]] = int((tel[my]['produced_by_item'] or {}).get(it, 0)) - int((tel[op]['produced_by_item'] or {}).get(it, 0)); agg['P_' + it[:4]] += row['P_' + it[:4]]
            row['S_' + it[:4]] = int((tel[my]['sold_by_item'] or {}).get(it, 0)) - int((tel[op]['sold_by_item'] or {}).get(it, 0)); agg['S_' + it[:4]] += row['S_' + it[:4]]
        row['rev'] = tel[my]['sell_revenue'] - tel[op]['sell_revenue']; row['spend'] = tel[my]['total_spend'] - tel[op]['total_spend']; agg['rev'] += row['rev']; agg['spend'] += row['spend']
        row['disc'] = int(tel[my]['shed_discarded_units']) - int(tel[op]['shed_discarded_units']); agg['disc'] += row['disc']
    n += 1
    print('%s vs %-14s 差额 %+7.0f | 畜 我 %s 他 %s | 地 我 %s 他 %s | 雇 %s | 产差 %s | 卖差 %s | 收入差 %+.0f 支出差 %+.0f 丢差 %+d' % (row['ep'], row['opp'], margin, row['herd_my'], row['herd_op'], row['land_my'], row['land_op'], row['hires'], {k[2:]: v for k, v in row.items() if k.startswith('P_') and v}, {k[2:]: v for k, v in row.items() if k.startswith('S_') and v}, row.get('rev', 0), row.get('spend', 0), row.get('disc', 0)))
print('均值(我−他, %d 局): %s' % (n, {k: round(v / n, 1) for k, v in agg.items()}))
