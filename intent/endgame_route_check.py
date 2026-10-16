# -*- coding: utf-8 -*-
# 0926 细节审计: 底盘终局规划器(_shadow_terminal, 第 712 步起)只在「当前路线 == 2」时启动, 底盘 ~20 处前瞻层写死 routes[2 if t>=648 else route];
#   我方 NOSWITCH(语料续带 / 13-91 号路线 648 步后不切 2 号)⇒ 这些层失配、终局规划器不启动。本脚本按闸门网格重打前 N 局, 记:
#   双方第 711 步底盘路线 id、双方终局规划器计数(planning_calls / shadow_declines / accepted …)、终局钱。
#   用法: OPP=<对手> GRID_SEED=924 SEED0=4000001 LIMIT=32 NPROC=8 python intent/endgame_route_check.py <我方包>
import os, sys, json, random, itertools, importlib.util, multiprocessing as mp, time, collections
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
OUR = sys.argv[1]; OPP = os.environ['OPP']; K = int(os.environ.get('K', '2')); NPROC = int(os.environ.get('NPROC', '8'))
SHOPS = ['BAKERY', 'BRUNCH_SPOT', 'FARMERS_MARKET', 'ICE_CREAM_SHOP', 'PET_CAFE', 'PIZZA_SHOP', 'SMOOTHIE_SHOP', 'YARN_STORE']
def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
def ns_of(m):
    hy = getattr(m, '_HY', None)
    if hy and hy.get('ns') is not None: return hy['ns']
    return vars(m)
def game(args):
    import kagsim
    idx, seed, shops, opp_seat = args; me = 1 - opp_seat
    A = load(OUR, 'ours'); B = load(OPP, 'opp')
    kagsim.set_shop_schedule(shops); g = kagsim.Game(seed); rt = {}
    st0 = {}
    for t in range(719):
        ob = g.observe(opp_seat); ob['step'] = t
        try: ab = B.agent(ob, None)
        except Exception: ab = {'farmer': ['PASS'], 'hands': [], 'market': []}
        oa = g.observe(me); oa['step'] = t
        try: aa = A.agent(oa, None)
        except Exception: aa = {'farmer': ['PASS'], 'hands': [], 'market': []}
        if t == 711:
            for nm, m, seat in (('me', A, me), ('opp', B, opp_seat)):
                try: rt[nm] = int((ns_of(m)['_IMPL'].chassis.players.get(seat) or {}).get('route'))
                except Exception: rt[nm] = None
        acts = {me: aa, opp_seat: ab}; g.step(acts[0], acts[1])
    f = g.observe(0)['farms']; kagsim.set_shop_schedule([])
    ups = {}
    for nm, m in (('me', A), ('opp', B)):
        try: ups[nm] = dict(ns_of(m).get('_UPGRADE_STATS') or {})
        except Exception: ups[nm] = {}
    our_route_hist = [(r.get('step'), r.get('from'), r.get('to')) for r in ((getattr(A, '_J1', {}) or {}).get('repicks') or [])]
    return {'idx': idx, 'seed': seed, 'me': me, 'route711': rt, 'ups': ups, 'money_me': f[me]['money'], 'money_opp': f[opp_seat]['money'],
            'mlock': bool((getattr(A, '_state', {}) or {}).get('mlock')), 'repicks': our_route_hist, 'oppnat': (getattr(A, '_J1', {}) or {}).get('oppnat'),
            'shadow': {k: v for k, v in (getattr(A, '_SH', {}) or {}).items() if k in ('on', 'off_at', 'n')},
            'shadow2': {k: v for k, v in (getattr(A, '_SH2', {}) or {}).items() if k in ('on', 'off_at', 'n')}}
if __name__ == '__main__':
    rng = random.Random(int(os.environ.get('GRID_SEED', '924'))); jobs = []; idx = 0
    for a, b in itertools.product(SHOPS, SHOPS):
        for k in range(K):
            shops = [a, b] + [rng.choice(SHOPS) for _ in range(6)]; seed = int(os.environ.get('SEED0', '4000001')) + idx
            jobs.append((idx, seed, shops, idx % 2)); idx += 1
    jobs = jobs[:int(os.environ.get('LIMIT', '32'))]; t0 = time.time()
    with mp.Pool(NPROC, maxtasksperchild=1) as pool: R = pool.map(game, jobs, chunksize=1)
    cls = lambda r: 'None' if r is None else ('2' if r == 2 else ('语料' if r >= 10000 else ('整带13-63' if r >= 1000 else ('V43 100-128' if r >= 100 else '表 0-12'))))
    print('局数 %d [%.0fs]' % (len(R), time.time() - t0))
    print('我方 711 步路线:', dict(collections.Counter(cls(r['route711'].get('me')) for r in R)), '| 对手:', dict(collections.Counter(cls(r['route711'].get('opp')) for r in R)))
    for nm in ('me', 'opp'):
        agg = collections.Counter()
        for r in R:
            for k, v in (r['ups'].get(nm) or {}).items():
                if isinstance(v, (int, float)): agg[k] += v
        print(nm, '终局规划器计数合计:', dict(agg))
    print('我方胜 %d/%d | 上锁 %d | oppnat 生效局 %d' % (sum(r['money_me'] > r['money_opp'] for r in R), len(R), sum(r['mlock'] for r in R), sum(1 for r in R if r.get('oppnat'))))
    print('oppnat 样例:', [r.get('oppnat') for r in R[:2]])
    print('影子:', [r.get('shadow') for r in R[:8]]); print('影子2:', [r.get('shadow2') for r in R[:8]])
    json.dump(R, open(os.environ.get('OUT_JSON', '/mnt/d/kaggle/data/analysis/_endgame_route_check.json'), 'w'))
