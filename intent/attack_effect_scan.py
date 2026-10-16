# 0927 核验:h50 对指定对手 64 局, 逐局记 对手第 23 步现金、对手第 49 步牛、我方第 49 步牛、我方席位、前两店 ⇒ 攻击是否每局都真实生效、是否依赖席位 / 店序。
import os, sys, random, itertools, importlib.util, multiprocessing as mp, collections
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
OUR, OPP = sys.argv[1], sys.argv[2]
SHOPS = ['BAKERY', 'BRUNCH_SPOT', 'FARMERS_MARKET', 'ICE_CREAM_SHOP', 'PET_CAFE', 'PIZZA_SHOP', 'SMOOTHIE_SHOP', 'YARN_STORE']
def load(p, n):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
def cows(o, s): return sum(1 for row in o['farms'][s]['tiles'] for x in row if isinstance(x, dict) and x.get('animal') == 'COW')
def game(args):
    import kagsim
    idx, seed, shops, opp_seat = args; me = 1 - opp_seat
    A = load(OUR, 'o%d' % idx); B = load(OPP, 'p%d' % idx); kagsim.set_shop_schedule(shops); g = kagsim.Game(seed)
    for t in range(50):
        om = g.observe(me); om['step'] = t; oo = g.observe(opp_seat); oo['step'] = t
        if t == 23: c23 = (om['farms'][me]['money'], om['farms'][opp_seat]['money'])
        acts = {me: A.agent(om, None), opp_seat: B.agent(oo, None)}; g.step(acts[0], acts[1])
    o = g.observe(me)
    return idx, me, tuple(shops[:2]), c23, cows(o, me), cows(o, opp_seat)
if __name__ == '__main__':
    rng = random.Random(924); jobs = []; idx = 0
    for a, b in itertools.product(SHOPS, SHOPS):
        for k in range(2):
            shops = [a, b] + [rng.choice(SHOPS) for _ in range(6)]; jobs.append((idx, 4000001 + idx, shops, idx % 2)); idx += 1
    with mp.Pool(int(os.environ.get('NPROC', '4')), maxtasksperchild=4) as pool: R = pool.map(game, jobs[:int(os.environ.get('LIMIT', '64'))], chunksize=2)
    for me in (0, 1):
        S = [r for r in R if r[1] == me]
        print('我方席 %d:%d 局 | 对手第 23 步现金 %s | 对手第 49 步牛 %s | 我方第 49 步牛 %s' % (me, len(S), dict(collections.Counter(int(r[3][1]) for r in S)), dict(collections.Counter(r[5] for r in S)), dict(collections.Counter(r[4] for r in S))))
    bad = [r for r in R if r[5] > 0]
    print('攻击未生效(对手第 49 步仍有牛)的局:', [(r[0], r[1], r[2], r[3]) for r in bad][:10])
