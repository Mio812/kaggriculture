# -*- coding: utf-8 -*-
# 通用池评测 —— 用 POOL 环境变量指定池目录, 按对局时 rating 三分位分层。
#
# ⛔ 录带只放【原生席位】: 两块农田的 LOCKED 区是镜像的, 跨席放带 = 把对手废掉
#    (旧 mass_eval/xval/gate 都是 for s in (0,1), 一半的局对手是残废)。
# ⛔ 池里的带必须是 steps[t+1] 抽的(0910 逐字节验证 40/40)。
import os, sys, json, glob, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
DEV = '/home/mio/kaggriculture/dev'
POOL = os.environ.get('POOL', '/mnt/d/kaggle/data/analysis/ladder_opp_tapes_elite')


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
    tapes = sorted(glob.glob(POOL + '/*.json'))
    meta = {t: json.load(open(t)) for t in tapes}
    G = [(t, 1 - meta[t]['seat']) for t in tapes]          # 录带在原生席位
    rs = sorted(meta[t]['rating'] for t in tapes)
    c1, c2 = rs[len(rs) // 3], rs[2 * len(rs) // 3]
    BANDS = [('低 <%d' % c1, -1e9, c1), ('中', c1, c2), ('高 ≥%d' % c2, c2, 1e9)]

    def band(t):
        r = meta[t]['rating']
        for nm, lo, hi in BANDS:
            if lo <= r < hi:
                return nm
        return BANDS[-1][0]

    print('池 %s' % POOL)
    print('%d 条录带 / %d 个对手 → %d 局(录带在原生席位);对局时 rating %.0f~%.0f'
          % (len(tapes), len(set(meta[t]['name'] for t in tapes)), len(G), rs[0], rs[-1]))
    print()
    P = Pool(12, maxtasksperchild=1)
    res = {}
    hdr = '%-14s %14s' % ('臂', '总胜率')
    for nm, _, _ in BANDS:
        hdr += ' %15s' % nm
    hdr += ' %12s' % '中位钱差'
    print(hdr); print('-' * len(hdr))
    for a in arms:
        d = np.array(P.map(_w, [(DEV + '/' + a, t, s) for t, s in G]), float)
        res[a] = d
        by = collections.defaultdict(list)
        for (t, s), x in zip(G, d):
            by[band(t)].append(x)
        line = '%-14s %6.1f%%(%3d/%d)' % (a.replace('.py', ''), 100.0 * (d > 0).mean(),
                                          int((d > 0).sum()), len(d))
        for nm, _, _ in BANDS:
            v = np.array(by[nm], float)
            line += ' %6.1f%%(n=%3d)' % (100.0 * (v > 0).mean() if len(v) else 0.0, len(v))
        line += ' %+12.0f' % np.median(d)
        print(line, flush=True)
    P.close(); P.join()
    json.dump({k: list(v) for k, v in res.items()},
              open('/mnt/d/kaggle/data/index/pool_eval_%s.json' % os.path.basename(POOL), 'w'))
