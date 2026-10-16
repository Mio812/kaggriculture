# 本地复现莓产出夜缺肥并分类: cand vs opp 固定店; 每天: 需肥株(今夜产出且未施) / h0 仓肥 / 当日卖肥 / 当日 FERTILIZE 次数 / 当日取肥次数 / 单位手上肥峰值 / 到夜仍缺
import sys, os, collections
sys.path.insert(0, '/home/mio/kaggriculture/tools'); import grand_arena as GA, kagsim
kagsim.set_fixed_shops(True)
cand = sys.argv[1] if len(sys.argv) > 1 else 'vN12q.py'; opp = sys.argv[2] if len(sys.argv) > 2 else 'vT_kenjo158.py'; nseeds = int(sys.argv[3]) if len(sys.argv) > 3 else 2
T = collections.defaultdict(collections.Counter); n = 0
for k in range(nseeds):
    seed = 1510000 + 10000 * k
    for seat in (0, 1):
        a = GA.load_agent(os.path.join(GA.DEV, cand), 'a'); b = GA.load_agent(os.path.join(GA.DEV, opp), 'b'); g = kagsim.Game(seed); n += 1
        day_st = {}
        for si in range(720):
            d, h = divmod(si, 24); o0, o1 = g.observe(0), g.observe(1)
            ob = o0 if seat == 0 else o1; f = ob['farms'][seat]; priv = ob.get('private') or {}
            A0 = a.agent(o0) if seat == 0 else b.agent(o0); A1 = b.agent(o1) if seat == 0 else a.agent(o1); A = A0 if seat == 0 else A1
            st = day_st.setdefault(d, collections.Counter())
            if h == 0:
                st['shed0'] = (priv.get('shed') or {}).get('FERTILIZER', 0)
                need = 0
                for row in f['tiles']:
                    for tt in row:
                        if isinstance(tt, dict) and tt.get('kind') == 'PLANT' and tt.get('crop') == 'STRAWBERRY' and (d - tt.get('planted_day', d)) in (9, 11, 13, 15) and tt.get('fertilized_until_day', -1) < d: need += 1
                st['need0'] = need
            for mo in (A.get('market') or []):
                if mo and len(mo) >= 3 and mo[0] == 'SELL' and mo[1] == 'FERTILIZER': st['sold'] += min(int(mo[2]), 60)
            for ac in [A.get('farmer')] + list(A.get('hands') or []):
                if ac and ac[0] == 'FERTILIZE': st['fert_acts'] += 1
                if ac and ac[0] == 'PICKUP' and ac[1] == 'FERTILIZER': st['pickups'] += 1
            st['carry_max'] = max(st['carry_max'], sum((iv or {}).get('FERTILIZER', 0) for iv in (priv.get('inventories') or [])))
            if h == 22:
                miss = 0
                for row in f['tiles']:
                    for tt in row:
                        if isinstance(tt, dict) and tt.get('kind') == 'PLANT' and tt.get('crop') == 'STRAWBERRY' and (d - tt.get('planted_day', d)) in (9, 11, 13, 15) and tt.get('fertilized_until_day', -1) < d: miss += 1
                st['miss22'] = miss
            g.step(A0, A1)
        for d, st in day_st.items():
            b_ = 'd%02d' % (d // 6 * 6)
            for kk in ('need0', 'shed0', 'sold', 'fert_acts', 'pickups', 'carry_max', 'miss22'): T[b_][kk] += st[kk]
            T[b_]['days'] += 1
            if st['need0'] > 0:
                T[b_]['need_days'] += 1
                if st['miss22'] > 0:
                    T[b_]['miss_days'] += 1
                    if st['shed0'] >= st['need0']: T[b_]['miss_stock_ok'] += 1
                    if st['fert_acts'] == 0: T[b_]['miss_no_act'] += 1
                    if st['sold'] > 0 and st['shed0'] < st['need0'] + st['sold']: T[b_]['miss_sold_first'] += 1
print('%s vs %s (%d 局) 按 6 天段: 需肥株/日 | 到夜仍缺/日 | 缺率 | 缺日里: h0 仓肥够 / 当日零施肥动作 / 当日卖肥挤占 | 日施肥动作 | 日取肥 | 手上肥峰值 | h0 仓肥 | 日卖肥' % (cand, opp, n))
for b_ in ('d06', 'd12', 'd18', 'd24'):
    c = T[b_]; days = max(1, c['days']); md = max(1, c['miss_days'])
    print('  %s 需 %4.1f 缺 %4.1f (%3.0f%%) | 够 %3.0f%% 零动作 %3.0f%% 先卖 %3.0f%% | 施 %4.1f 取 %4.1f 手峰 %4.1f 仓 %5.1f 卖 %4.1f' % (b_, c['need0'] / days, c['miss22'] / days, 100 * c['miss22'] / max(1, c['need0']), 100 * c['miss_stock_ok'] / md, 100 * c['miss_no_act'] / md, 100 * c['miss_sold_first'] / md, c['fert_acts'] / days, c['pickups'] / days, c['carry_max'] / days, c['shed0'] / days, c['sold'] / days))
