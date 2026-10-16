# -*- coding: utf-8 -*-
# vR2 冒烟 + M2 闸
#   ① 单机(对 PASS):跑完 719 步、异常数、终局钱、盘面摘要、单侧耗时(G1: < 0.05 s)
#   ② 活体:vs vN12n(1022)/ vN22a(1249)/ vN22c(1368),N 种子 × 双席
import os, sys, json, time, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
DEV = '/home/mio/kaggriculture/dev'
VR2 = '/mnt/d/kaggle/kaggriculture/dev_vR2.py'
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}


def _load_vr2():
    sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
    import grand_arena as GA
    return GA.load_agent(VR2, 'vr2')


def solo(seed, trace=False):
    sys.path.insert(0, SIM)
    import kagsim
    a = _load_vr2()
    g = kagsim.Game(seed)
    err = 0; nonpass = 0; t0 = time.time()
    daily = []
    for i in range(719):
        o = g.observe(0)
        try:
            A = a.agent(o)
        except Exception as e:
            err += 1; A = dict(PASS)
        if A['farmer'][0] != 'PASS' or any(h[0] != 'PASS' for h in A['hands']):
            nonpass += 1
        if trace and i % 24 == 0:
            f = o['farms'][0]
            pv = o.get('private') or {}
            kinds = collections.Counter()
            for row in f['tiles']:
                for t in row:
                    if isinstance(t, dict):
                        kinds[t.get('animal') or t.get('crop') or t.get('kind')] += 1
            daily.append((i // 24, f['money'], len(f['hands']), dict(kinds),
                          {k: v for k, v in (pv.get('shed') or {}).items() if v}))
        g.step(A, PASS)
    dt = time.time() - t0
    f = g.observe(0)['farms'][0]
    return f['money'], err, nonpass, dt, daily


def _w(args):
    opp, seed, seat = args
    sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
    import kagsim, grand_arena as GA
    a = _load_vr2()
    b = GA.load_agent(DEV + '/' + opp, 'o')
    g = kagsim.Game(int(seed))
    for i in range(719):
        o0, o1 = g.observe(0), g.observe(1)
        try: A = a.agent(o0 if seat == 0 else o1)
        except Exception: A = dict(PASS)
        try: B = b.agent(o1 if seat == 0 else o0)
        except Exception: B = dict(PASS)
        g.step(A, B) if seat == 0 else g.step(B, A)
    f = g.observe(0)['farms']
    return float(f[seat]['money'] - f[1 - seat]['money']), float(f[seat]['money'])


if __name__ == '__main__':
    from multiprocessing import Pool
    N = int(os.environ.get('NSEED', '6'))
    print('=' * 78)
    print('① 单机冒烟(对 PASS)')
    print('=' * 78)
    money, err, nonpass, dt, daily = solo(1000003, trace=True)
    print('终局钱 $%.0f   异常 %d/719   非 PASS 步 %d/719   单侧耗时 %.3f s  %s'
          % (money, err, nonpass, dt, '✅ G1 过' if dt < 0.05 else '★ G1 不过(>0.05s)'))
    print()
    print('%4s %8s %5s  %-44s %s' % ('日', '钱', '雇工', '盘面', '仓'))
    for d, m, nh, kinds, shed in daily[::3]:
        print('%4d %8.0f %5d  %-44s %s' % (d, m, nh, str(kinds)[:44], str(shed)[:40]))
    print()
    print('=' * 78)
    print('② 活体对打:%d 种子 × 双席 = %d 局/对手' % (N, 2 * N))
    print('=' * 78)
    SEEDS = [1000003 + 7919 * (i + 1500) for i in range(N)]
    P = Pool(12, maxtasksperchild=1)
    tot = [0, 0]
    for opp, elo in (('vN12n.py', 1022), ('vN22a.py', 1249), ('vN22c.py', 1368)):
        r = P.map(_w, [(opp, s, st) for s in SEEDS for st in (0, 1)])
        d = np.array([x[0] for x in r]); m = np.array([x[1] for x in r])
        w = int((d > 0).sum()); tot[0] += w; tot[1] += len(d)
        print('  vs %-8s(%d): 胜 %2d/%d = %5.1f%%   我方钱中位 %7.0f   钱差中位 %+8.0f'
              % (opp.replace('.py', ''), elo, w, len(d), 100.0 * w / len(d), np.median(m), np.median(d)), flush=True)
    P.close(); P.join()
    print()
    print('M2 闸(打赢 vN12n):%s' % ('看上表 vN12n 行' ))
