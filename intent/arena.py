# -*- coding: utf-8 -*-
# 循环竞技场:参赛者(dev/ 下的自包含 agent 文件)两两双席 × K 种子, 结果按 (a, b, seat, seed) 缓存(增量:新加参赛者只补新对局);
# Bradley-Terry 拟合 → 用【天梯真分已知】的锚点做仿射校准 → 本地天梯分;锚点自身的拟合分 vs 真分给出仪器误差。
# 用法: python intent/arena.py [参赛者文件名...]   (不带参数 = 默认名单);ARENA_K=8 种子数;ARENA_ONLY=1 只拟合不打新局
import os, sys, json, time, itertools, math, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
DEV = '/home/mio/kaggriculture/dev'
IDX = '/mnt/d/kaggle/data/index'
CACHE = IDX + '/arena_cache.json'
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
# 天梯真分锚点(0909 18:14 读数与 panel.py 一致;r5 为 r5x/r5s4 均值)
TRUE = {'tt_pub.py': 1915.7,   # ⛔ 0910 USER:r5 的 2460 是旧人群下的分, 现人群里 r5 只有 59.7%(同种子尺)⇒ 不再作锚点, 只作陪练 'vN22c.py': 1366.7, 'vN12q.py': 1350.5, 'vN22a.py': 1248.9,
        'vN14a.py': 1133.6, 'vN12t.py': 1128.6, 'vN12o.py': 1085.5, 'vN42a.py': 1085.3, 'vNB7_sub.py': 1072.1, 'vN12n.py': 1022.3,
        'vT7_tet.py': 2004.5, 'vT7d_tet.py': 2071.7, 'vT7i_tet.py': 2034.6, 'vT4_feelB80.py': 1666.1}   # 0914 天梯真分锚点(submissions 11:08 UTC)
DEFAULT = list(TRUE) + ['vT4_feel80.py', 'vT1_feelagi.py', 'vT1_zhongyi.py', 'vT1_drizlo.py', 'vR2_A17.py']


def _game(args):
    a, b, seed = args
    sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
    import kagsim, grand_arena as GA
    A = GA.load_agent(DEV + '/' + a, 'ar_' + a.replace('.py', '').replace('-', '_'))
    B = GA.load_agent(DEV + '/' + b, 'ar_' + b.replace('.py', '').replace('-', '_'))
    g = kagsim.Game(int(seed))
    for _ in range(719):
        o0, o1 = g.observe(0), g.observe(1)
        try: x = A.agent(o0)
        except Exception: x = dict(PASS)
        try: y = B.agent(o1)
        except Exception: y = dict(PASS)
        g.step(x, y)
    f = g.observe(0)['farms']
    return a, b, int(seed), float(f[0]['money']), float(f[1]['money'])


def bt_fit(names, wins, games, iters=3000):
    """Bradley-Terry(MM 迭代):wins[i][j] = i 胜 j 的场数, games[i][j] = 对局数。返回 Elo 尺度的分(未校准)。"""
    n = len(names); p = np.ones(n)
    for _ in range(iters):
        new = np.zeros(n)
        for i in range(n):
            W = sum(wins[i][j] for j in range(n) if j != i)
            D = sum(games[i][j] / (p[i] + p[j]) for j in range(n) if j != i and games[i][j] > 0)
            new[i] = W / D if D > 0 else p[i]
        new = np.maximum(new, 1e-9); new /= np.exp(np.mean(np.log(new)))
        if np.max(np.abs(np.log(new) - np.log(p))) < 1e-7:
            p = new; break
        p = new
    return 400.0 * np.log10(p)


if __name__ == '__main__':
    from multiprocessing import Pool
    K = int(os.environ.get('ARENA_K', '8'))
    SEEDS = [1000003 + 7919 * (i + 8000) for i in range(K)]
    names = sys.argv[1:] or DEFAULT
    names = [n for n in names if os.path.exists(os.path.join(DEV, n))]
    cache = json.load(open(CACHE)) if os.path.exists(CACHE) else {}
    todo = []
    for a, b in itertools.permutations(names, 2):          # 有序对 = 双席
        for s in SEEDS:
            k = '%s|%s|%d' % (a, b, s)
            if k not in cache:
                todo.append((a, b, s))
    print('参赛 %d;缓存 %d 局;待打 %d 局' % (len(names), len(cache), len(todo)), flush=True)
    if todo and os.environ.get('ARENA_ONLY') != '1':
        t0 = time.time()
        P = Pool(12, maxtasksperchild=8)
        for k, r in enumerate(P.imap_unordered(_game, todo, chunksize=2)):
            a, b, s, m0, m1 = r
            cache['%s|%s|%d' % (a, b, s)] = [m0, m1]
            if k % 200 == 199:
                json.dump(cache, open(CACHE, 'w')); print('  %d/%d [%.0fs]' % (k + 1, len(todo), time.time() - t0), flush=True)
        P.close(); P.join()
        json.dump(cache, open(CACHE, 'w'))
        print('对局完成 [%.0fs]' % (time.time() - t0), flush=True)
    n = len(names); idx = {x: i for i, x in enumerate(names)}
    wins = [[0] * n for _ in range(n)]; games = [[0] * n for _ in range(n)]; diff = collections.defaultdict(list)
    for k, (m0, m1) in cache.items():
        a, b, s = k.split('|')
        if a not in idx or b not in idx:
            continue
        i, j = idx[a], idx[b]
        games[i][j] += 1; games[j][i] += 1
        if m0 > m1: wins[i][j] += 1
        elif m1 > m0: wins[j][i] += 1
        diff[(a, b)].append(m0 - m1)
    elo = bt_fit(names, wins, games)
    anch = [x for x in names if x in TRUE]
    X = np.array([elo[idx[x]] for x in anch]); Y = np.array([TRUE[x] for x in anch])
    A_ = np.vstack([X, np.ones_like(X)]).T; coef = np.linalg.lstsq(A_, Y, rcond=None)[0]
    cal = coef[0] * elo + coef[1]
    from scipy.stats import spearmanr
    rs = spearmanr(X, Y).correlation
    resid = coef[0] * X + coef[1] - Y
    print()
    print('锚点校准:斜率 %.3f 截距 %.0f;锚点 Spearman %.3f;锚点残差 RMS %.0f 分(最大 %s %+.0f)' % (
        coef[0], coef[1], rs, float(np.sqrt(np.mean(resid ** 2))), anch[int(np.argmax(np.abs(resid)))], resid[int(np.argmax(np.abs(resid)))]))
    print()
    print('%-16s %8s %8s %6s | %s' % ('参赛者', '本地分', '天梯真分', '胜率', '对各家胜场(双席合计)'))
    order = sorted(range(n), key=lambda i: -cal[i])
    for i in order:
        tot_w = sum(wins[i]); tot_g = sum(games[i])
        cells = ' '.join('%s:%d/%d' % (names[j].replace('.py', '')[:6], wins[i][j], games[i][j]) for j in order if j != i)
        print('%-16s %8.0f %8s %5.1f%% | %s' % (names[i].replace('.py', '')[:16], cal[i], ('%.0f' % TRUE[names[i]]) if names[i] in TRUE else '-',
              100.0 * tot_w / max(1, tot_g), cells[:150]))
    json.dump({'names': names, 'elo_local': [float(c) for c in cal], 'coef': [float(c) for c in coef], 'spearman': float(rs),
               'wins': wins, 'games': games, 'seeds': SEEDS}, open(IDX + '/arena_latest.json', 'w'))
    print()
    print('落地 arena_latest.json;缓存 %s(%d 局)' % (CACHE, len(cache)))
