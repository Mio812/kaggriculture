# -*- coding: utf-8 -*-
# 按【开店簇】分别 CEM 整个计划向量 —— 第一次让搜索本身条件化。
#
# 为什么是这条(0909 逐条关闭后剩下的唯一架构级、且有正号的方向):
#   · RUNS L887(0906):「剩余约 13,900 的缺口用当前执行器架构的【任何参数】都够不到」—— 逐轴关闭的结论
#   · intent/plan_entropy.py:9 个计划维度里 7 个【跨对局一个值都不变】=> 现役是一张写死的日历
#   · intent/plan_crossover.py:`melon_cap=8` 无毛纺 +1,318 ± 366 / 有毛纺 −282(3.3σ 变号);
#     `cap_sheep=8` 变号 4.3σ  =>  **不存在对所有局面最优的常数**,调参在找不存在的东西
#   · 原型 dev/vN22g.py(cp_mode) h2h +262 ± 299:方向对但只吃到 1/5 效应,
#     因为我【手挑】了 melon_cap=8 这一个数, 而不是让搜索找每个簇里整套联调好的向量
#
# 与已判负的「配比轴」的区别(必须说清, 那条五次失败):
#   配比轴每次都在【单一全局常数】上挪, 打断 200 个 CEM 联调常数之间的耦合;
#   本版是在【每个簇内】整体重搜同一组维度, 簇内仍是一套自洽的向量 => 不打断耦合。
#
# 适应度 = h2h 胜率(SE 484 的尺子; 0909h 起判据只认胜负), 对手 = vN22c 本体。
import os, sys, json, math, time, random, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
DEV = '/home/mio/kaggriculture/dev'

# 搜索维度 = plan_entropy 查出的那 7 个「跨对局恒定」的计划维度 + 两个畜群上限
DIMS = [
    ('melon_cap',   'i',  4, 30),
    ('straw_cap',   'i', 12, 46),
    ('wheat_cap',   'i', 10, 44),
    ('cap_cow',     'i',  3, 14),
    ('cap_sheep',   'i',  3, 16),
    ('tomato_n',    'i',  0, 20),
    ('plant_last_melon', 'i', 10, 22),
    ('plant_last_straw', 'i',  8, 20),
    ('hands_late',  'i',  7, 14),
]


def clip(v, t, lo, hi):
    v = max(lo, min(hi, v))
    return int(round(v)) if t == 'i' else float(v)


def vec2p(x):
    return dict((k, clip(x[i], t, lo, hi)) for i, (k, t, lo, hi) in enumerate(DIMS))


def _cluster(args):
    """跑一局零输入探针, 只为读 d6 时的店表 => 决定该种子属于哪个簇。"""
    seed, = args
    sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
    import kagsim, grand_arena as GA
    a = GA.load_agent(DEV + '/vN22c.py', 'a'); b = GA.load_agent(DEV + '/vN22c.py', 'b')
    g = kagsim.Game(int(seed))
    for s in range(6 * 24):
        g.step(a.agent(g.observe(0)), b.agent(g.observe(1)))
    sh = list((g.observe(0).get('town') or {}).get('unlocked_shops') or [])
    return seed, ('YARN' if 'YARN_STORE' in sh else 'NOYARN')


def _duel(args):
    """候选(装 p) vs vN22c, 双席各一局, 返回 (胜场数, 钱差和)。"""
    p, seed = args
    sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
    import kagsim, grand_arena as GA
    w = 0; tot = 0.0
    for seat in (0, 1):
        a = GA.load_agent(DEV + '/vN22c.py', 'a')
        for k, v in p.items():
            assert k in a._P, k
            a._P[k] = v
        b = GA.load_agent(DEV + '/vN22c.py', 'b')
        g = kagsim.Game(int(seed))
        for _ in range(719):
            o0, o1 = g.observe(0), g.observe(1)
            if seat == 0:
                g.step(a.agent(o0), b.agent(o1))
            else:
                g.step(b.agent(o0), a.agent(o1))
        f = g.observe(0)['farms']
        me, op = (f[0]['money'], f[1]['money']) if seat == 0 else (f[1]['money'], f[0]['money'])
        w += (me > op); tot += me - op
    return w, tot


