# 莓损失分解(本地 cand vs opp): 每株: 夜间应得件数(按引擎规则: 每产出夜 +1, 浇+肥 +2) vs 实际入库件数; 截断损失(产出前已满 4) / 死亡未收 / 终局未收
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
                    if ac and ac[0] == 'HARVEST' and ui < len(units):
                        ux, uy = units[ui]; tt = tiles[uy][ux]
                        if isinstance(tt, dict) and tt.get('crop') == 'STRAWBERRY':
                            st = P[s].setdefault((ux, uy, tt.get('planted_day')), collections.Counter()); st['harv'] += tt.get('yield_units', 0)
                if h == 22:
                    for y, row in enumerate(tiles):
                        for x, tt in enumerate(row):
                            if isinstance(tt, dict) and tt.get('kind') == 'PLANT' and tt.get('crop') == 'STRAWBERRY':
                                st = P[s].setdefault((x, y, tt.get('planted_day')), collections.Counter()); age = d - tt.get('planted_day', d)
                                if age in (9, 11, 13, 15):
                                    gain = 2 if (tt.get('watered_today') and tt.get('fertilized_until_day', -1) >= d) else 1
                                    yu = tt.get('yield_units', 0); st['due'] += gain; st['trunc'] += max(0, yu + gain - 4); st['pn'] += 1
                                st['maxage'] = max(st.get('maxage', 0), age); st['last_yu'] = tt.get('yield_units', 0)
            g.step(A0, A1)
        for s in ('me', 'op'):
            for key, st in P[s].items():
                if st.get('pn', 0) == 0: continue
                C[s]['plants'] += 1; C[s]['due'] += st['due']; C[s]['harv'] += st['harv']; C[s]['trunc'] += st['trunc']
                if st.get('maxage', 0) < 15: C[s]['died_early'] += 1
                C[s]['leftover'] += max(0, st['due'] - st['trunc'] - st['harv'])
print('%s vs %s (%d 局) 每局均值 (我 | 对): 有产出的莓株 / 应得件 / 截断损失 / 入库件 / 其余损失(死亡或未收) / 未走完 15 龄的株' % (cand, opp, n))
for s in ('me', 'op'):
    c = C[s]; p = max(1, c['plants'])
    print('  %s 株 %.1f 应得 %.2f/株 截断 %.2f/株 入库 %.2f/株 其余损失 %.2f/株 早死 %.1f 株' % (s, c['plants'] / n, c['due'] / p, c['trunc'] / p, c['harv'] / p, c['leftover'] / p, c['died_early'] / n))
