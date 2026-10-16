# -*- coding: utf-8 -*-
# 规划器 vs vN22c 直接对打(h2h),按【胜率】判。
#
# 为什么这一格没被台账覆盖:
#   0905 的规划器结论(h168+tv1+online+diff +2,882 等)全部按【钱差三城】验收;
#   今天两件事变了 —— ①判据换成只认胜负 ②算力约束被证明是幻觉(整局 2.9 s = 0.4%)。
#   而当初所有 rollout 预算(ROLL_PER_STEP=4)都是在幻觉约束下定的。
#   L 模式每天只规划一次(~30 步/局) => 按 actTimeout 1 s + overage 60 s 算,
#   每个规划步可花 1 + 60/30 = 3 s => rps 可以到 ~12,是当初的 3 倍。
#
# 基座统一用 vN22c(今天上榜 1434.5),不是 vN22a。
import os, sys, json, time, math
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
PLAN = '/mnt/d/kaggle/kaggriculture/ladder_planner'
DEV = '/home/mio/kaggriculture/dev'


def _w(args):
    rps, seed, planner_seat = args
    sys.path.insert(0, SIM); sys.path.insert(0, TOOLS); sys.path.insert(0, PLAN)
    os.environ['PLANNER_MODE'] = 'L'
    os.environ['PLANNER_SEED_MODE'] = 'honest'
    os.environ['PLANNER_ROLL_PER_STEP'] = str(rps)
    os.environ['PLANNER_VERBOSE'] = '0'
    os.environ['PLANNER_ME'] = DEV + '/vN22c.py'
    import kagsim, grand_arena as GA
    P = GA.load_agent(PLAN + '/planner_agent.py', 'p')
    B = GA.load_agent(DEV + '/vN22c.py', 'b')
    g = kagsim.Game(int(seed))
    err = 0
    t0 = time.time()
    for _ in range(719):
        o0, o1 = g.observe(0), g.observe(1)
        try:
            pa = P.agent(o0 if planner_seat == 0 else o1)
        except Exception:
            err += 1
            pa = {'farmer': ['PASS'], 'hands': [], 'market': []}
        ba = B.agent(o1 if planner_seat == 0 else o0)
        if planner_seat == 0:
            g.step(pa, ba)
        else:
            g.step(ba, pa)
    f = g.observe(0)['farms']
    pm, bm = (f[0]['money'], f[1]['money']) if planner_seat == 0 else (f[1]['money'], f[0]['money'])
    return pm - bm, err, time.time() - t0


if __name__ == '__main__':
    from multiprocessing import Pool
    rps_list = [int(x) for x in (sys.argv[1].split(',') if len(sys.argv) > 1 else ['4'])]
    nseed = int(sys.argv[2]) if len(sys.argv) > 2 else 20
    procs = int(sys.argv[3]) if len(sys.argv) > 3 else 10
    SEEDS = [1000003 + 7919 * i for i in range(nseed)]
    print('规划器(基座 vN22c) vs vN22c 直接对打;每档 %d 种子 x 双席 = %d 局' % (nseed, 2 * nseed), flush=True)
    P = Pool(procs)
    for rps in rps_list:
        t0 = time.time()
        jobs = [(rps, s, 0) for s in SEEDS] + [(rps, s, 1) for s in SEEDS]
        r = P.map(_w, jobs)
        d = np.array([x[0] for x in r], float)
        e = sum(x[1] for x in r)
        wall = [x[2] for x in r]
        n = len(d); w = int((d > 0).sum())
        se = d.std(ddof=1) / math.sqrt(n)
        print('  rps=%-3d 胜 %2d/%d = %5.1f%%   钱差 %+7.0f ± %-5.0f (%.2f sigma)  异常 %d  局均 %.0fs  [总 %.0fs]'
              % (rps, w, n, 100.0 * w / n, d.mean(), se, abs(d.mean()) / se if se else 0,
                 e, sum(wall) / len(wall), time.time() - t0), flush=True)
        json.dump(list(d), open('/mnt/d/kaggle/data/index/h2h_planner_rps%d.json' % rps, 'w'))
