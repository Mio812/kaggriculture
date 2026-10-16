# 本地开局逐日 d0-14: cand vs opp(反应式), 固定店, 两席 × nseeds; 每日: 钱h23 雇工 畜格 瓜/莓/麦格 种莓 空转 断流h  (我 | 对)
import sys, os, collections
sys.path.insert(0, '/home/mio/kaggriculture/tools'); import grand_arena as GA, kagsim
kagsim.set_fixed_shops(True)
cand = sys.argv[1] if len(sys.argv) > 1 else 'vN12r.py'; opp = sys.argv[2] if len(sys.argv) > 2 else 'v48_agent.py'; nseeds = int(sys.argv[3]) if len(sys.argv) > 3 else 2
P = {s: collections.Counter() for s in ('me', 'op')}; n = 0
for k in range(nseeds):
    seed = 1510000 + 10000 * k
    for seat in (0, 1):
        a = GA.load_agent(os.path.join(GA.DEV, cand), 'a'); b = GA.load_agent(os.path.join(GA.DEV, opp), 'b'); g = kagsim.Game(seed); n += 1
        for si in range(15 * 24):
            d, h = divmod(si, 24); o0, o1 = g.observe(0), g.observe(1)
            A0 = a.agent(o0) if seat == 0 else b.agent(o0); A1 = b.agent(o1) if seat == 0 else a.agent(o1)
            for s, sidx, A in (('me', seat, A0 if seat == 0 else A1), ('op', 1 - seat, A1 if seat == 0 else A0)):
                f = o0['farms'][sidx]
                if float(f.get('money', 0)) < 50: P[s][('broke', d)] += 1
                for ac in [A.get('farmer')] + list(A.get('hands') or []):
                    if ac and ac[0] == 'PASS': P[s][('pass', d)] += 1
                    if ac and ac[0] == 'PLANT': P[s][('plant_' + str(ac[1])[:2], d)] += 1
                for mo in (A.get('market') or []):
                    if mo and len(mo) >= 3 and mo[0] == 'BUY_ANIMAL':
                        try: P[s][('buy_an', d)] += int(mo[2])
                        except Exception: pass
                if h == 23:
                    P[s][('money', d)] += float(f.get('money', 0)); P[s][('hands', d)] += len(f.get('hands') or [])
                    for row in f['tiles']:
                        for tt in row:
                            if isinstance(tt, dict):
                                if tt.get('animal'): P[s][('an', d)] += 1
                                elif tt.get('kind') == 'PLANT': P[s][('cr_' + str(tt.get('crop'))[:2], d)] += 1
            g.step(A0, A1)
print('%s vs %s (%d 局) 开局逐日 (我 | 对)' % (cand, opp, n))
DAYS = range(0, 15)


def line(label, key, fmt='%5.0f'):
    print('  %-6s ' % label + ' '.join(('d%02d ' + fmt + '|' + fmt) % (d, P['me'][(key, d)] / n, P['op'][(key, d)] / n) for d in DAYS))


line('钱h23', 'money'); line('断流h', 'broke', '%4.1f'); line('雇工', 'hands', '%4.1f'); line('空转', 'pass', '%4.0f'); line('买畜', 'buy_an', '%4.1f'); line('畜格', 'an', '%4.1f')
line('瓜格', 'cr_ME', '%4.1f'); line('莓格', 'cr_ST', '%4.1f'); line('麦格', 'cr_WH', '%4.1f'); line('种莓', 'plant_ST', '%4.1f'); line('种麦', 'plant_WH', '%4.1f')
