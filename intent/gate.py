# -*- coding: utf-8 -*-
# 新判据闸(RESULT_0909h 协议): 主判据 = 胜率 + McNemar;钱差降为诊断且按「已赢/可翻/远输」分层。
# 两个池子都跑: ①68 局调参尺子(样本内) ②22 个从未接触过的对手(真·留出集)。
# 用法: gate.py <基线文件> <臂名=文件:旋钮=值,...> ...
import os, sys, json, glob, time, math, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np

SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
DEV = '/home/mio/kaggriculture/dev'
AN = '/mnt/d/kaggle/data/analysis'


def pools():
    ob = sorted(glob.glob(AN + '/ladder_opp_tapes_ourband/*.json'))
    nw = [f for f in sorted(glob.glob(AN + '/ladder_opp_tapes_new/*.json'))
          if '765581' not in os.path.basename(f)]
    tune = [(f, s) for f in ob for s in (0, 1)] + [(f, s) for f in nw for s in (0, 1)]
    used = set(os.path.basename(f) for f in ob + nw)
    cl = []
    for d in sorted(glob.glob(AN + '/ladder_opp_tapes*')):
        for f in sorted(glob.glob(d + '/*.json')):
            if os.path.basename(f) not in used:
                cl.append(f)
    hold = [(f, s) for f in cl for s in (0, 1)]
    return tune, hold


def _w(args):
    path, knobs, tp, seat = args
    sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
    import kagsim, grand_arena as GA
    os.environ['TAPE_FILE'] = tp
    a = GA.load_agent(path, 'c')
    for k, v in knobs:
        assert k in a._P, ('⛔ 旋钮不在 _P 里: %s' % k)      # 防「静默失效 => 假分」
        a._P[k] = v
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


def parse(spec):
    nm, rest = spec.split('=', 1)
    parts = rest.split(':')
    path = DEV + '/' + parts[0]
    kn = []
    for kv in parts[1:]:
        if not kv: continue
        k, v = kv.split('=')
        kn.append((k, float(v) if '.' in v else int(v)))
    return nm, path, kn


if __name__ == '__main__':
    from multiprocessing import Pool
    base_spec = sys.argv[1]
    arm_specs = sys.argv[2:]
    tune, hold = pools()
    P = Pool(12)
    NAME = {}
    for d in glob.glob(AN + '/ladder_opp_tapes*'):
        for f in glob.glob(d + '/*.json'):
            NAME[os.path.basename(f)] = json.load(open(f)).get('name')

    for tag, G in (('① 68 局调参尺子(样本内)', tune), ('② 真·留出集(22 个未接触对手)', hold)):
        nms = [NAME.get(os.path.basename(f), '?') for f, s in G]
        keep = [i for i, n in enumerate(nms) if n != 'keiz'] if tag.startswith('②') else list(range(len(G)))
        print()
        print('=' * 96)
        print('%s  n=%d 局 / %d 个对手%s' % (tag, len(keep), len(set(nms[i] for i in keep)),
                                          '(keiz 单列不进主判据)' if tag.startswith('②') else ''))
        print('=' * 96)
        res = {}
        for spec in [base_spec] + arm_specs:
            nm, path, kn = parse(spec)
            t0 = time.time()
            r = P.map(_w, [(path, kn, f, s) for f, s in G])
            d = np.array([x[0] for x in r], dtype=np.float64)
            res[nm] = d
            e = sum(x[1] for x in r)
            sub = d[keep]
            w = int((sub > 0).sum())
            print('  %-16s 胜 %2d/%-3d = %5.1f%%   钱差均 %+8.0f   异常 %d  [%.0fs]'
                  % (nm, w, len(keep), 100. * w / len(keep), sub.mean(), e, time.time() - t0))
        bn = parse(base_spec)[0]
        B = res[bn]
        print('  ' + '-' * 92)
        for spec in arm_specs:
            nm = parse(spec)[0]
            A = res[nm]
            if np.array_equal(A, B):
                print('  ⛔ %-14s 与基线【逐字节相同】=> 旋钮没生效, 结果作废' % nm); continue
            sa, sb = A[keep], B[keep]
            a_ = int(((sa > 0) & (sb <= 0)).sum()); b_ = int(((sb > 0) & (sa <= 0)).sum())
            p = binom(min(a_, b_), a_ + b_)
            dd = sa - sb
            se = dd.std(ddof=1) / math.sqrt(len(dd))
            print('  %-16s Δ胜率 %+5.1fpp  翻正 %2d/翻负 %2d 不一致 %2d  p=%.4f %-8s | Δ钱 %+7.0f ± %-6.0f (%.2fσ)'
                  % (nm, 100. * ((sa > 0).sum() - (sb > 0).sum()) / len(keep), a_, b_, a_ + b_, p,
                     '★★' if p < .01 else ('★' if p < .05 else '不显著'), dd.mean(), se,
                     abs(dd.mean()) / se if se else 0))
        json.dump({k: list(v) for k, v in res.items()},
                  open('/mnt/d/kaggle/data/index/gate_%s.json' % ('tune' if tag.startswith('①') else 'hold'), 'w'))
