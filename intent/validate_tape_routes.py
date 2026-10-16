# -*- coding: utf-8 -*-
# 验证录带候选路线:对每个店序组合的每条候选整局录带 r, 镜像 B = vT7d 强制 r(录带路线文件)vs A = vT7d 旧表(旧路线文件), K 种子 × 两席;
#   接受条件 胜 ≥ WIN_MIN 且均差 > 0 ⇒ 写 routes_tetsutani_v2.json(录带路线文件 + 新表)。
import os, sys, json, collections, time
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
OLDF = '/mnt/d/kaggle/data/index/routes_tetsutani.json'; TAPF = '/mnt/d/kaggle/data/index/routes_tetsutani_tapes.json'
RT = json.load(open(TAPF)); CANDS = RT['tape_cands']; OLD = RT['table']
SEEDS = json.load(open('/mnt/d/kaggle/data/index/shop_seeds.json'))
K = int(os.environ.get('K', '6')); WIN_MIN = int(os.environ.get('WIN_MIN', '9'))
base = {'VT7_SELL_FIRST': '1', 'VT7_SELL_LEAD': '1', 'VT7_LEAD_N': '8', 'VT7_LEAD_XDRAIN': '1'}
_AG = {}


def load(tag, routes_file, force):
    if tag in _AG: return _AG[tag]
    import grand_arena as GA
    for k in list(os.environ):
        if k.startswith('VT7_'): os.environ.pop(k)
    os.environ.update(base); os.environ['ROUTES_FILE'] = routes_file
    if force is not None: os.environ['VT7_FORCE_ROUTE'] = str(force)
    _AG[tag] = GA.load_agent('/mnt/d/kaggle/kaggriculture/dev_vT7.py', 'vt_%s' % tag); return _AG[tag]


def game(args):
    key, r, seed, seat = args
    import kagsim
    A = load('A', OLDF, None); B = load('B%d' % r, TAPF, r)
    g = kagsim.Game(seed)
    for t in range(719):
        oa = g.observe(1 - seat); ob = g.observe(seat)
        a = A.agent(oa); b = B.agent(ob)
        g.step(b, a) if seat == 0 else g.step(a, b)
    f = g.observe(0)['farms']
    return key, r, seed, seat, float(f[seat]['money']), float(f[1 - seat]['money'])


if __name__ == '__main__':
    from multiprocessing import Pool
    jobs = []
    for key, metas in CANDS.items():
        for m in metas:
            for seed in SEEDS.get(key, [])[:K]:
                for seat in (0, 1): jobs.append((key, int(m['id']), seed, seat))
    print('候选 %d 条 × 种子 ≤%d × 两席 = %d 局' % (sum(len(v) for v in CANDS.values()), K, len(jobs)), flush=True)
    t0 = time.time(); P = Pool(int(os.environ.get('NPROC', '8')), maxtasksperchild=100)
    res = P.map(game, jobs, chunksize=4); P.close(); P.join(); print('[%.0fs]' % (time.time() - t0))
    agg = collections.defaultdict(lambda: collections.defaultdict(list))
    for key, r, seed, seat, mb, ma in res: agg[key][r].append(mb - ma)
    new = dict(OLD); rows = []
    for key in sorted(agg):
        old = OLD.get(key, 0)
        stats = {r: (sum(1 for d in v if d > 0), sum(v) / len(v), len(v)) for r, v in agg[key].items()}
        best = max(stats, key=lambda r: (stats[r][0], stats[r][1])); w, m, n = stats[best]
        pick = best if (w >= WIN_MIN and m > 0) else old
        new[key] = pick
        rows.append('%-32s 旧 %2d → 候选 %s ⇒ 取 %2d %s' % (key, old, ' '.join('%d(胜%d/%d 均差%+.0f)' % (r, stats[r][0], stats[r][2], stats[r][1]) for r in sorted(stats)), pick, '*' if pick != old else ''))
    R2 = dict(RT); R2['table'] = new; R2['tape_validation'] = {k: {str(r): v for r, v in d.items()} for k, d in agg.items()}
    json.dump(R2, open('/mnt/d/kaggle/data/index/routes_tetsutani_v2.json', 'w'))
    print('\n'.join(rows)); print('改选 %d/%d 组合 → routes_tetsutani_v2.json' % (sum(1 for k in new if new[k] != OLD.get(k, 0)), len(new)))
