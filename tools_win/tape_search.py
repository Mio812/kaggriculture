# 带空间搜索(0905, USER:「r5 这些知识参考,我们不是要去模仿,而是创造」)
# 被搜的对象 = 我们自己的一条 719 步开环动作序列(不是策略、不是旋钮、不抄任何人的带)。
# 立项依据(全部本机实测, RUNS 0905):
#   · r5 的带四城逐位相同(sha1 d0ba809413e4)、且对我方改动不敏感 ⇒ 它是一条纯开环脚本, 冻结回放是精确不是近似
#   · 带 vs 带 305-376 局/秒/核, 对比我方 Python 自对局 0.12 局/秒 ⇒ 提速 ~2500 倍
#   · 固定城 + 固定对手带 ⇒ 结果完全确定, 方差为 0 ⇒ 不存在 X18 那个 2.65pp 的可检出下限
# ⛔ 纪律(USER 明令 + 台账):
#   1. 训练块 1510000+ 只用于搜索; 留出块 2510000+ 在终选前一次都不碰(新 regime 里「代理」会变成训练块分数)
#   2. 不修改任何他人的带; 他人带只作为对手回放
#   3. 判据主指标 = 胜(平局 0.5), 钱差只作梯度
# 用法: python tape_search.py TAG [--train 8] [--iters 200000] [--opp r5] [--seed-from vN16a.py] [--procs 12]
import os, sys, json, time, random, hashlib, statistics
import multiprocessing as mp
sys.path.insert(0, '/home/mio/kaggriculture/tools')
import grand_arena as GA
DEV = GA.DEV
OUT = '/mnt/d/kaggle/data/tape'
TRAIN0, HOLD0 = 1510000, 2510000
OPPS = {'r5': 'vF1_r5.py', 'hfx': 'v_hfx.py'}          # 仅这两家已验证为纯开环 ⇒ 冻结回放精确
ACT_POOL = [['PASS'], ['WATER'], ['HARVEST'], ['FEED'], ['CARE'], ['COLLECT_FERTILIZER'],
            ['FERTILIZE'], ['DIG'], ['NORTH'], ['SOUTH'], ['EAST'], ['WEST'], ['DROP']]


def arg(k, d):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d


def record_tape(who, vs, seed):
    """录下 who 在与 vs 对局时的 719 步(用于对手带; who 为开环时与 vs/seed 无关)"""
    import kagsim
    kagsim.set_fixed_shops(True)
    a = GA.load_agent(os.path.join(DEV, vs), 'a')
    b = GA.load_agent(os.path.join(DEV, who), 'b')
    g = kagsim.Game(seed)
    t = []
    for _ in range(719):
        A = a.agent(g.observe(0)); B = b.agent(g.observe(1)); t.append(B); g.step(A, B)
    return t


def record_self(who, vs_tape, seed):
    """录下我方 agent 在对固定带时的 719 步 —— 作为搜索起点"""
    import kagsim
    kagsim.set_fixed_shops(True)
    a = GA.load_agent(os.path.join(DEV, who), 'a')
    g = kagsim.Game(seed)
    t = []
    for i in range(719):
        A = a.agent(g.observe(0)); t.append(A); g.step(A, vs_tape[i])
    return t


def _rec_star(a):
    return record_self(a[0], a[1], a[2])


_G = {}


def _init(tape_opp, seeds):
    import kagsim
    kagsim.set_fixed_shops(True)
    _G['opp'] = tape_opp; _G['seeds'] = seeds; _G['kagsim'] = kagsim


def _score_one(args):
    """一座城上回放我方带 vs 对手带, 返回 (我方钱, 对手钱)"""
    tape, seed = args
    kagsim = _G['kagsim']
    g = kagsim.Game(seed)
    opp = _G['opp']
    for i in range(719):
        g.step(tape[i], opp[i])
    o = g.observe(0)
    return o['farms'][0]['money'], o['farms'][1]['money']


