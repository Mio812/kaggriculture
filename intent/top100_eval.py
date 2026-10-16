# -*- coding: utf-8 -*-
# 在【滚动窗口 × 天梯前 100 名】池上测我们的真实位置。
#
# 这是第一次用真正的高分池当尺子。此前所有本地读数的对手是:
#   旧主池 56 个 agent(大半 r5 家族, 相关 0.974-0.998)+ seat rating>=2000(= 窗口中位数 1975)
# 所以「vN22c K 折 +21.5pp」「r5 只高 2.6pp」这些数都是在【中位数人群】上量的。
#
# 预期: 我们会被打得很惨。这正是要的读数 —— 分辨力档规则说判据池要选本 agent 打成 40-60% 的
# 那一档, 但先得知道 40-60% 到底在哪一档。按 lb_rank 分层就能直接读出来。
import os, sys, json, glob, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
DEV = '/home/mio/kaggriculture/dev'
POOL = '/mnt/d/kaggle/data/analysis/ladder_opp_tapes_top100'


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
    # ⛔ 录带只能放回【原生席位】: 两块农田的 LOCKED 区是镜像的, 跨席放带 = 把对手废掉。
    #    旧池的 mass_eval/xval 都是 `for s in (0,1)` 双席跑 => 一半的局对手是残废。
    NATIVE = os.environ.get('CROSS_SEAT', '0') != '1'
    G = ([(t, 1 - meta[t]['seat']) for t in tapes] if NATIVE
         else [(t, s) for t in tapes for s in (0, 1)])
    BANDS = [('#1-25', 1, 25), ('#26-50', 26, 50), ('#51-100', 51, 100)]

    def band(t):
        r = meta[t]['lb_rank']
        for nm, lo, hi in BANDS:
            if lo <= r <= hi:
                return nm
        return '?'

    print('滚动前 100 名池:%d 条录带 / %d 个对手 → %d 局(%s)'
          % (len(tapes), len(set(meta[t]['name'] for t in tapes)), len(G),
             '录带在原生席位' if NATIVE else '双席, 含跨席'))
    print('段位分布: %s' % dict(collections.Counter(band(t) for t in tapes)))
    print()
    P = Pool(12, maxtasksperchild=1)
    res = {}
    hdr = '%-14s %13s' % ('臂', '总胜率')
    for nm, _, _ in BANDS:
        hdr += ' %14s' % nm
    hdr += ' %12s' % '中位钱差'
    print(hdr); print('-' * len(hdr))
    for a in arms:
        d = np.array(P.map(_w, [(DEV + '/' + a, t, s) for t, s in G]), float)
        res[a] = d
        by = collections.defaultdict(list)
        for (t, s), x in zip(G, d):
            by[band(t)].append(x)
        line = '%-14s %6.1f%%(%2d/%d)' % (a.replace('.py', ''), 100.0 * (d > 0).mean(),
                                          int((d > 0).sum()), len(d))
        for nm, _, _ in BANDS:
            v = np.array(by[nm], float)
            line += ' %6.1f%%(n=%3d)' % (100.0 * (v > 0).mean() if len(v) else 0.0, len(v))
        line += ' %+12.0f' % np.median(d)
        print(line, flush=True)
    P.close(); P.join()
    json.dump({k: list(v) for k, v in res.items()},
              open('/mnt/d/kaggle/data/index/top100_eval.json', 'w'))
    print()
    print('对照 旧主池(56 对手, seat rating>=2000 = 窗口中位数): vN22c 48.2% · r5 50.9% · tt_pub 88.6%')
