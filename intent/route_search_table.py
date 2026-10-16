# -*- coding: utf-8 -*-
# 经验最佳应对路线表(0914):对每个 d6 前两店组合, 用 kagsim 精确对打:B = vT7d 强制路线 r(13 条)vs A = vT7d 旧表路线, K 种子 × 两席, 取胜场/均差最优的 r;
#   只有 胜场 ≥ WIN_MIN 且均差 > 0 才改选, 否则保留旧表。输出 index/route_table_emp.json + 全矩阵 reports/route_search_table.json。
import os, sys, json, collections, time
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
ROUTES_FILE = os.environ.get('ROUTES_FILE', '/mnt/d/kaggle/data/index/routes_tetsutani.json'); os.environ['ROUTES_FILE'] = ROUTES_FILE
R = json.load(open(ROUTES_FILE)); OLD = {tuple(k.split('|')): int(v) for k, v in R['table'].items()}; NR = len(R['routes'])
SEEDS = json.load(open('/mnt/d/kaggle/data/index/shop_seeds.json'))
K = int(os.environ.get('K', '6')); WIN_MIN = int(os.environ.get('WIN_MIN', '9'))
base = {'VT7_SELL_FIRST': '1', 'VT7_SELL_LEAD': '1', 'VT7_LEAD_N': '8', 'VT7_LEAD_XDRAIN': '1'}
_AG = {}


def load(force):
    if force in _AG: return _AG[force]
    import grand_arena as GA
    for k in list(os.environ):
        if k.startswith('VT7_'): os.environ.pop(k)
    os.environ.update(base)
    if force is not None: os.environ['VT7_FORCE_ROUTE'] = str(force)
    _AG[force] = GA.load_agent('/mnt/d/kaggle/kaggriculture/dev_vT7.py', 'rs%s' % force); return _AG[force]


def game(args):
    key, r, seed, seat = args
    import kagsim
    A = load(None); B = load(r)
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
    for key, seeds in SEEDS.items():
        for r in range(NR):
            for seed in seeds[:K]:
                for seat in (0, 1): jobs.append((key, r, seed, seat))
    print('组合 %d × 路线 %d × 种子 %d × 两席 = %d 局' % (len(SEEDS), NR, K, len(jobs)), flush=True)
    t0 = time.time(); P = Pool(int(os.environ.get('NPROC', '8')), maxtasksperchild=200)
    res = P.map(game, jobs, chunksize=8); P.close(); P.join()
    print('[%.0fs]' % (time.time() - t0))
    agg = collections.defaultdict(lambda: collections.defaultdict(list))
    for key, r, seed, seat, mb, ma in res: agg[key][r].append(mb - ma)
    new = {}; rows = []
    for key in sorted(agg):
        s1, s2 = key.split('|'); old = OLD.get((s1, s2), 0)
        stats = {r: (sum(1 for d in v if d > 0), sum(v) / len(v), len(v)) for r, v in agg[key].items()}
        best = max(stats, key=lambda r: (stats[r][0], stats[r][1]))
        w, m, n = stats[best]
        pick = best if (best != old and w >= WIN_MIN and m > 0) else old
        new[key] = pick
        rows.append('%-32s 旧 %2d(胜 %2d/%2d 均差 %+6.0f) 最优 %2d(胜 %2d/%2d 均差 %+6.0f) ⇒ 取 %2d %s' % (key, old, stats[old][0], stats[old][2], stats[old][1], best, w, n, m, pick, '*' if pick != old else ''))
    json.dump({'table': new, 'method': 'kagsim mirror vs old-table vT7d, K=%d seeds x 2 seats, change if wins>=%d and mean>0' % (K, WIN_MIN), 'source': 'intent/route_search_table.py 0914'}, open('/mnt/d/kaggle/data/index/route_table_emp.json', 'w'))
    json.dump({k: {str(r): v for r, v in d.items()} for k, d in agg.items()}, open('/mnt/d/kaggle/data/reports/route_search_table.json', 'w'))
    print('\n'.join(rows)); print('改选 %d/%d 组合' % (sum(1 for k in new if new[k] != OLD.get(tuple(k.split('|')), 0)), len(new)))
