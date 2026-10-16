# -*- coding: utf-8 -*-
# 直接对打的逐品类解剖(0915):A vs B 在给定种子, 记录双方 畜群购买/买地/雇工/产量/卖量/收入/支出/丢弃 与逐日差额。用法: SEEDS=2400002,2400008 python intent/h2h_autopsy.py <A.py> <B.py>
import os, sys, json, time, importlib.util, collections
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); import kagsim
A_PATH, B_PATH = sys.argv[1], sys.argv[2]; SEEDS = [int(x) for x in os.environ.get('SEEDS', '2400002').split(',')]
ITEMS = ('WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER')
def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
for seed in SEEDS:
    A = load(A_PATH, 'pkgA'); B = load(B_PATH, 'pkgB'); mods = {0: A, 1: B}
    for m in mods.values():
        try: m._state.clear()
        except Exception: pass
    g = kagsim.Game(seed); herd = [collections.Counter(), collections.Counter()]; land = [[], []]; hires = [0, 0]; marg = {}; acts_n = [collections.Counter(), collections.Counter()]; daily = {}
    if 'prev' in dir(): del prev
    rev_item = [collections.Counter(), collections.Counter()]; qty_item = [collections.Counter(), collections.Counter()]; ptel = [g.telemetry(0), g.telemetry(1)]
    for t in range(719):
        acts = {}
        px = (g.observe(0).get('market') or {}).get('prices') or {}
        for s in (0, 1):
            o = g.observe(s); o['step'] = t; acts[s] = mods[s].agent(o, None)
            for m in (acts[s].get('market') or []):
                if not m: continue
                if m[0] == 'BUY_ANIMAL': herd[s][m[1]] += int(m[2])
                if m[0] == 'BUY_LAND': land[s].append(t // 24)
                if m[0] == 'HIRE': hires[s] += 1
            for u in [acts[s].get('farmer') or ['PASS']] + list(acts[s].get('hands') or []):
                if u: acts_n[s][u[0]] += 1
        g.step(acts[0], acts[1])
        ntel = [g.telemetry(0), g.telemetry(1)]
        for s in (0, 1):
            dq = {k: int(v) - int(ptel[s]['sold_by_item'].get(k, 0)) for k, v in ntel[s]['sold_by_item'].items() if int(v) - int(ptel[s]['sold_by_item'].get(k, 0)) > 0}
            dr = ntel[s]['sell_revenue'] - ptel[s]['sell_revenue']
            if dq:
                w = {k: v * float(px.get(k, 1) or 1) for k, v in dq.items()}; tw = sum(w.values()) or 1.0
                for k, v in dq.items(): qty_item[s][k] += v; rev_item[s][k] += dr * w[k] / tw
        ptel = ntel
        if t % 24 == 0:
            f = g.observe(0)['farms']; marg[t // 24] = f[0]['money'] - f[1]['money']
        if t % 24 == 23 and t // 24 >= int(os.environ.get('DAY_FROM', '23')):
            tl = [g.telemetry(0), g.telemetry(1)]
            if 'prev' in dir():
                for s in (0, 1):
                    dsold = {k[:4]: int(v) - int(prev[s]['sold_by_item'].get(k, 0)) for k, v in tl[s]['sold_by_item'].items() if int(v) - int(prev[s]['sold_by_item'].get(k, 0))}
                    daily.setdefault(t // 24, {})[s] = (dsold, tl[s]['sell_revenue'] - prev[s]['sell_revenue'], tl[s]['total_spend'] - prev[s]['total_spend'])
            prev = tl
    f = g.observe(0)['farms']; tel = [g.telemetry(0), g.telemetry(1)]
    print('seed %d 店序 %s | 终局 A %.0f B %.0f 差 %+.0f' % (seed, [s[:5] for s in g.observe(0)['town']['unlocked_shops']], f[0]['money'], f[1]['money'], f[0]['money'] - f[1]['money']))
    print('  畜 A %s B %s | 地 A %s B %s | 雇 A %d B %d' % (dict(herd[0]), dict(herd[1]), land[0], land[1], hires[0], hires[1]))
    for s, tag in ((0, 'A'), (1, 'B')):
        print('  %s 产 %s | 卖 %s | 收 %.0f 支 %.0f 丢 %d 死单 %d' % (tag, {k[:4]: int(v) for k, v in tel[s]['produced_by_item'].items() if v}, {k[:4]: int(v) for k, v in tel[s]['sold_by_item'].items() if v}, tel[s]['sell_revenue'], tel[s]['total_spend'], tel[s]['shed_discarded_units'], tel[s]['sell_dead_units']))
    print('  A 动作 %s' % dict(acts_n[0].most_common(10))); print('  B 动作 %s' % dict(acts_n[1].most_common(10)))
    print('  逐品类 卖量 A/B 与 均价 A/B: ' + '  '.join('%s %d/%d @%.0f/%.0f' % (it[:4], qty_item[0][it], qty_item[1][it], rev_item[0][it] / max(1, qty_item[0][it]), rev_item[1][it] / max(1, qty_item[1][it])) for it in ITEMS if qty_item[0][it] or qty_item[1][it]))
    print('  逐品类 收入差 A−B: ' + '  '.join('%s %+.0f' % (it[:4], rev_item[0][it] - rev_item[1][it]) for it in ITEMS if qty_item[0][it] or qty_item[1][it]) + ' | 总 %+.0f' % (sum(rev_item[0].values()) - sum(rev_item[1].values())))
    print('  差额按日 ' + ' '.join('d%d:%+.0f' % (d, marg[d]) for d in sorted(marg) if d % 3 == 0 or d >= 26))
    for d in sorted(daily):
        for s, tag in ((0, 'A'), (1, 'B')):
            ds, rv, sp = daily[d][s]; print('    d%d %s 卖 %s 收 %.0f 支 %.0f' % (d, tag, ds, rv, sp))
