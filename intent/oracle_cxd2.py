# -*- coding: utf-8 -*-
# 0926 对手影子副本 · 第 0 步(上限实验):本地对局里每一步先算出对手的真实市场单, 塞进我方底盘 CXD 层的对手模型(ns['_CXD_MODELS']),
#   其余不变 ⇒ 测「完美预测对手卖单」时 CXD 最优应对排单能带来多少胜率(上限小就放弃整条线)。
#   网格与记录格式同 record_live_pool.py(对手视角 bank/opp_bank/won), 可直接与 selfm_g*_h28 逐局配对。
#   用法: OPP=<对手> OUT=<目录> NAME=<名> GRID_SEED=924 SEED0=4000001 K=2 NPROC=8 python intent/oracle_cxd.py <我方包>
import os, sys, json, random, itertools, importlib.util, multiprocessing as mp, time
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
OUR = sys.argv[1]; OPP = os.environ['OPP']; OUT = os.environ['OUT']; NAME = os.environ.get('NAME', 'oracle')
K = int(os.environ.get('K', '2')); NPROC = int(os.environ.get('NPROC', '8'))
SHOPS = ['BAKERY', 'BRUNCH_SPOT', 'FARMERS_MARKET', 'ICE_CREAM_SHOP', 'PET_CAFE', 'PIZZA_SHOP', 'SMOOTHIE_SHOP', 'YARN_STORE']
def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
def game(args):
    import kagsim
    idx, seed, shops, opp_seat = args
    fn = os.path.join(OUT, 'live_%s_%03d_s%d.json' % (NAME, idx, opp_seat))
    if os.path.exists(fn): return fn
    me = 1 - opp_seat
    A = load(OUR, 'ours'); B = load(OPP, 'opp')
    for m in (A, B):
        try: m._state.clear()
        except Exception: pass
    kagsim.set_shop_schedule(shops); g = kagsim.Game(seed); injected = 0
    for t in range(719):
        ob = g.observe(opp_seat); ob['step'] = t
        try: ab = B.agent(ob, None)
        except Exception: ab = {'farmer': ['PASS'], 'hands': [], 'market': []}
        ns = (getattr(A, '_HY', None) or {}).get('ns'); _shd = getattr(A, '_SH', None)
        if ns is not None and '_CXD_MODELS' in ns:
            mk = [list(o) for o in (ab.get('market') or []) if o]
            ns['_CXD_MODELS'][:] = [mk] if mk else []; injected += 1 if mk else 0
            if _shd is not None: _shd['pred_mk'] = mk if mk else None
        oa = g.observe(me); oa['step'] = t
        try: aa = A.agent(oa, None)
        except Exception: aa = {'farmer': ['PASS'], 'hands': [], 'market': []}
        acts = {me: aa, opp_seat: ab}
        g.step(acts[0], acts[1])
    f = g.observe(0)['farms']; kagsim.set_shop_schedule([])
    rec = {'ep': 'live_%s_%03d' % (NAME, idx), 'seed': seed, 'name': NAME, 'seat': opp_seat, 'bank': f[opp_seat]['money'], 'opp_bank': f[me]['money'],
           'won': int(f[opp_seat]['money'] > f[me]['money']), 'shops': shops, 'injected_steps': injected}
    json.dump(rec, open(fn + '.tmp', 'w')); os.replace(fn + '.tmp', fn)
    return fn
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True); rng = random.Random(int(os.environ.get('GRID_SEED', '924'))); jobs = []; idx = 0
    for a, b in itertools.product(SHOPS, SHOPS):
        for k in range(K):
            shops = [a, b] + [rng.choice(SHOPS) for _ in range(6)]; seed = int(os.environ.get('SEED0', '4000001')) + idx
            jobs.append((idx, seed, shops, idx % 2)); idx += 1
    LIMIT = int(os.environ.get('LIMIT', '0'))
    if LIMIT: jobs = jobs[:LIMIT]
    t0 = time.time()
    with mp.Pool(NPROC, maxtasksperchild=4) as pool: res = pool.map(game, jobs, chunksize=1)
    R = [json.load(open(f)) for f in res]
    print('%s: 我方胜 %d/%d | 注入步数中位 %d [%.0fs]' % (NAME, sum(1 - r['won'] for r in R), len(R), sorted(r['injected_steps'] for r in R)[len(R) // 2], time.time() - t0))
