# -*- coding: utf-8 -*-
# 族矩阵增量更新(日更链 2b):基带所属开局族(h144)里凡不在现有矩阵里的去重成员 → 对全池(原生席位)× 同一组 K 种子补算, 追加落地。
# 种子公式与池定义直接复用 intent/tape_matrix.py, 保证跨天可比;池列若变了(池被重建)就拒绝增量, 要求整表重算。
# 用法: python intent/fam_matrix_update.py <base tape> <matrix json>
import os, sys, json, time, hashlib
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/intent')
import tape_matrix as TM
import numpy as np
IDX = '/mnt/d/kaggle/data/index'
AN = '/mnt/d/kaggle/data/analysis'


def prefix_hash(tape, n):
    h = hashlib.md5()
    for a in tape[:n]:
        ops = [a.get('farmer') or ['PASS']] + list(a.get('hands') or [])
        h.update(('|'.join(','.join(str(x) for x in (o or ['PASS'])) for o in ops)).encode())
        h.update(b';')
    return h.hexdigest()[:16]


if __name__ == '__main__':
    from multiprocessing import Pool
    import glob
    base_file, matrix_path = sys.argv[1], sys.argv[2]
    K = int(os.environ.get('K', '4'))
    SEEDS = [1000003 + 7919 * (i + 6000) for i in range(K)]
    pool_files = []
    for d in ('ladder_opp_tapes_top100', 'ladder_opp_tapes_elite'):
        for f in sorted(glob.glob(os.path.join(AN, d, '*.json'))):
            j = json.load(open(f))
            if j.get('seat') is not None and len(j.get('tape') or []) >= 719:
                pool_files.append(f)
    M = json.load(open(matrix_path)) if os.path.exists(matrix_path) else []
    have = {r['cand'] for r in M}
    if M:
        old_pool = {p for p, _w, _d in M[0]['per']}
        cur_pool = {os.path.basename(p) for p in pool_files}
        if old_pool != cur_pool:      # 精英池按设计每日滚动(daily_top 第 4 步重建)⇒ 列变了就整表重算(712 × 137 × 4 ≈ 5 min), 旧表留 .prevpool
            print('池列变了(矩阵 %d 条 vs 当前池 %d 条, 交集 %d):整表重算' % (len(old_pool), len(cur_pool), len(old_pool & cur_pool)), flush=True)
            os.replace(matrix_path, matrix_path + '.prevpool')
            M = []
            have = set()
    fam = prefix_hash(json.load(open(base_file))['tape'], 144)
    rank = json.load(open(IDX + '/tape_rank_all.json'))
    fam_all = [r['file'] for r in rank if r.get('h144') == fam]
    todo = [f for f in fam_all if f not in have and os.path.exists(f)]
    print('族 %s:去重成员 %d, 矩阵已有 %d, 待补算 %d(× 池 %d × %d 种子)' % (fam, len(fam_all), len(have), len(todo), len(pool_files), K), flush=True)
    t0 = time.time()
    if todo:
        P = Pool(12, maxtasksperchild=50)
        jobs = [(c, p, s) for c in todo for p in pool_files for s in SEEDS]
        res = P.map(TM._g, jobs, chunksize=16)
        P.close()
        P.join()
        k = 0
        new_rows = []
        for c in todo:
            wins = 0
            diffs = []
            per = []
            for p in pool_files:
                w = 0
                d = []
                for s in SEEDS:
                    me, op = res[k]
                    k += 1
                    w += me > op
                    d.append(me - op)
                wins += w
                diffs += d
                per.append((os.path.basename(p), w, float(np.mean(d))))
            n = len(pool_files) * K
            new_rows.append(dict(cand=c, winrate=wins / n, diff=float(np.mean(diffs)), per=per))
        M += new_rows
        M.sort(key=lambda r: -r['winrate'])
        if os.path.exists(matrix_path):
            os.replace(matrix_path, matrix_path + '.bak')
        json.dump(M, open(matrix_path, 'w'), ensure_ascii=False)
        meta = {r['file']: r for r in rank}
        print('新成员前 8(池胜率 / 均钱差 / 队伍 / 日期):')
        for r in sorted(new_rows, key=lambda r: -r['winrate'])[:8]:
            m = meta.get(r['cand'], {})
            print('   %-22s %6.1f%% %+8.0f  %-16s %s' % (os.path.basename(r['cand'])[:22], 100 * r['winrate'], r['diff'], (m.get('name') or '')[:16], m.get('day')))
    rk = sorted(range(len(M)), key=lambda i: -M[i]['winrate'])
    pos = {M[i]['cand']: n for n, i in enumerate(rk)}
    print('矩阵现有 %d 行;基带 %s 族内名次 #%s  [%.0fs]' % (len(M), os.path.basename(base_file), pos.get(base_file, '?'), time.time() - t0))