if __name__ == '__main__':
    from multiprocessing import Pool
    NSEED = int(sys.argv[1]) if len(sys.argv) > 1 else 48
    POP = int(sys.argv[2]) if len(sys.argv) > 2 else 20
    ELITE = int(sys.argv[3]) if len(sys.argv) > 3 else 5
    GENS = int(sys.argv[4]) if len(sys.argv) > 4 else 8
    random.seed(20260909); np.random.seed(20260909)
    SEEDS = [1000003 + 7919 * i for i in range(NSEED)]
    P = Pool(12)

    t0 = time.time()
    cl = dict(P.map(_cluster, [(s,) for s in SEEDS]))
    G = collections.defaultdict(list)
    for s, c in cl.items():
        G[c].append(s)
    print('簇划分(d6 店表是否含 YARN_STORE): ' +
          ' '.join('%s %d 种子' % (k, len(v)) for k, v in sorted(G.items())) +
          '  [%.0fs]' % (time.time() - t0), flush=True)

    base = dict((k, None) for k, _, _, _ in DIMS)
    import importlib.util as ilu
    sp = ilu.spec_from_file_location('c', DEV + '/vN22c.py')
    m = ilu.module_from_spec(sp); sp.loader.exec_module(m)
    x0 = np.array([float(m._P[k]) for k, _, _, _ in DIMS])
    print('基线向量: ' + ' '.join('%s=%s' % (k, m._P[k]) for k, _, _, _ in DIMS), flush=True)

    OUT = {}
    for cname in sorted(G):
        sd = G[cname]
        if len(sd) < 6:
            print('簇 %s 只有 %d 个种子, 跳过' % (cname, len(sd))); continue
        mu = x0.copy()
        sg = np.array([max(1.0, (hi - lo) * 0.25) for _, _, lo, hi in DIMS])
        print(); print('=' * 88)
        print('簇 %s:%d 种子 x 双席 = %d 局/候选;pop=%d elite=%d gens=%d'
              % (cname, len(sd), 2 * len(sd), POP, ELITE, GENS), flush=True)
        print('=' * 88, flush=True)
        # 基线在本簇的表现
        bw, bt = 0, 0.0
        for w, t in P.map(_duel, [({}, s) for s in sd]):
            bw += w; bt += t
        n = 2 * len(sd)
        print('  基线(vN22c 自对弈)  胜 %2d/%d = %5.1f%%  钱差 %+7.0f' % (bw, n, 100.0 * bw / n, bt / n), flush=True)
        best = None
        for gen in range(GENS):
            pop = [vec2p(np.random.normal(mu, sg)) for _ in range(POP)]
            pop[0] = vec2p(mu)
            res = []
            tg = time.time()
            for pi, p in enumerate(pop):
                r = P.map(_duel, [(p, s) for s in sd])
                w = sum(x[0] for x in r); tt = sum(x[1] for x in r)
                res.append((w, tt / n, p))
            res.sort(key=lambda r: (-r[0], -r[1]))
            el = res[:ELITE]
            X = np.array([[float(e[2][k]) for k, _, _, _ in DIMS] for e in el])
            mu = X.mean(axis=0); sg = np.maximum(X.std(axis=0), 0.6)
            if best is None or res[0][0] > best[0]:
                best = (res[0][0], res[0][1], dict(res[0][2]))
            print('  gen %d  最好 胜 %2d/%d = %5.1f%%(钱 %+7.0f) | 精英均值 %s  [%.0fs]'
                  % (gen, res[0][0], n, 100.0 * res[0][0] / n, res[0][1],
                     ' '.join('%s=%.0f' % (k, mu[i]) for i, (k, _, _, _) in enumerate(DIMS)),
                     time.time() - tg), flush=True)
        print('  ★ 簇 %s 最优:胜 %d/%d = %.1f%%(基线 %.1f%%),钱差 %+.0f'
              % (cname, best[0], n, 100.0 * best[0] / n, 100.0 * bw / n, best[1]), flush=True)
        print('    %s' % json.dumps(best[2], ensure_ascii=False), flush=True)
        OUT[cname] = {'best': best[2], 'wins': best[0], 'n': n, 'money': best[1],
                      'base_wins': bw, 'seeds': sd}
        json.dump(OUT, open('/mnt/d/kaggle/data/index/cem_cluster.json', 'w'))
    print(); print('总用时 %.0f s' % (time.time() - t0))
