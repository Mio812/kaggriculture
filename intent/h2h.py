# -*- coding: utf-8 -*-
# 全新的仪器: 让两个 agent 在【同一个市场里直接对打】。
# 今天所有结论都来自「各自打同一条录带」—— 那是两场独立的单人局, 双方从不互相反应。
# 而天梯是真的双人博弈: 我砸崩的品类会改变对手的决策, 反之亦然。
# 录带永远回答不了「两边都会调整时谁赢」。
import os, sys, json, time, math, itertools
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
DEV = '/home/mio/kaggriculture/dev'

def _w(args):
    pa, pb, seed = args
    sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
    import kagsim, grand_arena as GA
    a = GA.load_agent(DEV + '/' + pa, 'a'); b = GA.load_agent(DEV + '/' + pb, 'b')
    g = kagsim.Game(int(seed))
    ea = eb = 0
    for _ in range(719):
        o0, o1 = g.observe(0), g.observe(1)
        try: x = a.agent(o0)
        except Exception: ea += 1; x = {'farmer': ['PASS'], 'hands': [], 'market': []}
        try: y = b.agent(o1)
        except Exception: eb += 1; y = {'farmer': ['PASS'], 'hands': [], 'market': []}
        g.step(x, y)
    f = g.observe(0)['farms']
    return (f[0]['money'], f[1]['money'], ea + eb)

if __name__ == '__main__':
    from multiprocessing import Pool
    SEEDS = [1000003 + 7919 * i for i in range(40)]        # 40 个种子, 全部 < 2510000(留出块外)
    PAIRS = [('vN22a.py', 'vN22c.py'), ('vN22c.py', 'vN22a.py')]
    P = Pool(12)
    print('直接对打: 每对 %d 个种子 x 双向 = %d 局' % (len(SEEDS), 2 * len(SEEDS)))
    tot = {'vN22a.py': 0, 'vN22c.py': 0}
    diffs = []
    for pa, pb in PAIRS:
        r = P.map(_w, [(pa, pb, s) for s in SEEDS])
        m0 = np.array([x[0] for x in r], float); m1 = np.array([x[1] for x in r], float)
        e = sum(x[2] for x in r)
        w0 = int((m0 > m1).sum())
        print('  席位0=%-9s 席位1=%-9s : 席位0 胜 %2d/%d   钱 %8.0f vs %8.0f   异常 %d'
              % (pa[:-3], pb[:-3], w0, len(SEEDS), m0.mean(), m1.mean(), e))
        tot[pa] += w0; tot[pb] += len(SEEDS) - w0
        diffs += list(m0 - m1) if pa == 'vN22c.py' else list(m1 - m0)
    n = 2 * len(SEEDS)
    d = np.array(diffs)
    print()
    print('=' * 78)
    print('  vN22c 总胜 %d/%d = %.1f%%   (vN22a %d)' % (tot['vN22c.py'], n, 100. * tot['vN22c.py'] / n, tot['vN22a.py']))
    print('  vN22c − vN22a 钱差 %+.0f ± %.0f (%.2fσ)' % (d.mean(), d.std(ddof=1) / math.sqrt(n),
                                                       abs(d.mean()) / (d.std(ddof=1) / math.sqrt(n))))
    print('=' * 78)
    print('  对照: 打录带时 vN22c 60.3%% vs vN22a 41.2%% (+19.1pp)')
    print('  若直接对打的差距明显更小 => 录带尺子高估了 vN22c(它擅长的是「对手不会反应」)')
