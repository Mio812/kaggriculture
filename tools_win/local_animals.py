# 本地动物审计 vs 反应式对手: 畜日 / 未喂 / 未照料 / 封顶(产量=max_held, 产出被截)日 / 收获单位, 按物种 (我 | 对)
import sys, os, collections
sys.path.insert(0, '/home/mio/kaggriculture/tools'); import grand_arena as GA, kagsim
kagsim.set_fixed_shops(True)
cand = sys.argv[1] if len(sys.argv) > 1 else 'vN12r.py'; opp = sys.argv[2] if len(sys.argv) > 2 else 'v48_agent.py'; nseeds = int(sys.argv[3]) if len(sys.argv) > 3 else 2
MAXH = {'COW': 6, 'SHEEP': 6, 'GOOSE': 4}
C = {s: collections.Counter() for s in ('me', 'op')}; n = 0
for k in range(nseeds):
    seed = 1510000 + 10000 * k
    for seat in (0, 1):
        a = GA.load_agent(os.path.join(GA.DEV, cand), 'a'); b = GA.load_agent(os.path.join(GA.DEV, opp), 'b'); g = kagsim.Game(seed); n += 1
        for si in range(720):
            d, h = divmod(si, 24); o0, o1 = g.observe(0), g.observe(1)
            A0 = a.agent(o0) if seat == 0 else b.agent(o0); A1 = b.agent(o1) if seat == 0 else a.agent(o1)
            for s, sidx, A in (('me', seat, A0 if seat == 0 else A1), ('op', 1 - seat, A1 if seat == 0 else A0)):
                f = o0['farms'][sidx]; tiles = f['tiles']; units = [tuple(f['farmer'])] + [tuple(x) for x in (f.get('hands') or [])]
                for ui, ac in enumerate([A.get('farmer')] + list(A.get('hands') or [])):
                    if ac and ac[0] == 'HARVEST' and ui < len(units):
                        ux, uy = units[ui]; tt = tiles[uy][ux]
                        if isinstance(tt, dict) and tt.get('animal'): C[s]['hu_' + tt['animal']] += tt.get('yield_units', 0)
                if h == 22:
                    px = (o0.get('market') or {}).get('prices') or {}
                    for row in tiles:
                        for tt in row:
                            if isinstance(tt, dict) and tt.get('animal'):
                                sp = tt['animal']; C[s]['ad_' + sp] += 1
                                if not tt.get('fed_today'): C[s]['unfed_' + sp] += 1
                                if not tt.get('cared_today'): C[s]['uncared_' + sp] += 1
                                if tt.get('yield_units', 0) >= MAXH[sp]: C[s]['stall_' + sp] += 1
                                if d >= 16: C[s]['ad16_' + sp] += 1; C[s]['stall16_' + sp] += int(tt.get('yield_units', 0) >= MAXH[sp])
            g.step(A0, A1)
print('%s vs %s (%d 局) 每局均值 (我 | 对): 物种 畜日 未喂%% 未照料%% 封顶日%% (d16+ 封顶%%) 收获单位 单位/畜日' % (cand, opp, n))
for sp in ('COW', 'SHEEP', 'GOOSE'):
    r = []
    for s in ('me', 'op'):
        ad = C[s]['ad_' + sp]; r.append('%5.0f %4.0f%% %4.0f%% %4.0f%% (%4.0f%%) %6.1f %.2f' % (ad / n, 100 * C[s]['unfed_' + sp] / max(1, ad), 100 * C[s]['uncared_' + sp] / max(1, ad), 100 * C[s]['stall_' + sp] / max(1, ad), 100 * C[s]['stall16_' + sp] / max(1, C[s]['ad16_' + sp]), C[s]['hu_' + sp] / n, C[s]['hu_' + sp] / max(1, ad)))
    print('  %-6s %s | %s' % (sp, r[0], r[1]))
