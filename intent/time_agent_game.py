# 0927 逐步耗时(我方 agent)对指定对手打 N 局:最大步、p99、>1 s 步数、溢出池消耗 Σmax(0, t−1s);看 BIG 前瞻档是否让锁定镜像局变重。
#   用法: LIMIT=2 python intent/time_agent_game.py <我方包> <对手>
import os, sys, time, random, itertools, importlib.util
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
import kagsim
OUR, OPP = sys.argv[1], sys.argv[2]
SHOPS = ['BAKERY', 'BRUNCH_SPOT', 'FARMERS_MARKET', 'ICE_CREAM_SHOP', 'PET_CAFE', 'PIZZA_SHOP', 'SMOOTHIE_SHOP', 'YARN_STORE']
def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
rng = random.Random(924); jobs = []; idx = 0
for a, b in itertools.product(SHOPS, SHOPS):
    for k in range(2):
        shops = [a, b] + [rng.choice(SHOPS) for _ in range(6)]; jobs.append((idx, 4000001 + idx, shops, idx % 2)); idx += 1
for idx, seed, shops, opp_seat in jobs[:int(os.environ.get('LIMIT', '2'))]:
    me = 1 - opp_seat; A = load(OUR, 'ours_%d' % idx); B = load(OPP, 'opp_%d' % idx)
    kagsim.set_shop_schedule(shops); g = kagsim.Game(seed); lat = []; over = 60.0
    for t in range(719):
        oa = g.observe(me); oa['step'] = t; oa['remainingOverageTime'] = over
        ob = g.observe(opp_seat); ob['step'] = t
        t0 = time.perf_counter(); aa = A.agent(oa, None); dt = time.perf_counter() - t0
        over = max(0.0, over - max(0.0, dt - 1.0)); lat.append((dt, t))
        ab = B.agent(ob, None); acts = {me: aa, opp_seat: ab}; g.step(acts[0], acts[1])
    f = g.observe(0)['farms']; s = sorted(lat)
    print('局 %d seed %d | 钱差 %+.0f | 最大步 %.2fs @%d | p99 %.0f ms | >1s 步 %d | 溢出池剩 %.1fs / 60 | 前瞻 %s | 锁 %s' % (
        idx, seed, f[me]['money'] - f[opp_seat]['money'], s[-1][0], s[-1][1], 1000 * s[int(len(s) * 0.99)][0], sum(1 for d, _ in lat if d > 1.0), over,
        (getattr(A, '_ALK', None) or {}).get('log'), [(x['step'], x['act']) for x in ((getattr(A, '_J1', None) or {}).get('mlock') or [])][:1]), flush=True)
    print('   最慢 6 步:', [(t, round(d, 2)) for d, t in s[-6:]], flush=True)
