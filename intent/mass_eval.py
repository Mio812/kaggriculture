# -*- coding: utf-8 -*-
# 大池分层评测 —— 验两件事:
#   ① r5 异常:旧主池只比 vN22c 高 2.6pp 而天梯高 1,014 分。疑因旧池大半是 r5 家族
#      (no-r5-doctrine 实测 pk58/ik/r5s4 相关 0.974-0.998)⇒ r5 在自家血统里互打不占便宜。
#      新池 257 个对手(从未入池)可以证否或坐实。
#   ② 我方在【宽而强】的人群上的真实位置(旧池只有 56 个对手, USER:「是你把对手池做少了」)。
import os, sys, json, glob, math, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
DEV = '/home/mio/kaggriculture/dev'
AN = '/mnt/d/kaggle/data/analysis'
MASS = AN + '/ladder_opp_tapes_mass'


def _w(args):
    path, tp, seat = args
    sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
    import kagsim, grand_arena as GA
    os.environ['TAPE_FILE'] = tp
    a = GA.load_agent(path, 'c')
    b = GA.load_agent(DEV + '/tape_agent.py', 'o')
    g = kagsim.Game(int(json.load(open(tp))['seed']))
    for _ in range(719):
        o0, o1 = g.observe(0), g.observe(1)
        try:
            act = a.agent(o0) if seat == 0 else a.agent(o1)
        except Exception:
            act = {'farmer': ['PASS'], 'hands': [], 'market': []}
        g.step(act, b.agent(o1)) if seat == 0 else g.step(b.agent(o0), act)
    f = g.observe(0)['farms']
    me, op = (f[0]['money'], f[1]['money']) if seat == 0 else (f[1]['money'], f[0]['money'])
    return me - op


if __name__ == '__main__':
    from multiprocessing import Pool
    arms = sys.argv[1:] or ['vN22c.py', 'vF1_r5.py', 'tt_pub.py']
    tapes = sorted(glob.glob(MASS + '/*.json'))
    meta = {t: json.load(open(t)) for t in tapes}
    G = [(t, s) for t in tapes for s in (0, 1)]
    rt = sorted(meta[t]['rating'] for t in tapes)
    cuts = [rt[len(rt) // 3], rt[2 * len(rt) // 3]]
    def band(t):
        r = meta[t]['rating']
        return '低 <%d' % cuts[0] if r < cuts[0] else ('中' if r < cuts[1] else '高 ≥%d' % cuts[1])
    print('大池:%d 条录带 / %d 个对手 × 双席 = %d 局;段位切点 %s'
          % (len(tapes), len(set(meta[t]['name'] for t in tapes)), len(G), cuts), flush=True)
    P = Pool(12, maxtasksperchild=1)
    res = {}
    for a in arms:
        d = np.array(P.map(_w, [(DEV + '/' + a, t, s) for t, s in G]), float)
        res[a] = d
        by = collections.defaultdict(list)
        for (t, s), x in zip(G, d):
            by[band(t)].append(x)
        line = '%-14s 总 %5.1f%%(%3d/%d)' % (a.replace('.py', ''), 100.0 * (d > 0).mean(),
                                             int((d > 0).sum()), len(d))
        for b in ('低 <%d' % cuts[0], '中', '高 ≥%d' % cuts[1]):
            v = np.array(by[b], float)
            line += '  | %s %5.1f%%(n=%d)' % (b, 100.0 * (v > 0).mean(), len(v))
        print(line, flush=True)
    P.close(); P.join()
    json.dump({k: list(v) for k, v in res.items()},
              open('/mnt/d/kaggle/data/index/mass_eval.json', 'w'))
    print()
    print('=' * 76)
    print('对照 旧主池(55 对手 / 114 局):vN22c 48.2% · r5 50.9% · tt_pub 88.6%')
    print('=' * 76)
    if 'vN22c.py' in res and 'vF1_r5.py' in res:
        a, b = res['vN22c.py'], res['vF1_r5.py']
        print('  新池 r5 − vN22c = %+.1fpp(旧池只有 +2.6pp)'
              % (100.0 * ((b > 0).mean() - (a > 0).mean())))
