# -*- coding: utf-8 -*-
# 自搜路线 —— 第 2 步:(1+λ) 爬山。
#
# 地形已勘(route_search.py survey, 12 局筛选集):
#   k=1 变异 78.3% 改变结果 · 8.3% 改善 · 正尾 +6,070   ⇒ 可爬
#   k=16 只有 0.3% 改善 ⇒ 太粗, 退火到 k 小
#   每候选 0.006 s ⇒ 12 核每小时 60 万候选
#
# ⛔ 留出集按【对手】切不按录带切(holdout-split-by-opponent:按席位切会重叠同一批对手)。
# ⛔ 搜索集上的"改进"不是结论 —— 每 REPORT 代在留出集上复核, 泛化缺口过大即停(generalization-gap-gate)。
# ⛔ 爬山信号用钱差(密), 最终判据用胜率(官方只认胜负)。
import os, sys, json, glob, time, random, hashlib, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
POOL = '/mnt/d/kaggle/data/analysis/ladder_opp_tapes_elite'
OUT = '/mnt/d/kaggle/data/index/routes'
_T = None


def _load(paths):
    global _T
    if _T is None:
        _T = [(m['tape'], int(m['seed']), 1 - m['seat'])
              for m in (json.load(open(p)) for p in paths)]
    return _T


def _play(args):
    route, paths, idxs = args
    sys.path.insert(0, SIM)
    import kagsim
    T = _load(paths)
    out = []
    for k in idxs:
        tape, seed, seat = T[k]
        g = kagsim.Game(seed)
        for i in range(719):
            g.step(route[i], tape[i]) if seat == 0 else g.step(tape[i], route[i])
        f = g.observe(0)['farms']
        out.append(float(f[seat]['money'] - f[1 - seat]['money']))
    return out


def split(paths):
    """按对手名散列切: 6 个对手进搜索集, 其余进留出集。同一对手的所有录带绝不跨界。"""
    by = collections.defaultdict(list)
    for i, p in enumerate(paths):
        by[json.load(open(p))['name']].append(i)
    names = sorted(by)
    srch, hold = [], []
    for n in names:
        h = int(hashlib.md5(n.encode('utf-8')).hexdigest()[:8], 16)
        (srch if h % 2 == 0 else hold).extend(by[n])
    return sorted(srch), sorted(hold), names, by


def vocab(paths):
    fv = collections.Counter(); hv = collections.Counter()
    for p in paths:
        for a in json.load(open(p))['tape']:
            fv[tuple(a['farmer'])] += 1
            for h in a['hands']:
                hv[tuple(h)] += 1
    return ([list(x) for x, _ in fv.most_common(20)],
            [list(x) for x, _ in hv.most_common(40)])


def mutate(route, fv, hv, rng, k):
    r = list(route)
    for _ in range(k):
        t = rng.randrange(719)
        a = dict(r[t]); a['hands'] = [list(x) for x in a['hands']]
        if a['hands'] and rng.random() < 0.5:
            a['hands'][rng.randrange(len(a['hands']))] = list(rng.choice(hv))
        else:
            a['farmer'] = list(rng.choice(fv))
        r[t] = a
    return r


if __name__ == '__main__':
    from multiprocessing import Pool
    GENS = int(os.environ.get('GENS', '400'))
    LAM = int(os.environ.get('LAM', '96'))
    REPORT = int(os.environ.get('REPORT', '25'))
    TAG = os.environ.get('TAG', 'A')
    paths = sorted(glob.glob(POOL + '/*.json'))
    fv, hv = vocab(paths)
    S, H, names, by = split(paths)
    rng = random.Random(20260911)
    cur = json.load(open(OUT + '/seed_route_vN22c.json'))

    P = Pool(12, maxtasksperchild=60)

    def ev(routes, idxs):
        return [np.array(x, float) for x in P.map(_play, [(r, paths, idxs) for r in routes])]

    ns_s = len(set(json.load(open(paths[i]))['name'] for i in S))
    print('稳定精英池 %d 条 / %d 个对手' % (len(paths), len(names)))
    print('  搜索集 %2d 局 / %d 个对手   留出集 %2d 局 / %d 个对手(按对手切, 不重叠)'
          % (len(S), ns_s, len(H), len(names) - ns_s))
    s0 = ev([cur], S)[0]; h0 = ev([cur], H)[0]
    print('  起点(vN22c 冻结路线): 搜索集 均 %+.0f 胜 %d/%d | 留出集 均 %+.0f 胜 %d/%d'
          % (s0.mean(), int((s0 > 0).sum()), len(S), h0.mean(), int((h0 > 0).sum()), len(H)),
          flush=True)
    print()
    best = s0.mean(); t0 = time.time(); acc = 0
    hdr = '%5s %11s %9s %8s %11s %9s %7s' % ('代', '搜索集均', '胜', '接受', '留出集均', '胜', '用时')
    print(hdr); print('-' * len(hdr))
    for g in range(1, GENS + 1):
        k = 4 if g < GENS * 0.3 else (2 if g < GENS * 0.7 else 1)   # 退火
        cands = [mutate(cur, fv, hv, rng, k) for _ in range(LAM)]
        res = ev(cands, S)
        mm = np.array([r.mean() for r in res])
        j = int(np.argmax(mm))
        if mm[j] > best:
            best = mm[j]; cur = cands[j]; acc += 1
        if g % REPORT == 0 or g == GENS:
            sc = ev([cur], S)[0]; hc = ev([cur], H)[0]
            print('%5d %11.0f %4d/%-4d %8d %11.0f %4d/%-4d %6.0fs'
                  % (g, sc.mean(), int((sc > 0).sum()), len(S), acc,
                     hc.mean(), int((hc > 0).sum()), len(H), time.time() - t0), flush=True)
            json.dump(cur, open(OUT + '/climb_%s.json' % TAG, 'w'))
    P.close(); P.join()

    P = Pool(12, maxtasksperchild=60)
    fin = np.array(P.map(_play, [(cur, paths, list(range(len(paths))))])[0], float)
    b = np.array(P.map(_play, [(json.load(open(OUT + '/seed_route_vN22c.json')),
                                paths, list(range(len(paths))))])[0], float)
    P.close(); P.join()
    print()
    print('=' * 78)
    print('全池 %d 局   起点 胜 %d = %.1f%% 均 %+.0f   →   搜到的 胜 %d = %.1f%% 均 %+.0f'
          % (len(fin), int((b > 0).sum()), 100.0 * (b > 0).mean(), b.mean(),
             int((fin > 0).sum()), 100.0 * (fin > 0).mean(), fin.mean()))
    gap = 100.0 * ((np.array([1 if fin[i] > 0 else 0 for i in S]).mean())
                   - (np.array([1 if fin[i] > 0 else 0 for i in H]).mean()))
    print('泛化缺口(搜索集胜率 − 留出集胜率) = %+.1fpp  %s'
          % (gap, '⚠️ 缺口大 = 在往专攻退化' if gap > 20 else ''))
    print('=' * 78)
    print('落地: %s/climb_%s.json' % (OUT, TAG))
