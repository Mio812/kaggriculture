# -*- coding: utf-8 -*-
# 通用 A/B:若干基因组 JSON × 同一批种子,单机对 PASS(引擎零输入基线),配对报 钱/生产性/走路/空转/丢任务。
# 用法: NSEED=6 python intent/ab_probe.py a.json b.json ...   (第一个是基线, 其余报 Δ 与配对 σ)
import os, sys, json, time
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/intent')
from scale_probe import _w

if __name__ == '__main__':
    from multiprocessing import Pool
    N = int(os.environ.get('NSEED', '6'))
    SEEDS = [1000003 + 7919 * (i + 2100) for i in range(N)]      # 与 scale_probe 同一批种子
    paths = sys.argv[1:]
    P = Pool(12, maxtasksperchild=2)
    t0 = time.time()
    res = {p: P.map(_w, [(p, s) for s in SEEDS]) for p in paths}
    P.close(); P.join()
    print('A/B 单机对 PASS,%d 种子(配对);参照系 = 引擎:单农场 LP 上界 $251k(k=13, 带时机 $279k;economy-ceiling-lp)'
          ' · 12 生产性/单位·日  [%.0fs]' % (N, time.time() - t0))
    print()
    print('%-22s %8s %8s %8s %8s %8s %10s %6s %6s' % ('基因组', '钱', '生产性', '走路', '空转', '丢任务', '生产/单位日', '逃跑', '畜d10'))
    print('-' * 96)
    base = res[paths[0]]
    for p in paths:
        r = res[p]
        m = lambda k: np.mean([x[k] for x in r])
        a10 = np.mean([x['curve'][10][2] for x in r if len(x['curve']) > 10])
        print('%-22s %8.0f %8.0f %8.0f %8.0f %8.0f %10.1f %6.1f %6.1f'
              % (os.path.basename(p)[:22], m('money'), m('prod'), m('move'), m('pass'), m('dropped'),
                 24.0 * m('prod') / max(1, m('units')), m('esc'), a10))
    if len(paths) > 1:
        print()
        for p in paths[1:]:
            d = np.array([x['money'] for x in res[p]]) - np.array([x['money'] for x in base])
            se = d.std(ddof=1) / np.sqrt(len(d)) if len(d) > 1 else 0
            print('  Δ钱 %-20s vs 基线: %+8.0f ± %6.0f  (%.1fσ, 配对)  逐种子 %s'
                  % (os.path.basename(p)[:20], d.mean(), se, abs(d.mean()) / se if se > 0 else 0,
                     ' '.join('%+.0f' % x for x in d)))
