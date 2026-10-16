# 本地按物品收入切分: cand vs opp 固定店, 各 3 天窗: 卖出单位×当时价(估算收入) + 收割次数 + h12 在产格(我 || 对)
import sys, os, collections
sys.path.insert(0, '/home/mio/kaggriculture/tools'); import grand_arena as GA, kagsim
kagsim.set_fixed_shops(True)
cand = sys.argv[1]; opp = sys.argv[2] if len(sys.argv) > 2 else 'vT_kenjo158.py'; nseeds = int(sys.argv[3]) if len(sys.argv) > 3 else 4
WINS = [(9, 11), (12, 14), (15, 17), (18, 20), (21, 23), (24, 26), (27, 29)]
ITEMS = ['STRAWBERRY', 'MELON', 'WHEAT', 'MILK', 'WOOL', 'EGG']
T = collections.defaultdict(collections.Counter); n = 0
def win_of(d): return next((w for w in WINS if w[0] <= d <= w[1]), None)
for k in range(nseeds):
    seed = 1510000 + 10000 * k
    for seat in (0, 1):
        a = GA.load_agent(os.path.join(GA.DEV, cand), 'a'); b = GA.load_agent(os.path.join(GA.DEV, opp), 'b'); g = kagsim.Game(seed); n += 1
        for si in range(720):
            d, h = divmod(si, 24); w = win_of(d); o0, o1 = g.observe(0), g.observe(1)
            A0 = a.agent(o0) if seat == 0 else b.agent(o0); A1 = b.agent(o1) if seat == 0 else a.agent(o1)
            if w:
                px = (o0.get('market') or {}).get('prices') or {}
                for s, sidx, A in (('me', seat, A0 if seat == 0 else A1), ('op', 1 - seat, A1 if seat == 0 else A0)):
                    f = o0['farms'][sidx]; units = [tuple(f['farmer'])] + [tuple(x) for x in (f.get('hands') or [])]
                    for mo in (A.get('market') or []):
                        if mo and mo[0] == 'SELL':
                            try: q = int(mo[2])
                            except Exception: q = 0
                            T[(w, s)]['R_' + mo[1]] += q * float(px.get(mo[1], 0)); T[(w, s)]['U_' + mo[1]] += q
                    for ui, ac in enumerate([A.get('farmer')] + list(A.get('hands') or [])):
                        if ac and ac[0] == 'HARVEST' and ui < len(units):
                            ux, uy = units[ui]; tt = f['tiles'][uy][ux]
                            if isinstance(tt, dict): T[(w, s)]['H_' + str(tt.get('crop') or tt.get('animal'))] += 1
                    if h == 12:
                        for row in f['tiles']:
                            for tt in row:
                                if isinstance(tt, dict) and tt.get('kind') == 'PLANT': T[(w, s)]['T_' + tt['crop']] += 1
                        T[(w, s)]['days'] += 1
                    T[(w, s)]['_m0_' + str(sidx)] = f['money']
            g.step(A0, A1)
            if w:
                o = g.observe(0)
                for s, sidx in (('me', seat), ('op', 1 - seat)): T[(w, s)]['dm'] += o['farms'][sidx]['money'] - T[(w, s)]['_m0_' + str(sidx)]
print('%s vs %s (%d 局) 每窗每局均值: 钱增 | 各物品估算收入(卖单位) | 收割数 | 日均在产格' % (cand, opp, n))
for w in WINS:
    for s in ('me', 'op'):
        c = T[(w, s)]; dd = max(1, c['days'])
        rev = '  '.join('%s %5.0f(%3.0f)' % (it[:3], c['R_' + it] / n, c['U_' + it] / n) for it in ITEMS)
        har = ' '.join('H%s %3.0f' % (x[:2], c['H_' + x] / n) for x in ('STRAWBERRY', 'MELON', 'WHEAT', 'COW', 'SHEEP'))
        til = ' '.join('T%s %4.1f' % (x[:2], c['T_' + x] / n / dd) for x in ('STRAWBERRY', 'MELON', 'WHEAT'))
        print('d%02d-%02d %s 钱%+6.0f | %s | %s | %s' % (w[0], w[1], s, c['dm'] / n, rev, har, til))
