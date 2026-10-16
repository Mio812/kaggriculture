# 0927 正常对局里我方第 0 天末(第 23 步)现金与第 24 步雇工结果的分布:确认 $5 现金底线在非攻击局里不会触发。
#   用法: LIMIT=64 python intent/day0_cash_scan.py <我方包> <对手>
import os, sys, random, itertools, importlib.util, multiprocessing as mp
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
OUR, OPP = sys.argv[1], sys.argv[2]
SHOPS = ['BAKERY', 'BRUNCH_SPOT', 'FARMERS_MARKET', 'ICE_CREAM_SHOP', 'PET_CAFE', 'PIZZA_SHOP', 'SMOOTHIE_SHOP', 'YARN_STORE']
def load(p, n):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
def game(args):
    import kagsim
    idx, seed, shops, opp_seat = args; me = 1 - opp_seat
    A = load(OUR, 'o%d' % idx); B = load(OPP, 'p%d' % idx); kagsim.set_shop_schedule(shops); g = kagsim.Game(seed); lo = 1e9; c23 = None; cows48 = None
    for t in range(50):
        om = g.observe(me); om['step'] = t; oo = g.observe(op_ := opp_seat); oo['step'] = t
        am = A.agent(om, None); ab = B.agent(oo, None)
        if 12 <= t <= 23: lo = min(lo, om['farms'][me]['money'])
        if t == 23: c23 = om['farms'][me]['money']
        acts = {me: am, opp_seat: ab}; g.step(acts[0], acts[1])
    o = g.observe(me); cows48 = sum(1 for row in o['farms'][me]['tiles'] for x in row if isinstance(x, dict) and x.get('animal') == 'COW')
    return idx, shops[:2], c23, lo, cows48
if __name__ == '__main__':
    rng = random.Random(924); jobs = []; idx = 0
    for a, b in itertools.product(SHOPS, SHOPS):
        for k in range(2):
            shops = [a, b] + [rng.choice(SHOPS) for _ in range(6)]; jobs.append((idx, 4000001 + idx, shops, idx % 2)); idx += 1
    jobs = jobs[:int(os.environ.get('LIMIT', '64'))]
    with mp.Pool(int(os.environ.get('NPROC', '6')), maxtasksperchild=4) as pool: R = pool.map(game, jobs, chunksize=2)
    import collections
    print('第 23 步现金分布:', sorted(collections.Counter(int(r[2]) for r in R).items()))
    print('第 12-23 步最低现金 < $5 的局:', [(r[0], r[1], r[3]) for r in R if r[3] < 5][:20])
    print('第 49 步牛数分布:', collections.Counter(r[4] for r in R))
