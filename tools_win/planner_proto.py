# 在线规划原型 v1(0905): 每天 h0 从观测重建局面, 用 vN18a 的 K 个变体各自「在模拟器里把剩余赛季走完」, 取终局最好的那条, 执行它的当天 24 步, 明天重来。
#   对手模型 = 外生供给流(D 方案: 仓塞满 + 单位 PASS + 其市场单); v1 用「先跑一遍活体局录下的对手未来单」(对手预见的上界), v2 再换成在线反推外推。
#   与 r5 无关: 对手 pk58(最强非镜像公开族), 训练城。判据: 活体局终局钱 vs 纯 vN18a 活体局。
# 用法: python planner_proto.py [--towns 3] [--K 8] [--procs 3]
import os, sys, json, copy, random, time
import multiprocessing as mp
sys.path.insert(0, '/home/mio/kaggriculture/tools')
import grand_arena as GA
DEV = GA.DEV; TRAIN0 = 1510000
ME, OPP = 'vN18a.py', 'v_pk58.py'
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
FAT = {'shed': {k: 1000 for k in ('WHEAT','CARROT','TOMATO','STRAWBERRY','MELON','EGG','MILK','WOOL','FERTILIZER')}, 'seeds': {}, 'inventories': []}


def arg(k, d):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d


def live_plain(seed):
    """纯 vN18a 活体局: 基线 + 录下对手的市场单流(v1 的对手模型)"""
    import kagsim; kagsim.set_fixed_shops(True)
    a = GA.load_agent(os.path.join(DEV, ME), 'a'); b = GA.load_agent(os.path.join(DEV, OPP), 'b'); g = kagsim.Game(seed)
    opp_mkt = []
    for t in range(719):
        A = a.agent(g.observe(0)); B = b.agent(g.observe(1)); opp_mkt.append(B.get('market') or []); g.step(A, B)
    f = g.observe(0)['farms']
    return f[0]['money'], f[1]['money'], opp_mkt


def rollout_candidate(seed, obs0, t0, w, opp_mkt, shops):
    """从 obs0 重建, 用 _W=w 的 vN 走完剩余赛季(对手 = 外生供给流); 返回 (终局我方钱, 当天 24 步动作)"""
    import kagsim
    kagsim.set_shop_schedule(shops)
    g = kagsim.Game(seed); g.set_state(obs0, 0, seed, FAT)
    kagsim.set_shop_schedule([])
    m = GA.load_agent(os.path.join(DEV, ME), 'c%d' % random.randrange(10 ** 9)); m._W = tuple(w) if w else ()
    day_acts = []
    for t in range(t0, 719):
        A = m.agent(g.observe(0))
        if t < t0 + 24: day_acts.append(A)
        g.step(A, {'farmer': ['PASS'], 'hands': [], 'market': opp_mkt[t]})
    return g.observe(0)['farms'][0]['money'], day_acts


def planned_game(args):
    seed, K = args
    import kagsim; kagsim.set_fixed_shops(True)
    rng = random.Random(seed)
    base_me, base_opp, opp_mkt = live_plain(seed)
    b = GA.load_agent(os.path.join(DEV, OPP), 'b'); g = kagsim.Game(seed)      # 真活体局: 对手 pk58 活体反应
    log = []
    for d in range(30):
        t0 = 24 * d
        obs0 = copy.deepcopy(g.observe(0)); shops = list((obs0.get('town') or {}).get('unlocked_shops') or [])
        cands = [()] + [tuple(round(rng.uniform(-0.6, 1.5), 3) for _ in range(8)) for _ in range(K - 1)]
        best = None
        for w in cands:
            v, acts = rollout_candidate(seed, obs0, t0, w, opp_mkt, shops)
            if best is None or v > best[0]: best = (v, acts, w)
        log.append((d, round(best[0]), 'plain' if best[2] == () else 'W'))
        for i in range(24):
            t = t0 + i
            if t >= 719: break
            g.step(best[1][i], b.agent(g.observe(1)))
    f = g.observe(0)['farms']
    return seed, base_me, base_opp, f[0]['money'], f[1]['money'], log


def main():
    ntowns = int(arg('--towns', 3)); K = int(arg('--K', 8)); procs = int(arg('--procs', 3))
    seeds = [TRAIN0 + 10000 * i for i in range(ntowns)]
    t0 = time.time()
    with mp.Pool(procs) as p: res = p.map(planned_game, [(s, K) for s in seeds])
    print('=== 在线规划原型 v1(每天重规划, K=%d, 对手模型=录下的外生供给流, 真活体对手 pk58 反应)  用时 %.0fs' % (K, time.time() - t0))
    print('   %-9s %12s %12s | %12s %12s | %9s %9s' % ('城', '纯vN 我方', '纯vN 对手', '规划 我方', '规划 对手', 'Δ我方钱', 'Δ钱差'))
    tot = 0.0
    for seed, bm, bo, pm, po, log in res:
        tot += (pm - po) - (bm - bo)
        print('   %-9d %12.0f %12.0f | %12.0f %12.0f | %+9.0f %+9.0f   选中非plain天数 %d/30' % (seed, bm, bo, pm, po, pm - bm, (pm - po) - (bm - bo), sum(1 for _, _, k in log if k == 'W')))
    print('   均 Δ钱差 %+.0f/局' % (tot / len(res)))
    json.dump([{'seed': s, 'base': (bm, bo), 'planned': (pm, po), 'log': log} for s, bm, bo, pm, po, log in res], open('/mnt/d/kaggle/data/search/planner_proto_v1.json', 'w'))


if __name__ == '__main__':
    main()
