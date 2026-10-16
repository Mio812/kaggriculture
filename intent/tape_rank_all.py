# -*- coding: utf-8 -*-
# 全量录带分级排名(USER 0909:「有那么多数据, 筛选顶尖的用全」):
#   输入 tapes_all/*.json(双席 719 步 + 开店序列);去重(动作流 md5);
#   第一级:全部候选 vs 小池(POOL_N 条最强池带, K1 种子)→ 取前 TOP1;第二级:前 TOP1 vs 全池(K2 种子)。
#   落地 /mnt/d/kaggle/data/index/tape_rank_all.json(含族哈希、开店序列、两级成绩)。
import os, sys, json, glob, time, hashlib, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
sys.path.insert(0, SIM)
import kagsim
AN = '/mnt/d/kaggle/data/analysis'
IDX = '/mnt/d/kaggle/data/index'
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
_CACHE = {}


def _tape(f):
    if f not in _CACHE:
        _CACHE[f] = json.load(open(f))
    return _CACHE[f]


def _g(args):
    cand, pool, seed = args
    C = _tape(cand)['tape']
    Pj = _tape(pool)
    Pt = Pj['tape']
    sp = int(Pj.get('seat', 0))
    g = kagsim.Game(int(seed))
    for i in range(719):
        a = C[i] if i < len(C) else PASS
        b = Pt[i] if i < len(Pt) else PASS
        if sp == 0:
            g.step(b, a)
        else:
            g.step(a, b)
    f = g.observe(0)['farms']
    return float(f[1 - sp]['money']), float(f[sp]['money'])


def tape_hash(tape, n=719):
    h = hashlib.md5()
    for a in tape[:n]:
        h.update(json.dumps(a, sort_keys=True, separators=(',', ':')).encode())
    return h.hexdigest()[:16]


def opening_hash(tape, n=144):
    h = hashlib.md5()
    for a in tape[:n]:
        ops = [a.get('farmer') or ['PASS']] + list(a.get('hands') or [])
        h.update(('|'.join(','.join(str(x) for x in (o or ['PASS'])) for o in ops)).encode())
        h.update(b';')
    return h.hexdigest()[:16]


def run_stage(P, cands, pool, seeds):
    jobs = [(c, p, s) for c in cands for p in pool for s in seeds]
    res = P.map(_g, jobs, chunksize=32)
    out = {}
    k = 0
    for c in cands:
        w = 0
        d = []
        for p in pool:
            for s in seeds:
                me, op = res[k]
                k += 1
                w += me > op
                d.append(me - op)
        out[c] = (w / float(len(pool) * len(seeds)), float(np.mean(d)))
    return out


if __name__ == '__main__':
    from multiprocessing import Pool
    t0 = time.time()
    files = sorted(glob.glob(os.path.join(AN, 'tapes_all', '*.json')))
    meta = {}
    uniq = {}
    for f in files:
        try:
            j = _tape(f)
        except Exception:
            continue
        if len(j.get('tape') or []) < 719 or j.get('seat') is None:
            continue
        th = tape_hash(j['tape'])
        meta[f] = dict(name=j.get('name'), seat=j['seat'], day=j.get('day'), bank=j.get('bank'), opp_bank=j.get('opp_bank'),
                       min_score=j.get('min_score'), shops=j.get('shops'), h144=opening_hash(j['tape']), thash=th)
        uniq.setdefault(th, f)
    cands = sorted(uniq.values())
    print('录带 %d 条, 去重后 %d 条  [%.0fs]' % (len(files), len(cands), time.time() - t0), flush=True)
    # 小池 = 当前池(前 100 + elite 有席位的)里矩阵成绩最好的 POOL_N 条
    # 参考小池冻结(0909):日更要跨天可比, 小池不能每天换;首日从矩阵取前 POOL_N 条落地, 之后只读
    ref_path = IDX + '/ref_pool_small.json'
    if not os.path.exists(ref_path):
        M = json.load(open(IDX + '/tape_matrix.json'))
        json.dump([r['cand'] for r in M[:int(os.environ.get('POOL_N', '40'))]], open(ref_path, 'w'))
    pool_small = json.load(open(ref_path))
    K1 = int(os.environ.get('K1', '2'))
    pool_sig = hashlib.md5(json.dumps(sorted(os.path.basename(p) for p in pool_small)).encode()).hexdigest()[:12] + '|K1=%d' % K1
    cache_path = IDX + '/rank_cache_s1.json'
    cache1 = json.load(open(cache_path)) if os.path.exists(cache_path) else {}
    if cache1.get('_sig') != pool_sig:        # 小池或种子数变了 ⇒ 一级缓存整体作废
        print('一级缓存签名不符(%s vs %s), 作废重算' % (cache1.get('_sig'), pool_sig), flush=True)
        cache1 = {'_sig': pool_sig}
    pool_full = []
    for d in ('ladder_opp_tapes_top100', 'ladder_opp_tapes_elite'):
        for f in sorted(glob.glob(os.path.join(AN, d, '*.json'))):
            j = _tape(f)
            if j.get('seat') is not None and len(j.get('tape') or []) >= 719:
                pool_full.append(f)
    K2 = int(os.environ.get('K2', '4'))
    TOP1 = int(os.environ.get('TOP1', '200'))
    S1 = [1000003 + 7919 * (i + 7000) for i in range(K1)]
    S2 = [1000003 + 7919 * (i + 6000) for i in range(K2)]
    P = Pool(12, maxtasksperchild=400)
    todo = [c for c in cands if meta[c]['thash'] not in cache1]
    st1 = run_stage(P, todo, pool_small, S1) if todo else {}
    for c in todo:
        cache1[meta[c]['thash']] = list(st1[c])
    json.dump(cache1, open(cache_path, 'w'))
    st1 = {c: tuple(cache1[meta[c]['thash']]) for c in cands}
    print('一级缓存命中 %d / 新算 %d' % (len(cands) - len(todo), len(todo)), flush=True)
    order1 = sorted(cands, key=lambda c: (-st1[c][0], -st1[c][1]))
    print('第一级(%d 候选 × %d 池 × %d 种子)完成 [%.0fs]' % (len(cands), len(pool_small), K1, time.time() - t0), flush=True)
    top = order1[:TOP1]
    st2 = run_stage(P, top, pool_full, S2)
    P.close()
    P.join()
    order2 = sorted(top, key=lambda c: (-st2[c][0], -st2[c][1]))
    print('第二级(%d 候选 × %d 池 × %d 种子)完成 [%.0fs]' % (len(top), len(pool_full), K2, time.time() - t0), flush=True)
    print('%-22s %-16s 席 %-10s %5s | 一级胜率 | 二级胜率  均差 | 族' % ('录带', '队伍', '日期', '原bank'))
    for c in order2[:40]:
        m = meta[c]
        print('%-22s %-16s %d %-10s %5.0f | %6.1f%% | %6.1f%% %+7.0f | %s' % (os.path.basename(c)[:22], (m['name'] or '')[:16], m['seat'], m['day'], (m['bank'] or 0) / 1000.0,
              100 * st1[c][0], 100 * st2[c][0], st2[c][1], m['h144'][:8]))
    rows = [dict(file=c, **meta[c], s1=st1[c], s2=st2.get(c)) for c in order1]
    json.dump(rows, open(IDX + '/tape_rank_all.json', 'w'), ensure_ascii=False)
    fam = collections.Counter(meta[c]['h144'] for c in cands)
    print('开局族(去重后):%d 个;最大 %s' % (len(fam), fam.most_common(5)))
    print('[%.0fs] 落地 tape_rank_all.json' % (time.time() - t0))
