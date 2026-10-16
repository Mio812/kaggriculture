# -*- coding: utf-8 -*-
# 镜像局实验(0914):人群顶端 57.8% 是同一血统 ⇒ 高分段常遇「自己打自己」。问:同种子下 vT7(店序表路线 r*) vs vT7(强制路线 r), 谁赢?席位偏置多大?
#   输出每条 r 对 r* 的胜率/均差(两席各半), 以及 r*=r 的纯镜像局席位胜率。用法: NSEEDS=40 NPROC=8 python intent/vt7_mirror.py
import os, sys, json, time
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
AG = '/mnt/d/kaggle/kaggriculture/dev_vT7.py'
_M = {}


B_ENV = dict(kv.split('=', 1) for kv in os.environ.get('B_ENV', '').split(',') if '=' in kv)   # 只加在强制方(B)身上的开关, 如 VT7_SELL_FIRST=1
A_ENV = dict(kv.split('=', 1) for kv in os.environ.get('A_ENV', '').split(',') if '=' in kv)   # 加在店序表方(A)身上的开关(模拟带外壳的血统对手)


def load(force):
    # force None = A(店序表, 无外壳);'table' = B 用店序表但带 B_ENV;整数 = B 强制路线(带 B_ENV)
    if force not in _M:
        import grand_arena as GA
        if force is None or force == 'table': os.environ.pop('VT7_FORCE_ROUTE', None)
        else: os.environ['VT7_FORCE_ROUTE'] = str(force)
        for k in ('VT7_SELL_FIRST', 'VT7_SELL_LEAD', 'VT7_SHED_GUARD'): os.environ.pop(k, None)
        for k, v in (B_ENV if force is not None else A_ENV).items(): os.environ[k] = v
        _M[force] = GA.load_agent(os.environ.get('B_AGENT', AG) if force is not None else os.environ.get('A_AGENT', AG), 'mir_%s' % force)   # A_AGENT/B_AGENT: 用打包文件当 A/B
    return _M[force]


def one(args):
    r, seed, seat = args           # seat = 强制方的席位
    import kagsim
    A = load(None); B = load(r)
    g = kagsim.Game(int(seed)); shops = None
    for i in range(719):
        oa = g.observe(1 - seat); ob = g.observe(seat)
        if i == 144: shops = tuple(list((oa.get('town') or {}).get('unlocked_shops') or [])[:2])
        a = A.agent(oa); b = B.agent(ob)
        if seat == 0: g.step(b, a)
        else: g.step(a, b)
    f = g.observe(0)['farms']
    return r, seed, seat, shops, float(f[seat]['money']), float(f[1 - seat]['money'])


if __name__ == '__main__':
    from multiprocessing import Pool
    N = int(os.environ.get('NSEEDS', '40'))
    seeds = [2000003 + 104729 * i for i in range(N)]
    routes = [('table' if x == 'table' else int(x)) for x in os.environ.get('ROUTES', ','.join(str(i) for i in range(13))).split(',')]
    jobs = [(r, s, seat) for r in routes for s in seeds for seat in (0, 1)]
    P = Pool(int(os.environ.get('NPROC', '8')), maxtasksperchild=100); t0 = time.time()
    res = P.map(one, jobs, chunksize=4); P.close(); P.join()
    R = json.load(open(os.environ['ROUTES_FILE'])); TABLE = {tuple(k.split('|')): int(v) for k, v in R['table'].items()}
    print('%d 局 [%.0fs]  (r* = 店序表路线;每行 = 强制 r 的一方 vs 店序表方, 两席各 %d 种子)' % (len(res), time.time() - t0, N))
    print('A_ENV=%s B_ENV=%s' % (A_ENV, B_ENV)); print('%5s %8s %8s %10s | %8s %8s | %8s %8s' % ('r', 'r=r*局', 'B胜', '(席0/席1)', 'r≠r*局', 'B胜', '均差', 'B方钱'))
    by = {}
    for r, s, seat, shops, mb, ma in res:
        by.setdefault(r, []).append((s, seat, shops, mb, ma))
    for r in routes:
        rows = by[r]; same = [x for x in rows if r == 'table' or TABLE.get(x[2], 0) == r]; diff = [x for x in rows if not (r == 'table' or TABLE.get(x[2], 0) == r)]
        sw = sum(1 for x in same if x[3] > x[4]); s0 = sum(1 for x in same if x[1] == 0 and x[3] > x[4]); s1 = sum(1 for x in same if x[1] == 1 and x[3] > x[4])
        n0 = sum(1 for x in same if x[1] == 0); n1 = len(same) - n0
        dw = sum(1 for x in diff if x[3] > x[4]); dd = sum(x[3] - x[4] for x in diff) / max(1, len(diff)); dm = sum(x[3] for x in diff) / max(1, len(diff))
        sd = sum(x[3] - x[4] for x in same) / max(1, len(same)); ties = sum(1 for x in same if x[3] == x[4])
        print('%5s %8d %8d %10s 平%d 均差%+.0f | %8d %8d | %+8.0f %8.0f' % (r, len(same), sw, '%d/%d,%d/%d' % (s0, n0, s1, n1), ties, sd, len(diff), dw, dd, dm))
    json.dump([list(x) for x in res], open('/mnt/d/kaggle/data/reports/vt7_mirror.json', 'w'))
