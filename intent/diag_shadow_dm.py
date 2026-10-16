# 0927 诊断:主影子每步「模拟对手钱 − 实际对手钱」偏差(非零才记), 看 SH_TOL=15 是否掩盖了卖单时机不同(Step1009 私有改版)
import os, sys, json, importlib.util, multiprocessing as mp, random, itertools
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
OUR = sys.argv[1]; OPPS = sys.argv[2:]
SHOPS = ['BAKERY', 'BRUNCH_SPOT', 'FARMERS_MARKET', 'ICE_CREAM_SHOP', 'PET_CAFE', 'PIZZA_SHOP', 'SMOOTHIE_SHOP', 'YARN_STORE']
def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
def game(args):
    import kagsim
    opp, idx, seed, shops, opp_seat = args; me = 1 - opp_seat
    A = load(OUR, 'ours'); B = load(opp, 'opp'); kagsim.set_shop_schedule(shops); g = kagsim.Game(seed)
    for t in range(719):
        acts = {}
        for s, m in ((me, A), (opp_seat, B)):
            o = g.observe(s); o['step'] = t
            try: acts[s] = m.agent(o, None)
            except Exception: acts[s] = {'farmer': ['PASS'], 'hands': [], 'market': []}
        g.step(acts[0], acts[1])
    f = g.observe(0)['farms']
    return os.path.basename(opp), seed, f[me]['money'] - f[opp_seat]['money'], A._SH.get('off_at'), (A._SH.get('dm') or [])[:12], len(A._SH.get('dm') or [])
if __name__ == '__main__':
    rng = random.Random(924); jobs = []; idx = 0
    for a, b in itertools.product(SHOPS, SHOPS):
        for k in range(2):
            shops = [a, b] + [rng.choice(SHOPS) for _ in range(6)]; jobs.append((idx, 4000001 + idx, shops, idx % 2)); idx += 1
    J = [(o,) + j for o in OPPS for j in jobs[:int(os.environ.get('LIMIT', '2'))]]
    with mp.Pool(int(os.environ.get('NPROC', '4')), maxtasksperchild=1) as pool:
        for r in pool.map(game, J, chunksize=1): print(r)
