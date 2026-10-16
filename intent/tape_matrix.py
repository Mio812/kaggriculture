# -*- coding: utf-8 -*-
# 录带对录带矩阵 = 本线的天梯代理尺:候选录带(任一席)vs 池里每条录带(原生席位), K 个全新种子;报候选对整个池的胜率/均钱差。
# 池 = 前 100 + elite(09-02~09-09 的顶级回放), 最接近天梯 2650+ 人群;录带对录带 0.003 s/局。
import os, sys, json, glob, time, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
sys.path.insert(0, SIM)
import kagsim
AN = '/mnt/d/kaggle/data/analysis'
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
_CACHE = {}


def _tape(f):
    if f not in _CACHE:
        _CACHE[f] = json.load(open(f))
    return _CACHE[f]


def _g(args):
    cand, pool, seed = args
    C = _tape(cand)['tape']; Pj = _tape(pool); Pt = Pj['tape']; sp = int(Pj.get('seat', 0))
    g = kagsim.Game(int(seed))
    for i in range(719):
        a = C[i] if i < len(C) else PASS; b = Pt[i] if i < len(Pt) else PASS
        if sp == 0: g.step(b, a)
        else: g.step(a, b)
    f = g.observe(0)['farms']
    me = f[1 - sp]['money']; op = f[sp]['money']
    return float(me), float(op)


if __name__ == '__main__':
    from multiprocessing import Pool
    K = int(os.environ.get('K', '4'))
    SEEDS = [1000003 + 7919 * (i + 6000) for i in range(K)]
    pool_files = []
    for d in os.environ.get('POOL_DIRS', 'ladder_opp_tapes_top100,ladder_opp_tapes_elite').split(','):
        for f in sorted(glob.glob(os.path.join(AN, d, '*.json'))):
            j = json.load(open(f))
            if j.get('seat') is not None and len(j.get('tape') or []) >= 719:
                pool_files.append(f)
    cands = sys.argv[1:]
    print('候选 %d × 池 %d 条 × %d 种子' % (len(cands), len(pool_files), K), flush=True)
    P = Pool(12, maxtasksperchild=50); t0 = time.time()
    jobs = [(c, p, s) for c in cands for p in pool_files for s in SEEDS]
    res = P.map(_g, jobs, chunksize=16); P.close(); P.join()
    k = 0; rows = []
    for c in cands:
        wins = 0; diffs = []; per = []
        for p in pool_files:
            w = 0; d = []
            for s in SEEDS:
                me, op = res[k]; k += 1; w += me > op; d.append(me - op)
            wins += w; diffs += d; per.append((os.path.basename(p), w, float(np.mean(d))))
        n = len(pool_files) * K
        rows.append((c, wins / n, float(np.mean(diffs)), per))
    rows.sort(key=lambda r: -r[1])
    print('%-26s %8s %9s | 输给谁(胜场<%d/%d 的池带数)' % ('候选', '池胜率', '均钱差', K // 2 + 1, K))
    for c, wr, md, per in rows:
        lost = [(p, w, d) for p, w, d in per if w <= K // 2]
        print('%-26s %7.1f%% %+9.0f | %d 条: %s' % (os.path.basename(c)[:26], 100 * wr, md, len(lost), ' '.join('%s(%d,%+.0fk)' % (p[:12], w, d / 1000) for p, w, d in sorted(lost, key=lambda x: x[2])[:6])))
    json.dump([dict(cand=c, winrate=wr, diff=md, per=per) for c, wr, md, per in rows], open(os.environ.get('OUT', '/mnt/d/kaggle/data/index/tape_matrix.json'), 'w'), ensure_ascii=False)
    print('[%.0fs]' % (time.time() - t0))
