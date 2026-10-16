# -*- coding: utf-8 -*-
# 决定性问题: 钱差(=胜负)的方差, 是我方钱造成的还是对手钱造成的?
#   Var(me-op) = Var(me) + Var(op) - 2Cov(me,op)
# 若 Var(op) 占大头 => 我们优化「自己赚多少」是在优化方差里的小项 => 目标函数错, 不只是规划差。
import os, sys, json, glob, math, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
DEV = '/home/mio/kaggriculture/dev'
AN = '/mnt/d/kaggle/data/analysis'

def _w(args):
    path, tp, seat = args
    sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
    import kagsim, grand_arena as GA
    os.environ['TAPE_FILE'] = tp
    a = GA.load_agent(path, 'c'); b = GA.load_agent(DEV + '/tape_agent.py', 'o')
    g = kagsim.Game(int(json.load(open(tp))['seed']))
    for _ in range(719):
        o0, o1 = g.observe(0), g.observe(1)
        act = a.agent(o0) if seat == 0 else a.agent(o1)
        g.step(act, b.agent(o1)) if seat == 0 else g.step(b.agent(o0), act)
    f = g.observe(0)['farms']
    return (f[0]['money'], f[1]['money']) if seat == 0 else (f[1]['money'], f[0]['money'])

if __name__ == '__main__':
    from multiprocessing import Pool
    ob = sorted(glob.glob(AN + '/ladder_opp_tapes_ourband/*.json'))
    nw = [f for f in sorted(glob.glob(AN + '/ladder_opp_tapes_new/*.json')) if '765581' not in os.path.basename(f)]
    G = [(f, s) for f in ob for s in (0, 1)] + [(f, s) for f in nw for s in (0, 1)]
    P = Pool(12)
    for nm, path in (('vN22a', DEV + '/vN22a.py'), ('vN22c', DEV + '/vN22c.py')):
        r = P.map(_w, [(path, f, s) for f, s in G])
        me = np.array([x[0] for x in r], float); op = np.array([x[1] for x in r], float)
        d = me - op
        vm, vo = me.var(ddof=1), op.var(ddof=1)
        cov = np.cov(me, op)[0, 1]
        print()
        print('=' * 84)
        print('%s  n=%d 局' % (nm, len(G)))
        print('=' * 84)
        print('  我方钱   均值 %8.0f   标准差 %8.0f' % (me.mean(), me.std(ddof=1)))
        print('  对手钱   均值 %8.0f   标准差 %8.0f' % (op.mean(), op.std(ddof=1)))
        print('  钱差     均值 %8.0f   标准差 %8.0f' % (d.mean(), d.std(ddof=1)))
        print('  ---- 方差分解 Var(差) = Var(我) + Var(对手) − 2Cov ----')
        print('    Var(我)      %14.0f   (%5.1f%%)' % (vm, 100 * vm / (vm + vo)))
        print('    Var(对手)    %14.0f   (%5.1f%%)  <= 对手侧' % (vo, 100 * vo / (vm + vo)))
        print('    Cov          %14.0f   相关 r = %+.3f' % (cov, cov / math.sqrt(vm * vo)))
        print('  ---- 与胜负的相关(点二列) ----')
        w = (d > 0).astype(float)
        for tag, v in (('我方钱', me), ('对手钱', op)):
            rr = np.corrcoef(w, v)[0, 1]
            print('    corr(赢, %s) = %+.3f' % (tag, rr))
