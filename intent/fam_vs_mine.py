# -*- coding: utf-8 -*-
# 族内全部成员(整带)上「天梯同种子尺」:对手 = 我方天梯对局的对面席位录带(原生席位), 种子 = 原局种子 + K 个新种子;候选坐我方原席位。
# 输出与 tape_matrix 同格式(cand/winrate/diff/per), 可直接作 build_router 的 SCORES。用法: K=4 python intent/fam_vs_mine.py <fam matrix json> <out json>
import os, sys, json, glob, time
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/intent')
import tape_matrix as TM
import numpy as np
AN = '/mnt/d/kaggle/data/analysis'
if __name__ == '__main__':
    from multiprocessing import Pool
    fam_path, out_path = sys.argv[1], sys.argv[2]
    K = int(os.environ.get('K', '4'))
    FRESH = [1000003 + 7919 * (i + 9000) for i in range(K)]
    cands = [r['cand'] for r in json.load(open(fam_path)) if os.path.exists(r['cand'])]
    pool = sorted(f for d in os.environ.get('POOL_DIRS', 'ladder_opp_tapes_mine').split(',') for f in glob.glob(AN + '/' + d + '/*.json'))
    meta = {p: json.load(open(p)) for p in pool}
    jobs = []
    for c in cands:
        for p in pool:
            jobs.append((c, p, int(meta[p]['seed'])))
            for f in FRESH:
                jobs.append((c, p, f))
    t0 = time.time()
    P = Pool(12, maxtasksperchild=200)
    res = P.map(TM._g, jobs, chunksize=64); P.close(); P.join()
    k = 0; rows = []
    for c in cands:
        wins = 0; diffs = []; per = []; same = 0
        for p in pool:
            w = 0; d = []
            for i in range(1 + K):
                me, op = res[k]; k += 1
                w += me > op; d.append(me - op)
                if i == 0: same += me > op
            wins += w; diffs += d; per.append((os.path.basename(p), w, float(np.mean(d))))
        n = len(pool) * (1 + K)
        rows.append(dict(cand=c, winrate=wins / n, diff=float(np.mean(diffs)), same_seed=same, per=per))
    rows.sort(key=lambda r: (-r['winrate'], -r['diff']))
    json.dump(rows, open(out_path, 'w'), ensure_ascii=False)
    print('族 %d 成员 × 活对手 %d × (原种子 + %d 新种子) = %d 局 [%.0fs]' % (len(cands), len(pool), K, len(jobs), time.time() - t0))
    print('%-22s %7s %8s %6s' % ('成员', '总胜率', '均差', '同种子'))
    for r in rows[:15]:
        print('%-22s %6.1f%% %+8.0f %4d/%d' % (os.path.basename(r['cand'])[:22], 100 * r['winrate'], r['diff'], r['same_seed'], len(pool)))
    base = next((r for r in rows if r['cand'].endswith('106265997_s1.json')), None)
    if base: print('基带 feel the agi: 总胜率 %.1f%% 均差 %+.0f 同种子 %d/%d, 名次 #%d' % (100 * base['winrate'], base['diff'], base['same_seed'], len(pool), rows.index(base) + 1))
