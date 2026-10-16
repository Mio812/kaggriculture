# -*- coding: utf-8 -*-
# 公开方案强度循环赛 —— 回答 USER:「你不是找到比 r5 更强的公开方案了吗」。
# ⛔ 我此前只读了它们的架构, **从没量过强度**, 而且把 yhay81 两版的先后说反了
#    (six-day 09-02 是旧版, three-day 09-03 = 我们手上的 r5 才是后继)。这里补测。
# 参赛(全部本地可跑, 纯选择使用, 不修改):
#   vN22c        我方现役(天梯 1434.5)
#   vF1_r5.py    yhay81 three-day-shop-router 本地编译版(我方打包版天梯 2396)
#   tt_router.py thomastschinkel public-state-router(自称 74.5% 胜率, 09-05, 最新)
#   v48_agent.py 独立血统
import os, sys, json, math, itertools, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
DEV = '/home/mio/kaggriculture/dev'
AGENTS = ['vN22c.py', 'vF1_r5.py', 'tt_router.py', 'v48_agent.py']
SHORT = {'vN22c.py': 'vN22c', 'vF1_r5.py': 'r5', 'tt_router.py': 'tt_router', 'v48_agent.py': 'v48'}


def _w(args):
    fa, fb, seed = args
    sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
    import kagsim, grand_arena as GA
    PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
    a = GA.load_agent(DEV + '/' + fa, 'a'); b = GA.load_agent(DEV + '/' + fb, 'b')
    g = kagsim.Game(int(seed))
    ea = eb = 0
    for _ in range(719):
        o0, o1 = g.observe(0), g.observe(1)
        try: x = a.agent(o0)
        except Exception: ea += 1; x = dict(PASS)
        try: y = b.agent(o1)
        except Exception: eb += 1; y = dict(PASS)
        g.step(x, y)
    f = g.observe(0)['farms']
    return fa, fb, f[0]['money'] - f[1]['money'], ea + eb


if __name__ == '__main__':
    from multiprocessing import Pool
    NS = int(sys.argv[1]) if len(sys.argv) > 1 else 12
    SEEDS = [1000003 + 7919 * (i + 300) for i in range(NS)]      # 全新种子块
    jobs = []
    for fa, fb in itertools.permutations(AGENTS, 2):             # 双向 = 双席
        jobs += [(fa, fb, s) for s in SEEDS]
    print('循环赛:%d 个 agent 两两双向 × %d 种子 = %d 局' % (len(AGENTS), NS, len(jobs)), flush=True)
    res = Pool(12).map(_w, jobs)
    W = collections.defaultdict(lambda: collections.defaultdict(list))
    err = collections.Counter()
    for fa, fb, d, e in res:
        W[fa][fb].append(d); err[fa] += e
    print()
    print('=' * 84)
    print('胜率矩阵(行 vs 列, 双向合并)')
    print('=' * 84)
    print('%-12s' % '' + ''.join('%12s' % SHORT[c] for c in AGENTS) + '%12s' % '总胜率')
    order = []
    for a in AGENTS:
        line = '%-12s' % SHORT[a]
        tw = tn = 0
        for b in AGENTS:
            if a == b:
                line += '%12s' % '—'; continue
            d = np.array(W[a][b], float)
            rev = np.array(W[b][a], float)
            w = int((d > 0).sum()) + int((rev < 0).sum())
            n = len(d) + len(rev)
            tw += w; tn += n
            line += '%11.0f%%' % (100.0 * w / n)
        line += '%11.0f%%' % (100.0 * tw / tn)
        order.append((100.0 * tw / tn, SHORT[a]))
        print(line)
    print()
    print('强度排序:' + '  >  '.join('%s %.0f%%' % (nm, r) for r, nm in sorted(order, reverse=True)))
    print('异常:' + ' '.join('%s %d' % (SHORT[k], v) for k, v in err.items() if v))
