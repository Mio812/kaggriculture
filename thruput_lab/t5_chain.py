# T5: 同格连做(chaining)、畜栏几何、存货方式.  单位身份按当日下标(日界引擎清回 1 名).
import os, sys, json, collections
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA
DEV = '/home/mio/kaggriculture/dev'
SHED = [(4, 4), (5, 4), (4, 5), (5, 5)]
MOVES = {'NORTH', 'SOUTH', 'EAST', 'WEST'}
WORK = {'WATER', 'HARVEST', 'PLANT', 'FERTILIZE', 'FEED', 'CARE', 'COLLECT_FERTILIZER', 'DIG',
        'BUILD_COOP', 'BUILD_PASTURE', 'PLACE', 'PICKUP', 'DROP'}
ANIMAL_OPS = ('FEED', 'CARE', 'COLLECT_FERTILIZER', 'HARVEST')
PASSACT = {'farmer': ['PASS'], 'hands': [], 'market': []}
ARMS = [('vN22a', 'vN22a.py'), ('v48', 'v48_agent.py'), ('pk58', 'v_pk58.py'), ('ik', 'v_ik.py'), ('r5s4', 'v_r5s4pkg.py')]
SEEDS = [1500000, 1500037, 1500074, 1500111]

def run(fname, seed):
    a = GA.load_agent(os.path.join(DEV, fname), 'c')
    g = kagsim.Game(seed)
    c = collections.Counter()
    runs = collections.Counter()          # 同格连做的长度分布
    hist = {}                             # ui -> [(tile, kind), ...] 当日
    pen_d = collections.Counter()         # 畜栏(有动物)到仓十字的曼哈顿距离分布
    seen_pen = set()
    place_sell = [0, 0]
    for t in range(719):
        d, h = t // 24, t % 24
        o = g.observe(0); me = o['farms'][0]; tiles = me['tiles']
        pos = [tuple(me['farmer'])] + [tuple(x) for x in me['hands']]
        for y in range(10):
            for x in range(10):
                tl = tiles[y][x]
                if isinstance(tl, dict) and tl.get('animal') and (x, y) not in seen_pen:
                    seen_pen.add((x, y)); pen_d[min(abs(x - sx) + abs(y - sy) for sx, sy in SHED)] += 1
        act = a.agent(o)
        ops = [act.get('farmer')] + list(act.get('hands') or [])
        mk = act.get('market') or []
        sell_items = {m[1] for m in mk if m and m[0] == 'SELL' and len(m) > 1}
        if h == 0: hist = {}
        for ui, u in enumerate(ops):
            if not u: continue
            k = u[0]
            p = pos[ui] if ui < len(pos) else None
            if k in MOVES or k == 'PASS':
                seq = hist.pop(ui, None)
                if seq: runs[len(seq)] += 1
                continue
            if k in WORK:
                c['work'] += 1
                if k == 'PLACE' and len(u) > 1 and u[1] in sell_items: place_sell[0] += 1
                if k == 'PLACE' and len(u) > 1: place_sell[1] += 1
                seq = hist.get(ui)
                if seq and seq[-1][0] == p:
                    seq.append((p, k))
                else:
                    if seq: runs[len(seq)] += 1
                    hist[ui] = [(p, k)]
        # 结算当日最后
        if h == 23:
            for ui, seq in hist.items(): runs[len(seq)] += 1
            hist = {}
        g.step(act, PASSACT)
    for ui, seq in hist.items(): runs[len(seq)] += 1
    return c, runs, pen_d, place_sell

def chains(fname, seed):
    """第二遍: 只看同一单位在同一格上的连续动作序列, 数三种原子."""
    a = GA.load_agent(os.path.join(DEV, fname), 'c')
    g = kagsim.Game(seed)
    seq = collections.defaultdict(list)   # ui -> [(tile,kind)]
    n = collections.Counter()
    for t in range(719):
        h = t % 24
        o = g.observe(0); me = o['farms'][0]
        pos = [tuple(me['farmer'])] + [tuple(x) for x in me['hands']]
        act = a.agent(o)
        ops = [act.get('farmer')] + list(act.get('hands') or [])
        if h == 0: seq = collections.defaultdict(list)
        for ui, u in enumerate(ops):
            if not u: continue
            k = u[0]; p = pos[ui] if ui < len(pos) else None
            if k in MOVES or k == 'PASS':
                seq[ui] = []; continue
            s = seq[ui]
            if s and s[-1][0] != p: s = []
            s.append((p, k)); seq[ui] = s
            ks = [x[1] for x in s]
            if k == 'PLANT':
                n['PLANT'] += 1
                if len(ks) >= 2 and ks[-2] == 'HARVEST': n['HARVEST>PLANT'] += 1
            if k == 'WATER' and len(ks) >= 2 and ks[-2] == 'PLANT':
                n['PLANT>WATER'] += 1
                if len(ks) >= 3 and ks[-3] == 'HARVEST': n['HARVEST>PLANT>WATER'] += 1
            if k == 'CARE':
                n['CARE'] += 1
                if len(ks) >= 2 and ks[-2] == 'FEED': n['FEED>CARE'] += 1
            if k == 'COLLECT_FERTILIZER':
                n['COLL'] += 1
                if len(ks) >= 2 and ks[-2] in ('CARE', 'FEED'): n['CARE>COLL'] += 1
                if len(ks) >= 3 and ks[-3] == 'FEED' and ks[-2] == 'CARE': n['FEED>CARE>COLL'] += 1
            if k == 'WATER' and len(ks) >= 2 and ks[-2] == 'FERTILIZE': n['FERT>WATER'] += 1
            if k == 'FERTILIZE': n['FERTILIZE'] += 1
        g.step(act, PASSACT)
    return n

