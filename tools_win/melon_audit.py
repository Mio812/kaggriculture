# 瓜每株审计(本地 cand vs opp): 收割时件数(上限 6) / 收割龄 / 窗内(龄 6-12)浇水+施肥次数 / 未收到期
import sys, os, collections
sys.path.insert(0, '/home/mio/kaggriculture/tools'); import grand_arena as GA, kagsim
kagsim.set_fixed_shops(True)
cand = sys.argv[1] if len(sys.argv) > 1 else 'vN12s.py'; opp = sys.argv[2] if len(sys.argv) > 2 else 'v48_agent.py'; nseeds = int(sys.argv[3]) if len(sys.argv) > 3 else 2
C = {s: collections.Counter() for s in ('me', 'op')}; n = 0
for k in range(nseeds):
    seed = 1510000 + 10000 * k
    for seat in (0, 1):
        a = GA.load_agent(os.path.join(GA.DEV, cand), 'a'); b = GA.load_agent(os.path.join(GA.DEV, opp), 'b'); g = kagsim.Game(seed); n += 1
        P = {s: {} for s in ('me', 'op')}
        for si in range(720):
            d, h = divmod(si, 24); o0, o1 = g.observe(0), g.observe(1)
            A0 = a.agent(o0) if seat == 0 else b.agent(o0); A1 = b.agent(o1) if seat == 0 else a.agent(o1)
            for s, sidx, ob, A in (('me', seat, o0 if seat == 0 else o1, A0 if seat == 0 else A1), ('op', 1 - seat, o1 if seat == 0 else o0, A1 if seat == 0 else A0)):
                f = ob['farms'][sidx]; tiles = f['tiles']; units = [tuple(f['farmer'])] + [tuple(x) for x in (f.get('hands') or [])]
                for ui, ac in enumerate([A.get('farmer')] + list(A.get('hands') or [])):
                    if ac and ui < len(units):
                        ux, uy = units[ui]; tt = tiles[uy][ux]
                        if isinstance(tt, dict) and tt.get('crop') == 'MELON':
                            key = (ux, uy, tt.get('planted_day')); st = P[s].setdefault(key, collections.Counter()); age = d - tt.get('planted_day', d)
                            if ac[0] == 'HARVEST': st['harv_units'] += tt.get('yield_units', 0); st['harv_age'] = age; st['harvested'] = 1
                            if ac[0] == 'WATER' and 6 <= age <= 12: st['w'] += 1; st['wf'] += int(tt.get('fertilized_until_day', -1) >= d)
                if h == 22:
                    for y, row in enumerate(tiles):
                        for x, tt in enumerate(row):
                            if isinstance(tt, dict) and tt.get('kind') == 'PLANT' and tt.get('crop') == 'MELON':
                                st = P[s].setdefault((x, y, tt.get('planted_day')), collections.Counter()); st['seen'] = 1; st['last_yu'] = tt.get('yield_units', 0)
            g.step(A0, A1)
        for s in ('me', 'op'):
            for key, st in P[s].items():
                if not st.get('seen'): continue
                C[s]['plants'] += 1
                if st.get('harvested'): C[s]['harvested'] += 1; C[s]['units'] += st['harv_units']; C[s]['age'] += st['harv_age']; C[s]['w'] += st['w']; C[s]['wf'] += st['wf']
                else: C[s]['unharv'] += 1; C[s]['unharv_yu'] += st.get('last_yu', 0)
print('%s vs %s (%d 局) 瓜 每局均值 (我 | 对)' % (cand, opp, n))
for s in ('me', 'op'):
    c = C[s]; hv = max(1, c['harvested'])
    print('  %s 株 %.1f, 收割 %.1f 株, 件/收割株 %.2f (上限 6), 收割龄 %.1f, 窗内浇 %.2f 次/株(其中带肥 %.2f), 未收 %.1f 株(存货 %.1f)' % (s, c['plants'] / n, c['harvested'] / n, c['units'] / hv, c['age'] / hv, c['w'] / hv, c['wf'] / hv, c['unharv'] / n, c['unharv_yu'] / n))
