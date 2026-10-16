# 同局精确对比 (cand vs opp, 固定店, 双席 × nseeds): ① 每株莓一生: 产出夜数 / 浇+肥覆盖 / 收获件数 / 最终去向(收完/成草/未完)  ② 引擎 telemetry 总成交 + 仓差分项成交件数
import sys, os, collections
sys.path.insert(0, '/home/mio/kaggriculture/tools'); import grand_arena as GA, kagsim
kagsim.set_fixed_shops(True)
cand = sys.argv[1] if len(sys.argv) > 1 else 'vN12s.py'; opp = sys.argv[2] if len(sys.argv) > 2 else 'v48_agent.py'; nseeds = int(sys.argv[3]) if len(sys.argv) > 3 else 2
ITEMS = ['STRAWBERRY', 'MELON', 'WHEAT', 'MILK', 'WOOL', 'EGG', 'FERTILIZER']
SHED = {(4, 4), (4, 5), (5, 4), (5, 5)}
B = {s: collections.Counter() for s in ('me', 'op')}; S = {s: collections.Counter() for s in ('me', 'op')}; n = 0
for k in range(nseeds):
    seed = 1510000 + 10000 * k
    for seat in (0, 1):
        a = GA.load_agent(os.path.join(GA.DEV, cand), 'a'); b = GA.load_agent(os.path.join(GA.DEV, opp), 'b'); g = kagsim.Game(seed); n += 1
        plants = {s: {} for s in ('me', 'op')}   # (x,y,planted_day) -> stats
        for si in range(720):
            d, h = divmod(si, 24); o0, o1 = g.observe(0), g.observe(1)
            A0 = a.agent(o0) if seat == 0 else b.agent(o0); A1 = b.agent(o1) if seat == 0 else a.agent(o1)
            for s, sidx, ob, A in (('me', seat, o0 if seat == 0 else o1, A0 if seat == 0 else A1), ('op', 1 - seat, o1 if seat == 0 else o0, A1 if seat == 0 else A0)):
                f = ob['farms'][sidx]; tiles = f['tiles']; units = [tuple(f['farmer'])] + [tuple(x) for x in (f.get('hands') or [])]
                priv = ob.get('private') or {}; invs = priv.get('inventories') or []
                for ui, ac in enumerate([A.get('farmer')] + list(A.get('hands') or [])):
                    if ac and ac[0] == 'HARVEST' and ui < len(units):
                        ux, uy = units[ui]; tt = tiles[uy][ux]
                        if isinstance(tt, dict) and tt.get('crop') == 'STRAWBERRY':
                            key = (ux, uy, tt.get('planted_day')); st = plants[s].setdefault(key, collections.Counter()); st['units'] += tt.get('yield_units', 0); st['harv'] += 1
                if h == 22:
                    for y, row in enumerate(tiles):
                        for x, tt in enumerate(row):
                            if isinstance(tt, dict) and tt.get('kind') == 'PLANT' and tt.get('crop') == 'STRAWBERRY':
                                key = (x, y, tt.get('planted_day')); st = plants[s].setdefault(key, collections.Counter()); st['alive'] = 1
                                age = d - tt.get('planted_day', d)
                                if age in (9, 11, 13, 15):
                                    st['pn'] += 1; w = tt.get('watered_today', False); fu = tt.get('fertilized_until_day', -1) >= d
                                    st['pn_wf'] += int(w and fu); st['pn_w'] += int(w); st['pn_f'] += int(fu)
                # 仓差分项成交(含买入): sold = shed0 + drops + night + buys - picks - shed1  (下一步计算)
                S[s]['_shed0'] = dict(priv.get('shed') or {}); S[s]['_acts'] = [A.get('farmer')] + list(A.get('hands') or []); S[s]['_units'] = units; S[s]['_invs'] = invs; S[s]['_mk'] = A.get('market') or []
            g.step(A0, A1)
            o = g.observe(0); o1n = g.observe(1)
            for s, sidx, obn in (('me', seat, o if seat == 0 else o1n), ('op', 1 - seat, o1n if seat == 0 else o)):
                sh0 = S[s]['_shed0']; sh1 = (obn.get('private') or {}).get('shed') or {}; drops = collections.Counter(); picks = collections.Counter(); buys = collections.Counter(); night = collections.Counter()
                for ui, ac in enumerate(S[s]['_acts']):
                    if not ac or ui >= len(S[s]['_units']): continue
                    if ac[0] == 'DROP' and S[s]['_units'][ui] in SHED and ui < len(S[s]['_invs']) and S[s]['_invs'][ui]:
                        for it, q in S[s]['_invs'][ui].items(): drops[it] += q
                    if ac[0] == 'PICKUP' and len(ac) >= 3 and S[s]['_units'][ui] in SHED:
                        try: picks[str(ac[1])] += int(ac[2])
                        except Exception: pass
                for mo in S[s]['_mk']:
                    if mo and len(mo) >= 3 and mo[0] == 'BUY_PRODUCT':
                        try: buys[str(mo[1])] += int(mo[2])
                        except Exception: pass
                if h == 23:
                    for iv in S[s]['_invs']:
                        for it, q in (iv or {}).items(): night[it] += q
                for it in ITEMS:
                    sold = sh0.get(it, 0) + drops[it] + night[it] + buys[it] - picks[it] - sh1.get(it, 0)
                    if sold > 0: S[s]['sold_' + it] += sold
        for s, sidx in (('me', seat), ('op', 1 - seat)):
            t = g.telemetry(sidx); S[s]['rev'] += t['sell_revenue']; S[s]['spend'] += t['total_spend']; S[s]['units'] += t['sold_units']; S[s]['money'] += g.observe(sidx)['farms'][sidx]['money']
            for key, st in plants[s].items():
                B[s]['plants'] += 1; B[s]['units'] += st['units']; B[s]['pn'] += st['pn']; B[s]['pn_wf'] += st['pn_wf']; B[s]['pn_w'] += st['pn_w']; B[s]['pn_f'] += st['pn_f']
                if st['pn'] >= 4: B[s]['full4'] += 1
print('%s vs %s (%d 局) 每局均值 (我 | 对)' % (cand, opp, n))
for s in ('me', 'op'):
    b = B[s]
    print('  %s 莓株 %.1f/局, 件/株 %.2f, 产出夜/株 %.2f (满 4 夜的株占 %.0f%%), 产出夜 浇+肥 %.0f%% (浇 %.0f%% 肥 %.0f%%)' % (s, b['plants'] / n, b['units'] / max(1, b['plants']), b['pn'] / max(1, b['plants']), 100 * b['full4'] / max(1, b['plants']), 100 * b['pn_wf'] / max(1, b['pn']), 100 * b['pn_w'] / max(1, b['pn']), 100 * b['pn_f'] / max(1, b['pn'])))
print('  引擎 telemetry: 终钱 %.0f|%.0f  卖出收入 %.0f|%.0f  支出 %.0f|%.0f  成交件 %.0f|%.0f' % (S['me']['money'] / n, S['op']['money'] / n, S['me']['rev'] / n, S['op']['rev'] / n, S['me']['spend'] / n, S['op']['spend'] / n, S['me']['units'] / n, S['op']['units'] / n))
print('  仓差分项成交件/局: ' + '  '.join('%s %.0f|%.0f' % (it[:4], S['me']['sold_' + it] / n, S['op']['sold_' + it] / n) for it in ITEMS))
