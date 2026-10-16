# -*- coding: utf-8 -*-
# 搜出来的路线 vs 【活体】agent —— 今天立的规矩:不许只在录带尺上验收。
#
# 风险点(必须自己盯住): 我们刚用一整天证明【录带尺的排序与天梯不一致】
#   (r5 天梯比 vN22c 高 1000 分, 录带池上量不出差别; 录带存活率随对手 rating 单调降)。
#   现在路线搜索的目标函数【正是录带池】⇒ 天然有"专攻冻结剧本"的风险。
#   本脚本换成会反应的活体对手复核:活体会针对我们的供给调整市场, 冻结录带不会。
#
# 对照组必须包含起点(vN22c 冻结路线)与活体 vN22c 本人, 否则读不出增量。
import os, sys, json, glob, time, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
DEV = '/home/mio/kaggriculture/dev'
OUT = '/mnt/d/kaggle/data/index/routes'

# 活体对手 + 它们的天梯真分
LIVE = [('vF1_r5.py', 2460.0), ('tt_pub.py', 1642.0), ('vN22c.py', 1368.5),
        ('vN22a.py', 1248.9), ('vN14a.py', 1133.6), ('vN12n.py', 1022.3)]


def _w(args):
    kind, payload, opp, seed, my_seat = args
    sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
    import kagsim, grand_arena as GA
    PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
    b = GA.load_agent(DEV + '/' + opp, 'o')
    a = None if kind == 'route' else GA.load_agent(DEV + '/' + payload, 'a')
    R = payload if kind == 'route' else None
    g = kagsim.Game(int(seed))
    for i in range(719):
        o0, o1 = g.observe(0), g.observe(1)
        if kind == 'route':
            A = R[i] if i < len(R) else PASS
        else:
            try:
                A = a.agent(o0 if my_seat == 0 else o1)
            except Exception:
                A = dict(PASS)
        try:
            B = b.agent(o1 if my_seat == 0 else o0)
        except Exception:
            B = dict(PASS)
        g.step(A, B) if my_seat == 0 else g.step(B, A)
    f = g.observe(0)['farms']
    return float(f[my_seat]['money'] - f[1 - my_seat]['money'])


if __name__ == '__main__':
    from multiprocessing import Pool
    N = int(os.environ.get('NSEED', '12'))
    SEEDS = [1000003 + 7919 * (i + 900) for i in range(N)]     # 新种子块, 全 < 2510000
    arms = []
    for f in (sys.argv[1:] or ['seed_route_vN22c.json', 'climb_A.json']):
        p = os.path.join(OUT, f)
        if os.path.exists(p):
            arms.append(('route', json.load(open(p)), f.replace('.json', '')))
    arms.append(('live', 'vN22c.py', '活体 vN22c'))

    print('路线 vs 活体:%d 种子 × 双席 = %d 局/对手;对手 %d 个' % (N, 2 * N, len(LIVE)))
    print('⚠️ 路线是【开环】的:对手会反应, 它不会。这是最严的一把尺。')
    print()
    P = Pool(12, maxtasksperchild=1)
    hdr = '%-22s' % '臂'
    for o, r in LIVE:
        hdr += ' %14s' % ('%s(%d)' % (o.replace('.py', '')[:8], r))
    hdr += ' %9s' % '总胜率'
    print(hdr); print('-' * len(hdr))
    res = {}
    for kind, payload, nm in arms:
        line = '%-22s' % nm[:22]
        tw = tn = 0
        for opp, _ in LIVE:
            jobs = [(kind, payload, opp, s, seat) for s in SEEDS for seat in (0, 1)]
            d = np.array(P.map(_w, jobs), float)
            w = int((d > 0).sum()); tw += w; tn += len(d)
            line += ' %8.1f%%(%2d)' % (100.0 * w / len(d), w)
        line += ' %8.1f%%' % (100.0 * tw / tn)
        res[nm] = (tw, tn)
        print(line, flush=True)
    P.close(); P.join()
    print()
    print('=' * 78)
    ks = list(res)
    if len(ks) >= 2:
        base = res[ks[0]]
        for k in ks[1:]:
            print('  %-22s vs %s : %+.1fpp' % (k, ks[0],
                  100.0 * (res[k][0] / res[k][1] - base[0] / base[1])))
    print('=' * 78)
    json.dump({k: list(v) for k, v in res.items()}, open(OUT + '/route_vs_live.json', 'w'))
