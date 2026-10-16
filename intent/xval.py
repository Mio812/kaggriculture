# -*- coding: utf-8 -*-
# K 折对手交叉验证 —— USER 0910:「先测试泛化能力,再全量搜索」。
#
# 为什么必须先建它:
#   现有两池是「调参池(按分辨力档选过) vs 剩下的」,**难度不可比** —— 缺口里混着难度差。
#   K 折把 55 个对手随机分层成难度可比的折, 任何候选都能拿到:
#     ① 逐折胜率(看方差) ② 留一折的无偏估计 ③ 相对现役的泛化缺口
#
# ⛔ keiz(6 条录带, 天梯 ~3000)单列不进折:它一家会压掉一整折, 且出分辨力档(resolution-band-rule)。
import os, sys, json, glob, math, hashlib, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
DEV = '/home/mio/kaggriculture/dev'
AN = '/mnt/d/kaggle/data/analysis'
K = 4


def folds():
    """按 agent 名的稳定散列分 K 折(同一 agent 的所有录带落同一折)。"""
    by = collections.defaultdict(list)
    for d in sorted(glob.glob(AN + '/ladder_opp_tapes*')):
        for f in sorted(glob.glob(d + '/*.json')):
            nm = json.load(open(f)).get('name')
            by[nm].append(f)
    out = collections.defaultdict(list)
    keiz = []
    for nm, fs in sorted(by.items()):
        if nm == 'keiz':
            keiz += [(f, s) for f in fs for s in (0, 1)]
            continue
        k = int(hashlib.md5(nm.encode('utf-8')).hexdigest()[:8], 16) % K
        out[k] += [(f, s) for f in fs for s in (0, 1)]
    return out, keiz, by


def _w(args):
    path, knobs, tp, seat = args
    sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
    import kagsim, grand_arena as GA
    os.environ['TAPE_FILE'] = tp
    a = GA.load_agent(path, 'c')
    for k, v in knobs:
        assert k in a._P, ('旋钮不在 _P: %s' % k)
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
    return me - op, errs


def parse(spec):
    nm, rest = spec.split('=', 1)
    parts = rest.split(':')
    kn = []
    for kv in parts[1:]:
        if not kv: continue
        k, v = kv.split('=')
        kn.append((k, float(v) if '.' in v else int(v)))
    return nm, DEV + '/' + parts[0], kn


if __name__ == '__main__':
    from multiprocessing import Pool
    specs = [parse(s) for s in sys.argv[1:]]
    F, keiz, by = folds()
    P = Pool(12, maxtasksperchild=1)   # 每 job 全新进程: 跨 job 复用会撞 kagsim 的加载槽上限(buffer full. capacity:7)
    tot = sum(len(v) for v in F.values())
    print('%d 个对手(keiz 单列) → %d 折;共 %d 局;各折局数 %s'
          % (len(by) - 1, K, tot, {k: len(v) for k, v in sorted(F.items())}), flush=True)
    print()
    hdr = '%-22s' % '臂'
    for k in sorted(F): hdr += ' %8s' % ('折%d' % k)
    hdr += ' %9s %9s %9s' % ('总胜率', '折间SD', 'keiz')
    print(hdr); print('-' * len(hdr))
    res = {}
    for nm, path, kn in specs:
        per = []
        allw = alln = 0
        for k in sorted(F):
            r = P.map(_w, [(path, kn, t, s) for t, s in F[k]])
            d = np.array([x[0] for x in r], float)
            w = int((d > 0).sum()); n = len(d)
            per.append(100.0 * w / n); allw += w; alln += n
        rk = P.map(_w, [(path, kn, t, s) for t, s in keiz])
        dk = np.array([x[0] for x in rk], float)
        kz = 100.0 * (dk > 0).mean()
        sd = float(np.std(per, ddof=1))
        res[nm] = (per, 100.0 * allw / alln, sd, kz)
        line = '%-22s' % nm
        for x in per: line += ' %7.1f%%' % x
        line += ' %8.1f%% %8.1f %8.1f%%' % (100.0 * allw / alln, sd, kz)
        print(line, flush=True)
    if len(specs) > 1:
        b = specs[0][0]
        print()
        print('=' * 78)
        print('逐折增量(vs %s)—— 泛化的直接读数:每折都涨才是真泛化' % b)
        print('=' * 78)
        for nm, _, _ in specs[1:]:
            d = [res[nm][0][i] - res[b][0][i] for i in range(K)]
            m = sum(d) / K
            sd = float(np.std(d, ddof=1))
            se = sd / math.sqrt(K)
            print('  %-20s ' % nm + ' '.join('%+6.1f' % x for x in d) +
                  '  | 均 %+6.1fpp ± %-5.1f  正折 %d/%d  keiz %+.1fpp'
                  % (m, se, sum(1 for x in d if x > 0), K, res[nm][3] - res[b][3]))
    json.dump({k: {'per_fold': v[0], 'all': v[1], 'sd': v[2], 'keiz': v[3]} for k, v in res.items()},
              open('/mnt/d/kaggle/data/index/xval.json', 'w'))
