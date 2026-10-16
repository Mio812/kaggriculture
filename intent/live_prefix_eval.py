# -*- coding: utf-8 -*-
# 活体对手的前缀表(0915 夜):录带池对反应式对手无效(录下的动作只在它原局语境有效, 换我方路线后 −45k/+22k 全是伪影),
#   所以对 V43 这类活体只能活打:每个前两店前缀, 候选 = 人群表前 3 + V43 自己的选择, 每候选 K 个未来店序 × 两席, 我方包 FORCE_ROUTE=候选 对 V43 活打。
#   用法: OPP=/home/mio/kaggriculture/dev/ext_ahmed43.py PKG=/home/mio/kaggriculture/dev/sub_vT7t6b_tet.py K=2 NPROC=8 python intent/live_prefix_eval.py
import os, sys, json, time, random, importlib.util, itertools, collections, multiprocessing as mp
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
OPP = os.environ['OPP']; PKG = os.environ.get('PKG', '/home/mio/kaggriculture/dev/sub_vT7t6b_tet.py'); K = int(os.environ.get('K', '2')); NPROC = int(os.environ.get('NPROC', '8')); TOPN = int(os.environ.get('TOPN', '3'))
OUT = os.environ.get('OUT', '/mnt/d/kaggle/data/index/live_prefix_v43_0915.json')
SHOPS = ['BAKERY', 'BRUNCH_SPOT', 'FARMERS_MARKET', 'ICE_CREAM_SHOP', 'PET_CAFE', 'PIZZA_SHOP', 'SMOOTHIE_SHOP', 'YARN_STORE']
V = json.load(open('/mnt/d/kaggle/data/index/routes_tetsutani_v6.json')); D = json.load(open('/mnt/d/kaggle/data/index/d6_table_0915b.json'))
INV = {int(v): int(k) for k, v in (V.get('v43_idmap') or {}).items()}; V43MAP = {int(v43): our for v43, our in ((int(k), int(v)) for k, v in (V.get('v43_idmap') or {}).items())}
S43 = {'|'.join(x['shops']): int(x['route']) for x in json.load(open('/mnt/d/kaggle/data/index/shops_v43_ahmed_decoded.json'))}
def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
def game(args):
    import kagsim
    pre, rid, k, seed, shops, my = args
    os.environ['VT7_FORCE_ROUTE'] = str(rid)
    A = load(PKG, 'pkg_%d' % rid); B = load(OPP, 'opp')
    for m in (A, B):
        try: m._state.clear()
        except Exception: pass
    kagsim.set_shop_schedule(shops); g = kagsim.Game(seed)
    for t in range(719):
        acts = {}
        for s in (0, 1):
            o = g.observe(s); o['step'] = t
            try: acts[s] = (A if s == my else B).agent(o, None)
            except Exception: acts[s] = {'farmer': ['PASS'], 'hands': [], 'market': []}
        g.step(acts[0], acts[1])
    f = g.observe(0)['farms']; kagsim.set_shop_schedule([])
    return (pre, rid, f[my]['money'] - f[1 - my]['money'])
if __name__ == '__main__':
    rng = random.Random(1015); jobs = []; idx = 0
    for a, b in itertools.product(SHOPS, SHOPS):
        pre = a + '|' + b; tb = D['prefix'][pre]
        cands = [int(r) for r, _ in sorted(tb.items(), key=lambda kv: -kv[1][0] / kv[1][1])[:TOPN]]
        v43 = S43.get(pre); v43_our = V43MAP.get(v43, v43 if (v43 is not None and v43 < 13) else None)
        if v43_our is not None and v43_our not in cands: cands.append(v43_our)
        for rid in cands:
            for k in range(K):
                shops = [a, b] + [rng.choice(SHOPS) for _ in range(6)]; seed = 4000001 + idx
                for my in (0, 1): jobs.append((pre, rid, k, seed, shops, my))
                idx += 1
    t0 = time.time()
    with mp.Pool(NPROC) as pool: res = pool.map(game, jobs, chunksize=1)
    agg = collections.defaultdict(lambda: [0, 0, 0.0])
    for pre, rid, mg in res:
        c = agg[(pre, rid)]; c[0] += 1 if mg > 0 else 0; c[1] += 1; c[2] += mg
    table = collections.defaultdict(dict)
    for (pre, rid), (w, n, m) in agg.items(): table[pre][str(rid)] = [w, n, m / n]
    best = {}
    for pre, d in table.items():
        best[pre] = sorted(d.items(), key=lambda kv: (-kv[1][0] / kv[1][1], -kv[1][2]))
    json.dump({'prefix': dict(table), 'best': {p: [r for r, _ in v] for p, v in best.items()}, 'games': len(res)}, open(OUT, 'w'))
    tot_w = sum(v[0] for v in agg.values()); tot_n = sum(v[1] for v in agg.values())
    print('live prefix eval vs %s: %d games [%.0fs] | overall our win %.1f%%' % (os.path.basename(OPP), tot_n, time.time() - t0, 100.0 * tot_w / tot_n))
    for pre in sorted(table):
        row = best[pre]; print('  %-32s ' % pre + '  '.join('r%s %d/%d %+.0f' % (r, v[0], v[1], v[2]) for r, v in row))
