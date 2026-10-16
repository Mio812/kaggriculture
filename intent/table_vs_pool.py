# -*- coding: utf-8 -*-
# 路线 × 对手带池 的前缀胜率表(0915 夜):每条路线在每个带的原局(种子/店序/席位)里坐对面席重放, 按带的前两店分组 ⇒ {prefix: {rid: [w, n, margin]}}。
#   用法: POOL=/mnt/d/kaggle/data/analysis/v43_pool ROUTES_FILE=... OUT=... NPROC=8 python intent/table_vs_pool.py
import os, sys, json, glob, time, array, collections, multiprocessing as mp
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/engine')
os.environ.setdefault('KG_CAPI_SO', '/home/mio/kaggriculture/engine_build/kg_capi.so')
POOL = os.environ.get('POOL', '/mnt/d/kaggle/data/analysis/v43_pool'); RF = os.environ.get('ROUTES_FILE', '/mnt/d/kaggle/data/index/routes_tetsutani_v4b.json'); OUT = os.environ.get('OUT', '/mnt/d/kaggle/data/index/table_v43pool_0915.json')
V = json.load(open(RF)); ROUTES = {int(k): v for k, v in V['routes'].items()}; NOSW = set(V.get('noswitch') or []); ES = int(V.get('endgame_step', 648)); ER = int(V.get('endgame_route', 2))
def full_route(rid): return ROUTES[rid] if (rid in NOSW or rid >= 13) else ROUTES[rid][:ES] + ROUTES[ER][ES:]
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
def work(args):
    import kglite
    lib, C = kglite.load(); REC = C['REC']; rid, files = args; out = []
    A = kglite.encode_tape(full_route(rid), 719, C)
    for f in files:
        P = json.load(open(f)); sp = int(P.get('seat', 0)); my = 1 - sp; shops = [(x[1] if isinstance(x, (list, tuple)) else x) for x in P['shops']]
        kglite.set_shop_schedule(shops); L = kglite.Lite(int(P['seed'])); B = kglite.encode_tape(P['tape'], 719, C)
        for t in range(719):
            a = array.array('i', A[t * REC:(t + 1) * REC]); b = array.array('i', B[t * REC:(t + 1) * REC])
            L.step_rec(a, b) if my == 0 else L.step_rec(b, a)
        m = (L.money(0), L.money(1)); kglite.set_shop_schedule([])
        out.append((rid, shops[0] + '|' + shops[1], m[my] - m[op] if False else m[my] - m[sp]))
    return out
if __name__ == '__main__':
    files = sorted(glob.glob(POOL + '/*.json')); t0 = time.time()
    with mp.Pool(int(os.environ.get('NPROC', '8'))) as pool: res = pool.map(work, [(rid, files) for rid in sorted(ROUTES)], chunksize=1)
    table = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0, 0.0]))
    for chunk in res:
        for rid, pre, mg in chunk:
            c = table[pre][str(rid)]; c[0] += 1 if mg > 0 else 0; c[1] += 1; c[2] += mg
    table = {pre: {rid: [w, n, m / max(1, n)] for rid, (w, n, m) in d.items()} for pre, d in table.items()}
    best = {pre: [r for r, _ in sorted(d.items(), key=lambda kv: (-kv[1][0] / kv[1][1], -kv[1][2]))[:5]] for pre, d in table.items()}
    json.dump({'prefix': table, 'best': best, 'pool': POOL, 'n_files': len(files)}, open(OUT, 'w'))
    tot = collections.Counter(); n = collections.Counter()
    for pre, d in table.items():
        for rid, (w, nn, m) in d.items(): tot[rid] += w; n[rid] += nn
    top = sorted(((tot[r] / n[r], r) for r in tot), reverse=True)[:12]
    print('done %d files x %d routes [%.0fs] | overall top: %s' % (len(files), len(ROUTES), time.time() - t0, [(r, round(x, 3)) for x, r in top]))
