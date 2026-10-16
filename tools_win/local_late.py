# 本地晚期时间线: cand vs opp, 固定店, d20-29 每日: 空格 麦格 种麦 收麦 浇 麦种子 仓麦 日钱增(我 || 对)
import sys, os, statistics as st, collections
sys.path.insert(0, '/home/mio/kaggriculture/tools'); import grand_arena as GA, kagsim
kagsim.set_fixed_shops(True)
cands = sys.argv[1].split(','); opp = sys.argv[2] if len(sys.argv) > 2 else 'vT_kenjo158.py'; nseeds = int(sys.argv[3]) if len(sys.argv) > 3 else 4
for cand in cands:
    T = collections.defaultdict(collections.Counter); n = 0
    for k in range(nseeds):
        seed = 1510000 + 10000 * k
        for seat in (0, 1):
            a = GA.load_agent(os.path.join(GA.DEV, cand), 'a'); b = GA.load_agent(os.path.join(GA.DEV, opp), 'b'); g = kagsim.Game(seed); n += 1
            for si in range(720):
                d, h = divmod(si, 24); o0, o1 = g.observe(0), g.observe(1)
                A0 = a.agent(o0) if seat == 0 else b.agent(o0); A1 = b.agent(o1) if seat == 0 else a.agent(o1)
                if d >= 20:
                    for s, ob, A in (('me', o0 if seat == 0 else o1, A0 if seat == 0 else A1), ('op', o1 if seat == 0 else o0, A1 if seat == 0 else A0)):
                        f = ob['farms'][ob['player_id'] if 'player_id' in ob else (seat if s == 'me' else 1 - seat)]
                        units = [tuple(f['farmer'])] + [tuple(x) for x in (f.get('hands') or [])]
                        for ui, ac in enumerate([A.get('farmer')] + list(A.get('hands') or [])):
                            if not ac: continue
                            if ac[0] == 'PLANT' and ac[1] == 'WHEAT': T[(d, s)]['P'] += 1
                            elif ac[0] == 'WATER': T[(d, s)]['W'] += 1
                            elif ac[0] == 'HARVEST' and ui < len(units):
                                ux, uy = units[ui]; tt = f['tiles'][uy][ux]
                                if isinstance(tt, dict) and tt.get('crop') == 'WHEAT': T[(d, s)]['HW'] += 1
                        if h == 12:
                            T[(d, s)]['empty'] += sum(1 for row in f['tiles'] for tt in row if tt is None)
                            T[(d, s)]['TW'] += sum(1 for row in f['tiles'] for tt in row if isinstance(tt, dict) and tt.get('crop') == 'WHEAT')
                            priv = ob.get('private') or {}; T[(d, s)]['seed'] += (priv.get('seeds') or {}).get('WHEAT', 0); T[(d, s)]['shedW'] += (priv.get('shed') or {}).get('WHEAT', 0)
                        m0 = f['money']
                        T[(d, s)]['m0'] = m0
                g.step(A0, A1)
                if d >= 20:
                    o = g.observe(0)
                    for s in ('me', 'op'):
                        sidx = seat if s == 'me' else 1 - seat
                        T[(d, s)]['dm'] += o['farms'][sidx]['money'] - T[(d, s)]['m0']
    print('== %s vs %s (%d 局) d20-29 每日均值: 空 | 麦格 | 种麦 | 收麦 | 浇 | 种子 | 仓麦 | 钱增   (我 || 对)' % (cand, opp, n))
    for d in range(20, 30):
        out = []
        for s in ('me', 'op'):
            c = T[(d, s)]; out.append('空%4.1f 麦%4.1f 种%4.1f 收%4.1f 浇%4.1f 子%4.1f 仓%4.1f 钱%+6.0f' % (c['empty'] / n, c['TW'] / n, c['P'] / n, c['HW'] / n, c['W'] / n, c['seed'] / n, c['shedW'] / n, c['dm'] / n))
        print('d%02d  %s || %s' % (d, out[0], out[1]))
