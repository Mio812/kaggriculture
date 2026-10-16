# -*- coding: utf-8 -*-
# G2 闸:vR2(指定基因组)对 6 个活体对手 × N 种子 × 双席。通过线 = 总胜率 >= 活体 vN22c 的 63.3%。
# 用法: VR2_GENOME=/mnt/d/kaggle/data/index/cem_vr2/best_A.json NSEED=10 python intent/vr2_g2.py
import os, sys, json
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
DEV = '/home/mio/kaggriculture/dev'
VR2 = '/mnt/d/kaggle/kaggriculture/dev_vR2.py'
LIVE = [('vF1_r5.py', 2460), ('tt_pub.py', 1642), ('vN22c.py', 1368),
        ('vN22a.py', 1249), ('vN14a.py', 1134), ('vN12n.py', 1022)]
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}


def _w(args):
    opp, seed, seat = args
    sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
    import kagsim, grand_arena as GA
    a = GA.load_agent(VR2, 'vr2')                  # VR2_GENOME 由环境变量注入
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
    N = int(os.environ.get('NSEED', '10'))
    SEEDS = [1000003 + 7919 * (i + 1200) for i in range(N)]     # 与 seg0_vs_live 同一新种子块
    gp = os.environ.get('VR2_GENOME', '(默认基因组)')
    print('G2 活体闸:vR2 [%s]  %d 种子 × 双席 = %d 局/对手' % (os.path.basename(gp), N, 2 * N))
    P = Pool(12, maxtasksperchild=2)
    hdr = '%-10s' % '对手'
    tw = tn = 0
    rows = []
    for opp, elo in LIVE:
        r = P.map(_w, [(opp, s, st) for s in SEEDS for st in (0, 1)])
        d = np.array([x[0] for x in r]); m = np.array([x[1] for x in r])
        w = int((d > 0).sum()); tw += w; tn += len(d)
        rows.append((opp, elo, w, len(d), np.median(m), np.median(d)))
        print('  %-8s(%4d)  胜 %2d/%d = %5.1f%%   我方钱中位 %7.0f   钱差中位 %+8.0f'
              % (opp.replace('.py', ''), elo, w, len(d), 100.0 * w / len(d), np.median(m), np.median(d)), flush=True)
    P.close(); P.join()
    wr = 100.0 * tw / tn
    print()
    print('总胜率 %.1f%% (%d/%d)   通过线 63.3%%(活体 vN22c 同面板同种子块)  ⇒ %s'
          % (wr, tw, tn, '✅ G2 过' if wr >= 63.3 else '✗ 未过'))
    json.dump({'genome': gp, 'rows': rows, 'total': [tw, tn]},
              open('/mnt/d/kaggle/data/index/cem_vr2/g2_%s.json' % os.path.basename(gp).replace('.json', ''), 'w'))