def evaluate(pool, tape, seeds):
    res = pool.map(_score_one, [(tape, s) for s in seeds], chunksize=1)
    win = sum(1.0 if m > p else (0.5 if m == p else 0.0) for m, p in res) / len(res)
    diff = sum(m - p for m, p in res) / len(res)
    mine = sum(m for m, _ in res) / len(res)
    return win, diff, mine, res


def mutate(tape, rng, k, donors=None):
    """算子三选一: ①段交叉(从另一条已录的带整段搬过来) ②单动作变异 ③整日平移"""
    t = [dict(x) for x in tape]
    r = rng.random()
    if donors and r < 0.55:                     # 段交叉 —— 我们自己录的 6 条带互为供体
        d = rng.choice(donors)
        L = rng.choice((6, 12, 24, 48, 96))
        i = rng.randrange(max(1, 719 - L))
        for j in range(i, min(719, i + L)):
            t[j] = dict(d[j])
        return t
    if r < 0.75:                                # 整日平移: 把某一天的动作整体挪到相邻小时
        d0 = rng.randrange(29); sh = rng.choice((-2, -1, 1, 2))
        seg = [dict(t[d0 * 24 + h]) for h in range(24)]
        for h in range(24):
            j = d0 * 24 + h + sh
            if 0 <= j < 719: t[j] = seg[h]
        return t
    for _ in range(k):                          # 单动作变异
        i = rng.randrange(719)
        e = dict(t[i])
        hs = list(e.get('hands') or [])
        if hs and rng.random() < 0.75:
            j = rng.randrange(len(hs)); hs[j] = list(rng.choice(ACT_POOL)); e['hands'] = hs
        else:
            e['farmer'] = list(rng.choice(ACT_POOL))
        t[i] = e
    return t


def th(t):
    return hashlib.sha1(json.dumps(t, sort_keys=True, default=str).encode()).hexdigest()[:12]


