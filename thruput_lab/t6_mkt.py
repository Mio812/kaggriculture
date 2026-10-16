# T6: 市场单的「件数」口径 + 小麦报价轨迹 + 卖单粒度.
import os, sys, collections
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA
DEV = '/home/mio/kaggriculture/dev'
PASSACT = {'farmer': ['PASS'], 'hands': [], 'market': []}
ARMS = [('vN22a', 'vN22a.py'), ('v48', 'v48_agent.py'), ('pk58', 'v_pk58.py'), ('ik', 'v_ik.py'), ('r5s4', 'v_r5s4pkg.py')]
SEEDS = [1500000, 1500037, 1500074, 1500111]

def run(fname, seed):
    a = GA.load_agent(os.path.join(DEV, fname), 'c')
    g = kagsim.Game(seed)
    q = collections.Counter(); nord = collections.Counter(); sq = []
    px = {}
    for t in range(719):
        o = g.observe(0)
        if t % 24 == 12: px[t // 24] = o['market']['prices']['WHEAT']
        act = a.agent(o)
        for mm in (act.get('market') or []):
            if not mm: continue
            k = mm[0]
            if k in ('SELL', 'BUY_PRODUCT', 'BUY_SEED', 'BUY_ANIMAL') and len(mm) >= 3:
                try: n = int(mm[2])
                except Exception: n = 0
                q['%s:%s' % (k, mm[1])] += n; nord['%s:%s' % (k, mm[1])] += 1
                if k == 'SELL': sq.append(n)
        g.step(act, PASSACT)
    return q, nord, sq, px

for lb, fn in ARMS:
    Q = collections.Counter(); N = collections.Counter(); S = []; PX = collections.defaultdict(list)
    for s in SEEDS:
        q, n, sq, px = run(fn, s); Q.update(q); N.update(n); S += sq
        for d, v in px.items(): PX[d].append(v)
    ns = len(SEEDS)
    print('== %s ==' % lb)
    print('  BUY_SEED 件:  ' + '  '.join('%s %.0f' % (k.split(':')[1][:5], v / ns) for k, v in sorted(Q.items()) if k.startswith('BUY_SEED')))
    print('  BUY_PRODUCT 件: ' + '  '.join('%s %.0f' % (k.split(':')[1][:5], v / ns) for k, v in sorted(Q.items()) if k.startswith('BUY_PRODUCT')))
    print('  BUY_ANIMAL 件:  ' + '  '.join('%s %.1f' % (k.split(':')[1][:5], v / ns) for k, v in sorted(Q.items()) if k.startswith('BUY_ANIMAL')))
    tsell = sum(v for k, v in Q.items() if k.startswith('SELL'))
    tord = sum(v for k, v in N.items() if k.startswith('SELL'))
    S2 = sorted(S)
    print('  SELL: %.0f 件 / %.0f 单 = %.1f 件每单 (中位 %.0f, p90 %.0f)' % (
        tsell / ns, tord / ns, tsell / max(1e-9, tord), S2[len(S2) // 2], S2[int(0.9 * len(S2))]))
    print('  SELL WHEAT 件 %.0f | 小麦正午价 d5 %.0f d10 %.0f d15 %.0f d20 %.0f d25 %.0f d29 %.0f' % (
        Q['SELL:WHEAT'] / ns, *[sum(PX[d]) / len(PX[d]) for d in (5, 10, 15, 20, 25, 29)]))
