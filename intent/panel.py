# -*- coding: utf-8 -*-
# 活体标定面板 —— 用【天梯真分已知】的 agent 互相直接对打, 校准本地仪器。
#
# 为什么必须换掉录带尺(0910 实测, 修好错位之后依然成立):
#   elite 录带池 160 局    天梯真分
#     vN22c  40.0%         1368.5
#     vF1_r5 39.4%         2396-2525   <== 天梯高一千分, 录带池上量不出差别
#     tt_pub 55.0%         1642.0
#   ⇒ 录带尺的排序与天梯【完全不一致】。它测的是「打赢一段冻结的剧本」,
#     天梯测的是「打赢一个会反应的活人」, 这是两回事。
#   佐证: 录带存活率随对局时 rating 单调下降(1.18→0.92, corr −0.227),
#         对手越强, 冻结后掉得越多 ⇒ 录带尺系统性低估榜顶。
#
# 本仪器:
#   ① 面板内部循环赛 —— 先验收仪器本身: 排序必须与天梯真分一致, 否则不许用
#   ② 任何候选打完面板后, 用逻辑斯蒂拟合反推【隐含天梯分】
#   ③ 双方都会反应, 种子无限, 不依赖任何录带
import os, sys, math, json, itertools, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
DEV = '/home/mio/kaggriculture/dev'

# (文件, 天梯真分, 出处) —— 全部是我们【自己提交过、拿到过真分】的 agent, 免费的带标签标定集。
# ⚠️ vF1_r5 是裸 r5, 我们从没单独提交过它; 2460 是 r5x(2524.8)/r5s4(2396.1)的均值, 有不确定性。
PANEL = [('vF1_r5.py', 2460.0, 'r5x 2524.8 / r5s4 2396.1 均值(裸 r5 未单独提交)'),
         ('tt_pub.py', 1923.6, '56098092(0909 09:xx 读数;0908 为 1642, 仍在爬)'),
         ('vN22c.py', 1368.5, '56086297'),
         ('vN12q.py', 1350.5, '55977538'),
         ('vN22a.py', 1248.9, '56034230'),
         ('vN14a.py', 1133.6, '56008290'),
         ('vN12t.py', 1128.6, '55982748'),
         ('vN12o.py', 1085.5, '55974501'),
         ('vN42a.py', 1085.3, '56045764'),
         ('vNB7_sub.py', 1072.1, '56061467'),
         ('vN12n.py', 1022.3, '55973463')]


def _w(args):
    pa, pb, seed = args
    sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
    import kagsim, grand_arena as GA
    PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
    a = GA.load_agent(DEV + '/' + pa, 'a')
    b = GA.load_agent(DEV + '/' + pb, 'b')
    g = kagsim.Game(int(seed))
    e = 0
    for _ in range(719):
        o0, o1 = g.observe(0), g.observe(1)
        try:
            A = a.agent(o0)
        except Exception:
            A = dict(PASS); e += 1
        try:
            B = b.agent(o1)
        except Exception:
            B = dict(PASS); e += 1
        g.step(A, B)
    f = g.observe(0)['farms']
    return float(f[0]['money']), float(f[1]['money']), e


def elo_expect(ra, rb):
    return 1.0 / (1.0 + 10 ** ((rb - ra) / 400.0))


if __name__ == '__main__':
    from multiprocessing import Pool
    N = int(os.environ.get('NSEED', '16'))
    SEEDS = [1000003 + 7919 * i for i in range(N)]     # 全部 < 2510000(留出块外)
    cand = sys.argv[1:]                                 # 额外候选, 只打面板不进面板
    names = [p[0] for p in PANEL]
    elo = {p[0]: p[1] for p in PANEL}

    print('活体面板: %d 个已知分 agent%s;每对 %d 种子 × 双向 = %d 局'
          % (len(PANEL), (' + %d 个候选' % len(cand)) if cand else '', N, 2 * N))
    for f, r, src in PANEL:
        print('   %-12s 天梯 %6.1f   (%s)' % (f.replace('.py', ''), r, src))
    print(flush=True)

    pairs = list(itertools.combinations(names, 2)) + [(c, n) for c in cand for n in names]
    P = Pool(12, maxtasksperchild=1)
    W = collections.defaultdict(lambda: [0, 0])         # (a,b) -> [a 胜, 总]
    for pa, pb in pairs:
        wa = tot = err = 0
        for x, y in ((pa, pb), (pb, pa)):               # 双向, 消席位偏
            r = P.map(_w, [(x, y, s) for s in SEEDS])
            for m0, m1, e in r:
                err += e
                tot += 1
                if (m0 > m1) == (x == pa):
                    wa += 1
        W[(pa, pb)] = [wa, tot]
        print('  %-12s vs %-12s : %2d/%2d = %5.1f%%   异常 %d'
              % (pa.replace('.py', ''), pb.replace('.py', ''), wa, tot, 100.0 * wa / tot, err), flush=True)
    P.close(); P.join()

    print()
    print('=' * 78)
    print('① 仪器验收: 面板内部排序是否与天梯一致')
    print('=' * 78)
    ok = bad = 0
    for (pa, pb), (wa, tot) in W.items():
        if pa not in elo or pb not in elo:
            continue
        exp = elo_expect(elo[pa], elo[pb])
        obs = wa / float(tot)
        agree = (exp > 0.5) == (obs > 0.5)
        ok += agree; bad += (not agree)
        print('  %-12s vs %-12s  天梯预期 %5.1f%%  实测 %5.1f%%  %s'
              % (pa.replace('.py', ''), pb.replace('.py', ''), 100 * exp, 100 * obs,
                 '一致' if agree else '★方向不一致'))
    print('  => 方向一致 %d/%d' % (ok, ok + bad))

    if cand:
        print()
        print('=' * 78)
        print('② 候选的隐含天梯分(对面板的胜率做 Elo 反推)')
        print('=' * 78)
        for c in cand:
            lo, hi = 500.0, 3500.0
            for _ in range(60):                          # 二分找使预期胜场=实测胜场的 Elo
                mid = (lo + hi) / 2
                pred = sum(elo_expect(mid, elo[n]) * W[(c, n)][1] for n in names)
                act = sum(W[(c, n)][0] for n in names)
                if pred < act:
                    lo = mid
                else:
                    hi = mid
            tw = sum(W[(c, n)][0] for n in names); tn = sum(W[(c, n)][1] for n in names)
            print('  %-14s 对面板总胜 %d/%d = %5.1f%%   =>  隐含天梯分 %.0f'
                  % (c.replace('.py', ''), tw, tn, 100.0 * tw / tn, (lo + hi) / 2))
    json.dump({'%s|%s' % k: v for k, v in W.items()}, open('/mnt/d/kaggle/data/index/panel.json', 'w'))
