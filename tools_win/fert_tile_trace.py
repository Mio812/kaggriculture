# 本地 d18-23 逐株缺肥分类: 缺肥株到仓距离 / 当天是否有带肥单位到过 2 步内 / 该株当天被浇水否 (说明单位到过但只浇不施)
import sys, os, collections
sys.path.insert(0, '/home/mio/kaggriculture/tools'); import grand_arena as GA, kagsim
kagsim.set_fixed_shops(True)
cand = sys.argv[1] if len(sys.argv) > 1 else 'vN12q.py'; opp = 'vT_kenjo158.py'
C = collections.Counter(); DIST = []
for k in range(2):
    seed = 1510000 + 10000 * k
    for seat in (0, 1):
        a = GA.load_agent(os.path.join(GA.DEV, cand), 'a'); b = GA.load_agent(os.path.join(GA.DEV, opp), 'b'); g = kagsim.Game(seed)
        need = {}; near = collections.Counter(); watered = set(); fertilized_on = set()
        for si in range(720):
            d, h = divmod(si, 24); o0, o1 = g.observe(0), g.observe(1); ob = o0 if seat == 0 else o1; f = ob['farms'][seat]; priv = ob.get('private') or {}
            A0 = a.agent(o0) if seat == 0 else b.agent(o0); A1 = b.agent(o1) if seat == 0 else a.agent(o1); A = A0 if seat == 0 else A1
            if 18 <= d <= 23:
                if h == 0:
                    need = {}; near = collections.Counter(); watered = set(); fertilized_on = set()
                    for y, row in enumerate(f['tiles']):
                        for x, tt in enumerate(row):
                            if isinstance(tt, dict) and tt.get('kind') == 'PLANT' and tt.get('crop') == 'STRAWBERRY' and (d - tt.get('planted_day', d)) in (9, 11, 13, 15) and tt.get('fertilized_until_day', -1) < d: need[(x, y)] = True
                units = [tuple(f['farmer'])] + [tuple(x_) for x_ in (f.get('hands') or [])]; invs = priv.get('inventories') or []
                acts = [A.get('farmer')] + list(A.get('hands') or [])
                for ui, u in enumerate(units):
                    carry = (invs[ui] or {}).get('FERTILIZER', 0) if ui < len(invs) and invs[ui] else 0
                    for c in need:
                        if abs(u[0] - c[0]) + abs(u[1] - c[1]) <= 2 and carry > 0: near[c] += 1
                    ac = acts[ui] if ui < len(acts) else None
                    if ac and ac[0] == 'WATER' and u in need: watered.add(u)
                    if ac and ac[0] == 'FERTILIZE' and u in need: fertilized_on.add(u)
                if h == 22:
                    for c in need:
                        tt = f['tiles'][c[1]][c[0]]
                        if isinstance(tt, dict) and tt.get('fertilized_until_day', -1) < d:
                            C['miss'] += 1; ds = min(abs(c[0] - sx) + abs(c[1] - sy) for sx, sy in ((4, 4), (4, 5), (5, 4), (5, 5))); DIST.append(ds)
                            if near[c] > 0: C['miss_carrier_near'] += 1
                            if c in watered: C['miss_but_watered'] += 1
                        else: C['ok'] += 1
            g.step(A0, A1)
import statistics as st
print('%s d18-23 (4 局): 需肥株 %d, 缺 %d (%.0f%%); 缺株中: 当天有带肥单位到过 2 步内 %.0f%%, 当天被浇过水 %.0f%%; 缺株到仓中位距离 %.1f' % (cand, C['miss'] + C['ok'], C['miss'], 100 * C['miss'] / max(1, C['miss'] + C['ok']), 100 * C['miss_carrier_near'] / max(1, C['miss']), 100 * C['miss_but_watered'] / max(1, C['miss']), st.median(DIST) if DIST else 0))
