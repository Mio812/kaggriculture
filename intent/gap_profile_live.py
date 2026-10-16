# -*- coding: utf-8 -*-
# 「我们具体在哪方面差得离谱」——对 21 个干净对手逐维度拆,不看单局印象。
# 对手是录带(固定动作序列),但它的动作是真人打出来的,动作画像有效。
import os, sys, json, glob, math, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
DEV = '/home/mio/kaggriculture/dev'
AN = '/mnt/d/kaggle/data/analysis'
MOVES = ('NORTH', 'SOUTH', 'EAST', 'WEST')
PROD = ('WATER', 'HARVEST', 'PLANT', 'FEED', 'CARE', 'COLLECT_FERTILIZER',
        'FERTILIZE', 'DIG', 'BUILD_COOP', 'BUILD_PASTURE', 'PLACE', 'PICKUP', 'DROP')


def _w(args):
    path, tp, seat, OPP = args
    sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
    import kagsim, grand_arena as GA
    os.environ['TAPE_FILE'] = tp
    a = GA.load_agent(path, 'c')
    b = GA.load_agent(OPP, 'o')
    g = kagsim.Game(int(json.load(open(tp))['seed']))
    C = [collections.Counter(), collections.Counter()]   # 0 = 我方, 1 = 对手
    trips = [[], []]; cur = [0, 0]
    board = {}
    for step in range(719):
        o0, o1 = g.observe(0), g.observe(1)
        mine = a.agent(o0 if seat == 0 else o1)
        theirs = b.agent(o1 if seat == 0 else o0)
        for who, act in ((0, mine), (1, theirs)):
            for op in [act.get('farmer')] + list(act.get('hands') or []):
                if not op: continue
                C[who][op[0]] += 1
                if op[0] in MOVES:
                    cur[who] += 1
                else:
                    if cur[who]: trips[who].append(cur[who]); cur[who] = 0
            for mo in (act.get('market') or []):
                if not mo: continue
                C[who]['MKT_' + mo[0]] += 1
                if mo[0] == 'SELL' and len(mo) > 2 and isinstance(mo[1], str):
                    C[who]['sellord_' + mo[1]] += 1
        if step in (15 * 24 + 23, 25 * 24 + 23):
            for who in (0, 1):
                idx = (seat if who == 0 else 1 - seat)
                f = (o0 if seat == 0 else o1)['farms'][idx]
                cnt = collections.Counter()
                for row in f['tiles']:
                    for t in (row if isinstance(row, list) else [row]):
                        if t is None: cnt['EMPTY'] += 1
                        elif isinstance(t, str): cnt['LOCKED'] += 1
                        elif isinstance(t, dict):
                            if t.get('animal'): cnt['ANIMAL'] += 1
                            elif t.get('kind') == 'PLANT': cnt['PLANT'] += 1
                            elif t.get('kind') == 'WEED': cnt['WEED'] += 1
                            else: cnt['STRUCT'] += 1
                board[(step // 24, who)] = dict(cnt)
        if seat == 0: g.step(mine, theirs)
        else: g.step(theirs, mine)
    f = g.observe(0)['farms']
    me, op = (f[0]['money'], f[1]['money']) if seat == 0 else (f[1]['money'], f[0]['money'])
    return me, op, [dict(C[0]), dict(C[1])], [trips[0], trips[1]], board


if __name__ == '__main__':
    from multiprocessing import Pool
    used = set(os.path.basename(f) for f in glob.glob(AN + '/ladder_opp_tapes_ourband/*.json'))
    used |= set(os.path.basename(f) for f in glob.glob(AN + '/ladder_opp_tapes_new/*.json')
                if '765581' not in os.path.basename(f))
    NAME = {}
    clean = []
    for d in sorted(glob.glob(AN + '/ladder_opp_tapes*')):
        for f in sorted(glob.glob(d + '/*.json')):
            bn = os.path.basename(f)
            NAME[bn] = json.load(open(f)).get('name')
            if bn not in used and NAME[bn] != 'keiz':
                clean.append(f)
    G = [(f, s) for f in clean for s in (0, 1)]
    print('干净对手池: %d 条录带 x 双席 = %d 局(keiz 已剔除)' % (len(clean), len(G)), flush=True)
    OPPF = DEV + '/' + os.environ.get('OPP', 'tape_agent.py')
    print('对手 =', OPPF, flush=True)
    res = Pool(12).map(_w, [(DEV + '/vN22c.py', f, s, OPPF) for f, s in G])

    agg = [collections.Counter(), collections.Counter()]
    tr = [[], []]
    bd = collections.defaultdict(collections.Counter)
    wins = 0
    for (f, s), (me, op, C, T, B) in zip(G, res):
        if me > op: wins += 1
        for w in (0, 1):
            agg[w].update(C[w]); tr[w] += T[w]
            for (d, ww), c in B.items():
                if ww == w:
                    bd[(d, w)].update(c)
    n = float(len(G))
    print('胜 %d/%d = %.1f%%' % (wins, len(G), 100.0 * wins / len(G)))
    print()
    print('=' * 96)
    print('一、劳动预算怎么花的(每局均值)')
    print('=' * 96)
    mv = [sum(agg[w][m] for m in MOVES) / n for w in (0, 1)]
    pr = [sum(agg[w][p] for p in PROD) / n for w in (0, 1)]
    ps = [agg[w]['PASS'] / n for w in (0, 1)]
    print('%-22s %10s %10s %10s' % ('', '我方', '对手', '差(我−他)'))
    print('%-22s %10.0f %10.0f %+10.0f' % ('移动', mv[0], mv[1], mv[0] - mv[1]))
    print('%-22s %10.0f %10.0f %+10.0f' % ('生产性动作', pr[0], pr[1], pr[0] - pr[1]))
    print('%-22s %10.0f %10.0f %+10.0f' % ('PASS(空转)', ps[0], ps[1], ps[0] - ps[1]))
    print('%-22s %10.0f %10.0f %+10.0f' % ('合计动作', mv[0] + pr[0] + ps[0], mv[1] + pr[1] + ps[1],
                                           (mv[0] + pr[0] + ps[0]) - (mv[1] + pr[1] + ps[1])))
    print('%-22s %10.2f %10.2f %+10.2f' % ('移动/生产', mv[0] / max(1, pr[0]), mv[1] / max(1, pr[1]),
                                           mv[0] / max(1, pr[0]) - mv[1] / max(1, pr[1])))
    for w, t in enumerate(tr):
        t2 = sorted(t)
        print('  %s 行程 %5.0f 次/局, 每程 %.2f 步 (中位 %d)' %
              ('我方' if w == 0 else '对手', len(t) / n, sum(t) / float(len(t)), t2[len(t2) // 2]))
    print()
    print('=' * 96)
    print('二、逐动作(每局均值,按差距排序)')
    print('=' * 96)
    keys = set(list(agg[0]) + list(agg[1]))
    rows = []
    for k in keys:
        if k.startswith('sellord_'): continue
        x, y = agg[0][k] / n, agg[1][k] / n
        if max(x, y) < 3: continue
        rows.append((k, x, y, x - y, (x - y) / max(1e-9, y)))
    print('%-24s %10s %10s %10s %9s' % ('动作', '我方', '对手', '差', '相对'))
    for k, x, y, d, r in sorted(rows, key=lambda r: r[3]):
        print('%-24s %10.0f %10.0f %+10.0f %+8.0f%%' % (k, x, y, d, 100 * r))
    print()
    print('=' * 96)
    print('三、卖单结构(下单次数/局)')
    print('=' * 96)
    print('%-14s %10s %10s %10s' % ('品类', '我方', '对手', '差'))
    for it in ('WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER'):
        x, y = agg[0]['sellord_' + it] / n, agg[1]['sellord_' + it] / n
        print('%-14s %10.1f %10.1f %+10.1f' % (it, x, y, x - y))
    print()
    print('=' * 96)
    print('四、地块占用(d15 / d25,格数)')
    print('=' * 96)
    for d in (15, 25):
        for w in (0, 1):
            c = bd[(d, w)]
            tot = sum(c.values()) / n
            print('  d%-3d %s  作物 %5.1f  动物 %4.1f  空 %5.1f  杂草 %4.1f  锁 %4.1f  (共 %.0f)'
                  % (d, '我方' if w == 0 else '对手', c['PLANT'] / n, c['ANIMAL'] / n,
                     c['EMPTY'] / n, c['WEED'] / n, c['LOCKED'] / n, tot))
