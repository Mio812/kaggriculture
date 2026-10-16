# -*- coding: utf-8 -*-
# 录带 vs 录带(各在原生席位):tape_h2h.py <seat0 tape> <seat1 tape> ;N 个全新种子, 报钱差与胜场(席 0 视角)。
import os, sys, json, time
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
sys.path.insert(0, SIM)
import kagsim
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}


def _g(args):
    t0, t1, seed = args
    A = json.load(open(t0))['tape']; B = json.load(open(t1))['tape']
    g = kagsim.Game(int(seed))
    for i in range(719):
        g.step(A[i] if i < len(A) else PASS, B[i] if i < len(B) else PASS)
    f = g.observe(0)['farms']
    return float(f[0]['money']), float(f[1]['money'])


if __name__ == '__main__':
    from multiprocessing import Pool
    N = int(os.environ.get('NSEED', '16'))
    SEEDS = [1000003 + 7919 * (i + 5000) for i in range(N)]
    t0, t1 = sys.argv[1], sys.argv[2]
    P = Pool(12); r = P.map(_g, [(t0, t1, s) for s in SEEDS]); P.close(); P.join()
    me = np.array([x[0] for x in r]); op = np.array([x[1] for x in r])
    print('席0 %s  vs  席1 %s : 席0 钱 %.0f 席1 钱 %.0f 钱差 %+.0f 席0 胜 %d/%d' % (
        os.path.basename(t0), os.path.basename(t1), me.mean(), op.mean(), (me - op).mean(), int((me > op).sum()), N))
