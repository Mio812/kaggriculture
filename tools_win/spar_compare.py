# 陪练同城对照: 同一座固定店城, 我方(cand) vs 陪练(partner) 对局, 逐日并排双方 钱/畜群/雇工/作物地/累计卖出; 报「差距打开的那一天」两边在做什么
# 用法: python spar_compare.py cand.py partner1.py,partner2.py [nseeds=8]
import sys, os, collections
sys.path.insert(0, '/home/mio/kaggriculture/tools'); import grand_arena as GA, kagsim
cand = sys.argv[1]; partners = sys.argv[2].split(','); N = int(sys.argv[3]) if len(sys.argv) > 3 else 8
kagsim.set_fixed_shops(True)
DAYS = (3, 5, 7, 9, 12, 15, 18, 21, 24, 27, 29)
def snap(farm):
    c = collections.Counter(); crops = collections.Counter(); free = 0
    for row in farm['tiles']:
        for t in row:
            if t is None: free += 1
            elif isinstance(t, dict):
                if t.get('animal'): c[t['animal'][0]] += 1
                elif t.get('kind') == 'PLANT': crops[t.get('crop', '?')[0]] += 1
                elif t.get('kind') == 'WEED': crops['x'] += 1
    return dict(c), dict(crops), free, len(farm.get('hands') or [])
for partner in partners:
    agg = {d: collections.defaultdict(float) for d in DAYS}; sold = {0: collections.Counter(), 1: collections.Counter()}; rev = {0: collections.Counter(), 1: collections.Counter()}; bought = {0: collections.Counter(), 1: collections.Counter()}; acts = {0: collections.Counter(), 1: collections.Counter()}; n = 0
    for k in range(N):
        seed = 1510000 + 10000 * k
        for seat in (0, 1):
            a = GA.load_agent(os.path.join(GA.DEV, cand), 'a'); b = GA.load_agent(os.path.join(GA.DEV, partner), 'b'); g = kagsim.Game(seed)
            for si in range(719):
                o0, o1 = g.observe(0), g.observe(1); om, oo = (o0, o1) if seat == 0 else (o1, o0)
                A = a.agent(om); B = b.agent(oo); px = (om.get('market') or {}).get('prices') or {}
                for who, act in ((0, A), (1, B)):
                    for od in (act.get('market') or []):
                        kk = str(od[0]).upper()
                        if kk == 'SELL': sold[who][od[1]] += int(od[2]); rev[who][od[1]] += float(px.get(od[1], 0)) * int(od[2])
                        elif kk in ('BUY_PRODUCT', 'BUY_SEED'): bought[who][od[1]] += int(od[2])
                    for u in [act.get('farmer')] + list(act.get('hands') or []):
                        if u: acts[who][str(u[0]).upper()[:5]] += 1
                if si % 24 == 12 and si // 24 in DAYS:
                    d = si // 24; fm, fo = om['farms'][seat], om['farms'][1 - seat]
                    for who, f in ((0, fm), (1, fo)):
                        an, cr, free, hands = snap(f)
                        agg[d]['money%d' % who] += f['money']; agg[d]['hands%d' % who] += hands; agg[d]['free%d' % who] += free
                        for sp in 'CSG': agg[d]['%s%d' % (sp, who)] += an.get(sp, 0)
                        for cp in 'WSMTx': agg[d]['%s%d' % (cp.lower() if cp != 'x' else 'x', who)] += cr.get(cp, 0)
                g.step(A if seat == 0 else B, B if seat == 0 else A)
            n += 1
    print('==== %s vs %s (%d 局, 固定店, 双席) ====' % (cand, partner, n))
    print('day | 钱 我|对 (差) | 牛/羊/鹅 我 | 对 | 雇工 我|对 | 地 麦/莓/瓜/番/草/空 我 | 对')
    for d in DAYS:
        A_ = agg[d]; f = lambda k: A_[k] / n
        print('d%2d | %6.0f|%6.0f (%+6.0f) | %4.1f/%4.1f/%3.1f | %4.1f/%4.1f/%3.1f | %4.1f|%4.1f | %4.1f/%4.1f/%4.1f/%3.1f/%3.1f/%4.1f | %4.1f/%4.1f/%4.1f/%3.1f/%3.1f/%4.1f' % (
            d, f('money0'), f('money1'), f('money0') - f('money1'), f('C0'), f('S0'), f('G0'), f('C1'), f('S1'), f('G1'), f('hands0'), f('hands1'),
            f('w0'), f('s0'), f('m0'), f('t0'), f('x0'), f('free0'), f('w1'), f('s1'), f('m1'), f('t1'), f('x1'), f('free1')))
    for who, lab in ((0, '我'), (1, '对')):
        print('累计卖出/局 %s:' % lab, {k: round(v / n) for k, v in sorted(sold[who].items())})
        print('  收入/局 %s:' % lab, {k: round(v / n) for k, v in sorted(rev[who].items())}, '合计 %.0f' % (sum(rev[who].values()) / n))
        print('  均价 %s:' % lab, {k: round(rev[who][k] / max(1, sold[who][k])) for k in sorted(sold[who])})
        print('  买入/局 %s:' % lab, {k: round(v / n) for k, v in sorted(bought[who].items())})
        print('  动作/局 %s:' % lab, {k: round(v / n) for k, v in sorted(acts[who].items())})