def main():
    tag = sys.argv[1]
    ntrain = int(arg('--train', 8)); iters = int(arg('--iters', 200000))
    oppk = arg('--opp', 'r5'); seed_from = arg('--seed-from', 'vN16a.py')
    procs = int(arg('--procs', 12)); budget = float(arg('--minutes', 60))
    os.makedirs(OUT, exist_ok=True)
    train = [TRAIN0 + 10000 * i for i in range(ntrain)]
    rng = random.Random(20260905)

    opp_tape = record_tape(OPPS[oppk], seed_from, train[0])
    print('对手带 %s: sha1 %s (已验证开环 ⇒ 全城通用)' % (oppk, th(opp_tape)), flush=True)
    # 基因池 = 我方自研变体在各训练城上的轨迹。段交叉只能重组父带里已有的行为,
    # 所以种群必须覆盖不同的行为盆地(挖草 41/44 · 小麦 140 · 段长 1.66 · 生产 10605 ...)。
    # ⛔只放我方自研版本, 不放任何公开 agent(EcoBot 等)的轨迹。
    VARIANTS = arg('--donors', '_dg8.py,_dg150.py,_w40a6.py,_wa6.py,_ch1.py,_ch2.py,_stick3.py,_adj2.py,'
                               '_adj4st3w2.py,_dprod.py,_db5.py,_dayplan.py,_cand_a.py,_cand_c.py,'
                               'vN13a.py,vN13h.py,vN15a.py,vN12q.py,vN12t.py,vN12u.py').split(',')
    VARIANTS = [v for v in VARIANTS if os.path.exists(os.path.join(DEV, v))]
    jobs = [(seed_from, opp_tape, s) for s in train] + [(v, opp_tape, s) for v in VARIANTS for s in train]
    with mp.Pool(procs) as rp:
        allt = rp.map(_rec_star, jobs, chunksize=1)
    donors = allt[:]
    print('基因池: %d 条带 = (基座 %s + %d 个自研变体) x %d 训练城 %s' % (
        len(donors), seed_from, len(VARIANTS), len(train), str(train)), flush=True)
    st = int(arg('--seed-town', train[0]))
    cur = donors[train.index(st)] if st in train else donors[0]
    print('起点带 = %s 在 seed %d 上的轨迹, sha1 %s' % (seed_from, st, th(cur)), flush=True)

    with mp.Pool(procs, initializer=_init, initargs=(opp_tape, train)) as pool:
        t0 = time.time()
        bw, bd, bm, _ = evaluate(pool, cur, train)
        print('起点(训练块 %d 城): 胜率 %.1f%% 钱差 %+.0f 自身钱 %.0f' % (ntrain, 100 * bw, bd, bm), flush=True)
        best = cur; n = 0; acc = 0; log = []
        while n < iters and (time.time() - t0) / 60.0 < budget:
            k = 1 + int(rng.expovariate(0.7))
            cand = mutate(best, rng, min(k, 8), donors)
            w, d, m, _ = evaluate(pool, cand, train)
            n += 1
            if (d > bd) if w == bw else (w > bw):
                bw, bd, bm, best = w, d, m, cand; acc += 1
                if acc % 20 == 0:
                    line = '  %6.1f 分钟 · 评估 %d · 接受 %d · 胜率 %.1f%% 钱差 %+.0f 自身钱 %.0f' % (
                        (time.time() - t0) / 60.0, n, acc, 100 * bw, bd, bm)
                    print(line, flush=True); log.append(line)
        el = (time.time() - t0) / 60.0
        print('结束: %.1f 分钟, 评估 %d (%.0f 局/秒 聚合), 接受 %d' % (el, n, n * ntrain / max(1e-9, el * 60), acc), flush=True)
        print('训练块终值: 胜率 %.1f%% 钱差 %+.0f 自身钱 %.0f | 带 sha1 %s' % (100 * bw, bd, bm, th(best)), flush=True)
    # ★ 平移测试(副线建议): 把对手带整体平移若干小时, 或换成另一个开环家族 hfx。
    #   增益消失 => 是贴着 r5 固定时刻表的抢跑(只对 r5 血统有效, 须按同族占比折价 + H5 折旧)
    #   增益存活 => 是真实力
    print('--- 平移测试(分开 时刻表利用 / 真实力)', flush=True)
    base_tape = donors[train.index(st)] if st in train else donors[0]
    alts = [('原对手 r5', opp_tape)]
    for sh in (3, 6, 12):
        alts.append(('r5 平移 +%dh' % sh, opp_tape[sh:] + opp_tape[:sh]))
    try:
        alts.append(('hfx(另一开环家族)', record_tape(OPPS['hfx'], seed_from, train[0])))
    except Exception as e:
        print('  hfx 录制失败: %s' % str(e)[:60], flush=True)
    for nm, ot in alts:
        with mp.Pool(procs, initializer=_init, initargs=(ot, train)) as p2:
            w0, d0, m0, _ = evaluate(p2, base_tape, train)
            w1, d1, m1, _ = evaluate(p2, best, train)
        print('  %-18s 起点 胜%.1f%% 钱差%+8.0f -> 搜后 胜%.1f%% 钱差%+8.0f   (Δ胜 %+.1fpp, Δ钱差 %+.0f)' % (
            nm, 100 * w0, d0, 100 * w1, d1, 100 * (w1 - w0), d1 - d0), flush=True)
    json.dump({'tape': best, 'train_win': bw, 'train_diff': bd, 'train_seeds': train,
               'opp': oppk, 'sha1': th(best), 'iters': n, 'accepted': acc},
              open(os.path.join(OUT, 'tape_%s.json' % tag), 'w'), default=str)
    print('带已存 -> %s/tape_%s.json  ⛔留出块未触碰' % (OUT, tag), flush=True)


if __name__ == '__main__':
    main()
