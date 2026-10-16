# -*- coding: utf-8 -*-
# ⭐ 真·留出集: 22 个从未被 CEM 搜索、也从未进过 68 局尺子的对手。
#
# 为什么必须重做: intent/holdout_audit.py 证实 CEM 的「留出集」与搜索集【共用全部 34 个对手】
#   (切法是 seat0 进搜索 / seat1 进留出), 且 16/34 局与搜索局逐美元完全相同
#   (引擎机制: 同槽 SELL/BUY 锁步同价, 无雇工/买地争抢时换席位结果不变)。
#   => 「干净留出 +6,218」实为样本内。vN22c 至今【没有任何对手级样本外证据】。
#
# 判据(开跑前写死, 按官方评分函数):
#   主判据 = 胜率 + McNemar 配对检验(官方: 钱差大小不影响评分, 只认胜/负/平)
#   次判据 = 钱差均值(诊断用, 不作否决)
#   分层   = keiz(3000 分, 远超我方档位) 单列, 不进主判据 —— 分辨力档规则
import os, sys, json, glob, time, math, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np

SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
DEV = '/home/mio/kaggriculture/dev'
OURBAND = '/mnt/d/kaggle/data/analysis/ladder_opp_tapes_ourband'
NEWPOOL = '/mnt/d/kaggle/data/analysis/ladder_opp_tapes_new'


def clean_pool():
    used = set(os.path.basename(f) for f in glob.glob(OURBAND + '/*.json'))
    used |= set(os.path.basename(f) for f in glob.glob(NEWPOOL + '/*.json')
                if '765581' not in os.path.basename(f))
    out = []
    for d in sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes*')):
        for f in sorted(glob.glob(d + '/*.json')):
            if os.path.basename(f) in used:
                continue
            out.append((f, json.load(open(f)).get('name')))
    return out


def _w(args):
    path, tp, seat = args
    sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
    import kagsim, grand_arena as GA
    os.environ['TAPE_FILE'] = tp
    a = GA.load_agent(path, 'c')
    b = GA.load_agent(DEV + '/tape_agent.py', 'o')
    g = kagsim.Game(int(json.load(open(tp))['seed']))
    errs = 0
    for _ in range(719):
        o0, o1 = g.observe(0), g.observe(1)
        try:
            act = a.agent(o0) if seat == 0 else a.agent(o1)
        except Exception:
            errs += 1
            act = {'farmer': ['PASS'], 'hands': [], 'market': []}
        g.step(act, b.agent(o1)) if seat == 0 else g.step(b.agent(o0), act)
    f = g.observe(0)['farms']
    me, op = (f[0]['money'], f[1]['money']) if seat == 0 else (f[1]['money'], f[0]['money'])
    return (me - op, errs)


def binom(k, n):
    if n == 0: return 1.0
    pk = math.comb(n, k) * .5 ** n
    return min(1.0, sum(math.comb(n, i) * .5 ** n for i in range(n + 1)
                        if math.comb(n, i) * .5 ** n <= pk * (1 + 1e-9)))


if __name__ == '__main__':
    from multiprocessing import Pool
    procs = int(sys.argv[1]) if len(sys.argv) > 1 else 12
    CP = clean_pool()
    G = [(f, nm, s) for f, nm in CP for s in (0, 1)]
    print('真·留出集: %d 条录带 x 2 席 = %d 局, %d 个对手, 全部未被搜索/尺子接触过'
          % (len(CP), len(G), len(set(nm for _, nm in CP))), flush=True)
    P = Pool(procs)
    out = {}
    for name, path in (('vN22a', DEV + '/vN22a.py'), ('vN22c', DEV + '/vN22c.py')):
        t0 = time.time()
        r = P.map(_w, [(path, f, s) for f, nm, s in G])
        out[name] = np.array([x[0] for x in r], dtype=np.float64)
        print('  %-7s 跑完, 异常 %d  [%.0fs]' % (name, sum(x[1] for x in r), time.time() - t0), flush=True)
    NM = [nm for _, nm, _ in G]
    json.dump({'pool': [[os.path.basename(f), nm, s] for f, nm, s in G],
               **{k: list(v) for k, v in out.items()}},
              open('/mnt/d/kaggle/data/index/clean_holdout_0909.json', 'w'))

    for tag, keep in (('主判据(排除 keiz)', lambda x: x != 'keiz'), ('keiz 单列(3000 分)', lambda x: x == 'keiz')):
        idx = [i for i, nm in enumerate(NM) if keep(nm)]
        if not idx: continue
        n = len(idx)
        A = out['vN22a'][idx]; B = out['vN22c'][idx]
        wa, wb = int((A > 0).sum()), int((B > 0).sum())
        a_ = sum(1 for x, y in zip(B, A) if x > 0 >= y)
        b_ = sum(1 for x, y in zip(B, A) if y > 0 >= x)
        p = binom(min(a_, b_), a_ + b_)
        d = B - A
        se = d.std(ddof=1) / math.sqrt(n) if n > 1 else float('nan')
        print()
        print('=' * 82)
        print('%s  n=%d 局 / %d 个对手' % (tag, n, len(set(NM[i] for i in idx))))
        print('=' * 82)
        print('  vN22a  胜 %2d/%d = %.1f%%   钱差均 %+8.0f' % (wa, n, 100. * wa / n, A.mean()))
        print('  vN22c  胜 %2d/%d = %.1f%%   钱差均 %+8.0f' % (wb, n, 100. * wb / n, B.mean()))
        print('  ---- 主判据 McNemar: 翻正 %d / 翻负 %d, 不一致 %d, p=%.4f  %s'
              % (a_, b_, a_ + b_, p, '★★显著' if p < .01 else ('★显著' if p < .05 else '不显著')))
        print('  ---- 次判据 钱差: %+.0f ± %.0f (%.2fσ)' % (d.mean(), se, abs(d.mean()) / se if se else 0))
        # 按对手聚类
        g2 = collections.defaultdict(list)
        for i in idx: g2[NM[i]].append((out['vN22a'][i], out['vN22c'][i]))
        fl = sum(1 for v in g2.values() if sum(y > 0 for _, y in v) > sum(x > 0 for x, _ in v))
        lo = sum(1 for v in g2.values() if sum(y > 0 for _, y in v) < sum(x > 0 for x, _ in v))
        print('  ---- 对手级: 翻过来 %d 个 / 丢掉 %d 个 (共 %d 个对手)' % (fl, lo, len(g2)))