print('== 同格连做长度分布 (一次落脚做了几件事) ==')
print('%-7s %7s %7s %7s %7s %7s %7s %9s' % ('', 'len1', 'len2', 'len3', 'len4', 'len5+', '总落脚', '均件/落脚'))
PD = {}
for lb, fn in ARMS:
    R = collections.Counter(); P = collections.Counter(); PS = [0, 0]
    for s in SEEDS:
        _, r, pd, ps = run(fn, s)
        R.update(r); P.update(pd); PS[0] += ps[0]; PS[1] += ps[1]
    nseeds = len(SEEDS)
    tot = sum(R.values()) / nseeds
    work = sum(k * v for k, v in R.items()) / nseeds
    print('%-7s %7.0f %7.0f %7.0f %7.0f %7.0f %7.0f %9.2f' % (
        lb, R[1] / nseeds, R[2] / nseeds, R[3] / nseeds, R[4] / nseeds,
        sum(v for k, v in R.items() if k >= 5) / nseeds, tot, work / max(1e-9, tot)))
    PD[lb] = (P, PS, nseeds)

print()
print('== 畜栏(曾放过动物的格)到仓十字的距离 ==')
print('%-7s %6s %6s %6s %6s %6s %6s %8s' % ('', 'd=0', 'd=1', 'd=2', 'd=3', 'd=4', 'd>=5', '均距'))
for lb, _ in ARMS:
    P, PS, n = PD[lb]
    tot = sum(P.values()) / n
    mean = sum(k * v for k, v in P.items()) / max(1e-9, sum(P.values()))
    print('%-7s %6.1f %6.1f %6.1f %6.1f %6.1f %6.1f %8.2f  (共 %.1f 个畜栏)' % (
        lb, P[0] / n, P[1] / n, P[2] / n, P[3] / n, P[4] / n,
        sum(v for k, v in P.items() if k >= 5) / n, mean, tot))
print()
print('== PLACE 当步同时挂 SELL 同物 ==')
for lb, _ in ARMS:
    P, PS, n = PD[lb]
    print('  %-7s PLACE %.1f 次/局, 其中同步 SELL 同物 %.1f (%.0f%%)' % (
        lb, PS[1] / n, PS[0] / n, 100.0 * PS[0] / max(1e-9, PS[1])))

print()
print('== 同格原子链 ==')
print('%-7s %8s %8s %8s %8s %8s %8s %8s %8s %8s' % (
    '', 'PLANT', 'H>P', 'P>W', 'H>P>W', 'CARE', 'F>C', 'COLL', 'F>C>COLL', 'FERT>W'))
for lb, fn in ARMS:
    N = collections.Counter()
    for s in SEEDS: N.update(chains(fn, s))
    n = len(SEEDS)
    print('%-7s %8.0f %8.0f %8.0f %8.0f %8.0f %8.0f %8.0f %8.0f %8.0f' % (
        lb, N['PLANT'] / n, N['HARVEST>PLANT'] / n, N['PLANT>WATER'] / n, N['HARVEST>PLANT>WATER'] / n,
        N['CARE'] / n, N['FEED>CARE'] / n, N['COLL'] / n, N['FEED>CARE>COLL'] / n, N['FERT>WATER'] / n))
    print('        H>P 占播种 %.0f%% | P>W 占播种 %.0f%% | F>C 占 CARE %.0f%% | F>C>COLL 占 COLL %.0f%% | FERT>W 占施肥 %.0f%%' % (
        100.0 * N['HARVEST>PLANT'] / max(1e-9, N['PLANT']), 100.0 * N['PLANT>WATER'] / max(1e-9, N['PLANT']),
        100.0 * N['FEED>CARE'] / max(1e-9, N['CARE']), 100.0 * N['FEED>CARE>COLL'] / max(1e-9, N['COLL']),
        100.0 * N['FERT>WATER'] / max(1e-9, N['FERTILIZE'])))
