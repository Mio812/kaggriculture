# -*- coding: utf-8 -*-
# MVS 闭环: 「录像开局(144 步)+ 预算守卫 → d7 起交回 vN22c」 vs 纯 vN22c, h2h 40 局按胜率判。
# 目标(USER 定的门槛): 若这段起跑器能把胜率推过 60%, 证明分段架构在引擎底层成立。
import os, sys, json, glob, math, time
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
DEV = '/home/mio/kaggriculture/dev'


def _w(args):
    opening, olen, guard, seed, seat = args
    sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
    if opening:
        os.environ['OPENING'] = opening
    else:
        os.environ.pop('OPENING', None)
    os.environ['OPEN_LEN'] = str(olen)
    os.environ['OPEN_GUARD'] = str(guard)
    import kagsim, grand_arena as GA
    A = GA.load_agent(DEV + '/vN22p.py', 'a')
    B = GA.load_agent(DEV + '/vN22c.py', 'b')
    g = kagsim.Game(int(seed))
    for _ in range(719):
        o0, o1 = g.observe(0), g.observe(1)
        if seat == 0:
            g.step(A.agent(o0), B.agent(o1))
        else:
            g.step(B.agent(o0), A.agent(o1))
    f = g.observe(0)['farms']
    me, op = (f[0]['money'], f[1]['money']) if seat == 0 else (f[1]['money'], f[0]['money'])
    return me - op


if __name__ == '__main__':
    from multiprocessing import Pool
    nseed = int(sys.argv[1]) if len(sys.argv) > 1 else 20
    olen = int(sys.argv[2]) if len(sys.argv) > 2 else 144
    SEEDS = [1000003 + 7919 * i for i in range(nseed)]
    OPEN = sorted(glob.glob('/mnt/d/kaggle/data/index/openings_zenith/*.json'))
    P = Pool(12)
    print('录像开局 vs 纯 vN22c;每条 %d 种子 x 双席 = %d 局;重放 %d 步(d0-d%d)'
          % (nseed, 2 * nseed, olen, olen // 24), flush=True)
    print('%-28s %10s %8s %14s %s' % ('开局', '胜/40', '胜率', '钱差 ± SE', '判决'), flush=True)
    print('-' * 84, flush=True)
    best = None
    for op in OPEN:
        meta = json.load(open(op))
        jobs = [(op, olen, 1, s, 0) for s in SEEDS] + [(op, olen, 1, s, 1) for s in SEEDS]
        d = np.array(P.map(_w, jobs), float)
        n = len(d); w = int((d > 0).sum())
        se = d.std(ddof=1) / math.sqrt(n)
        tag = ('★★ 过 60%%' if 100.0 * w / n >= 60 else
               ('★ 正' if d.mean() > 0 and abs(d.mean()) / se > 2 else
                ('⛔ 明显更差' if d.mean() < 0 and abs(d.mean()) / se > 2 else '不显著')))
        print('%-28s %10s %7.1f%% %+8.0f ± %-5.0f %s'
              % (os.path.basename(op)[:28], '%d/%d' % (w, n), 100.0 * w / n, d.mean(), se, tag), flush=True)
        if best is None or d.mean() > best[1]:
            best = (op, d.mean(), w, n)
        json.dump(list(d), open('/mnt/d/kaggle/data/index/h2h_open_%s' % os.path.basename(op), 'w'))
    print()
    print('最佳: %s  钱差 %+.0f  胜 %d/%d' % (os.path.basename(best[0]), best[1], best[2], best[3]))
