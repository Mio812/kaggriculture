# 莓施肥窗口审计(本地 cand vs opp): 每株莓: 第一窗(龄 9-10)与第二窗(龄 13-14)是否施了肥; 缺窗时当天 h0 仓肥是否>0; 产出夜浇水缺失
import sys, os, collections
sys.path.insert(0, '/home/mio/kaggriculture/tools'); import grand_arena as GA, kagsim
kagsim.set_fixed_shops(True)
cand = sys.argv[1] if len(sys.argv) > 1 else 'vN12s.py'; opp = sys.argv[2] if len(sys.argv) > 2 else 'v48_agent.py'; nseeds = int(sys.argv[3]) if len(sys.argv) > 3 else 2
C = {s: collections.Counter() for s in ('me', 'op')}; n = 0
for k in range(nseeds):
    seed = 1510000 + 10000 * k
    for seat in (0, 1):
        a = GA.load_agent(os.path.join(GA.DEV, cand), 'a'); b = GA.load_agent(os.path.join(GA.DEV, opp), 'b'); g = kagsim.Game(seed); n += 1
        plants = {s: {} for s in ('me', 'op')}; shed0 = {s: {} for s in ('me', 'op')}
        for si in range(720):
            d, h = divmod(si, 24); o0, o1 = g.observe(0), g.observe(1)
            A0 = a.agent(o0) if seat == 0 else b.agent(o0); A1 = b.agent(o1) if seat == 0 else a.agent(o1)
            for s, sidx, ob in (('me', seat, o0 if seat == 0 else o1), ('op', 1 - seat, o1 if seat == 0 else o0)):
                f = ob['farms'][sidx]; priv = ob.get('private') or {}
                if h == 0: shed0[s][d] = (priv.get('shed') or {}).get('FERTILIZER', 0) + sum((iv or {}).get('FERTILIZER', 0) for iv in (priv.get('inventories') or []))
                if h == 22:
                    for y, row in enumerate(f['tiles']):
                        for x, tt in enumerate(row):
                            if isinstance(tt, dict) and tt.get('kind') == 'PLANT' and tt.get('crop') == 'STRAWBERRY':
                                key = (x, y, tt.get('planted_day')); st = plants[s].setdefault(key, {}); age = d - tt.get('planted_day', d)
                                fu = tt.get('fertilized_until_day', -1)
                                if age in (9, 10) and fu >= d: st['w1'] = True
                                if age in (13, 14) and fu >= d: st['w2'] = True
                                if age == 9: st['w1_stock'] = shed0[s].get(d, 0) + shed0[s].get(d + 1, 0)
                                if age == 13: st['w2_stock'] = shed0[s].get(d, 0) + shed0[s].get(d + 1, 0)
                                if age in (9, 11, 13, 15):
                                    st['pn'] = st.get('pn', 0) + 1
                                    if not tt.get('watered_today'): st['dry'] = st.get('dry', 0) + 1
                                st['maxage'] = age
            g.step(A0, A1)
        for s in ('me', 'op'):
            for key, st in plants[s].items():
                if st.get('maxage', 0) < 15: continue
                C[s]['plants'] += 1; C[s]['w1'] += int(st.get('w1', False)); C[s]['w2'] += int(st.get('w2', False))
                if not st.get('w1'): C[s]['w1_miss_stock'] += int(st.get('w1_stock', 0) > 0)
                if not st.get('w2'): C[s]['w2_miss_stock'] += int(st.get('w2_stock', 0) > 0)
                C[s]['pn'] += st.get('pn', 0); C[s]['dry'] += st.get('dry', 0)
print('%s vs %s (%d 局): 走完 15 龄的莓株 (我 | 对)' % (cand, opp, n))
for s in ('me', 'op'):
    c = C[s]; p = max(1, c['plants'])
    print('  %s 株 %.1f/局 | 第一窗(9-10)施肥 %.0f%% (缺窗时仓+手有肥 %.0f%%) | 第二窗(13-14)施肥 %.0f%% (缺窗有肥 %.0f%%) | 产出夜未浇 %.0f%%' % (s, c['plants'] / n, 100 * c['w1'] / p, 100 * c['w1_miss_stock'] / max(1, c['plants'] - c['w1']), 100 * c['w2'] / p, 100 * c['w2_miss_stock'] / max(1, c['plants'] - c['w2']), 100 * c['dry'] / max(1, c['pn'])))
