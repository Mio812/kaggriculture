# -*- coding: utf-8 -*-
# 多强者共性提取(USER 0910:「用收集到的强模型研究 + 集成,反哺自研 agent」)。
#
# 为什么是「多强者共性」而不是「对照某一个强者」:
#   0910d 已把根因统一 —— **适应度/对照里只有一个对手 = 特攻**,当天踩了三次
#   (金池路线换对手 −19k~−118k · 簇 CEM h2h 70% 真留出集 −10.9pp · plan_crossover 变号符号相反)。
#   ⇒ 只取【所有强者都朝同一方向偏离我们】的维度, 个体特质自然被过滤掉。
#
# 强者(全部本地可跑, 已验):
#   vF1_r5.py  = yhay81 three-day-shop-router 本地编译版(我方打包版天梯 2396)
#   _r5x.py    = r5 + 我方市场层
#   v48_agent.py = 独立血统(no-r5-doctrine:v48 才独立, r 0.73-0.77)
import os, sys, json, math, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
DEV = '/home/mio/kaggriculture/dev'
MOVES = ('NORTH', 'SOUTH', 'EAST', 'WEST')
ITEMS = ('WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER')
STRONG = ['vF1_r5.py', '_r5x.py', 'v48_agent.py']


def _w(args):
    opp, seed, seat = args
    sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
    import kagsim, grand_arena as GA
    me = GA.load_agent(DEV + '/vN22c.py', 'm')
    op = GA.load_agent(DEV + '/' + opp, 'o')
    PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
    g = kagsim.Game(int(seed))
    C = [collections.Counter(), collections.Counter()]
    board = {}
    for t in range(719):
        o0, o1 = g.observe(0), g.observe(1)
        try:
            A = me.agent(o0 if seat == 0 else o1)
        except Exception:
            A = dict(PASS)
        try:
            B = op.agent(o1 if seat == 0 else o0)
        except Exception:
            B = dict(PASS)
        for w, act in ((0, A), (1, B)):
            for o in [act.get('farmer')] + list(act.get('hands') or []):
                if o: C[w][o[0]] += 1
            for mo in (act.get('market') or []):
                if not mo: continue
                C[w]['MKT_' + mo[0]] += 1
                if mo[0] == 'SELL' and len(mo) > 2 and isinstance(mo[1], str):
                    C[w]['sell_' + mo[1]] += 1
        if t in (15 * 24 + 23, 25 * 24 + 23):
            for w in (0, 1):
                idx = (seat if w == 0 else 1 - seat)
                f = (o0 if seat == 0 else o1)['farms'][idx]
                for row in f['tiles']:
                    for tt in (row if isinstance(row, list) else [row]):
                        if tt is None: C[w]['d%d_EMPTY' % (t // 24)] += 1
                        elif isinstance(tt, dict):
                            if tt.get('animal'): C[w]['d%d_ANIMAL' % (t // 24)] += 1
                            elif tt.get('kind') == 'PLANT': C[w]['d%d_PLANT' % (t // 24)] += 1
                            elif tt.get('kind') == 'WEED': C[w]['d%d_WEED' % (t // 24)] += 1
        if seat == 0: g.step(A, B)
        else: g.step(B, A)
    f = g.observe(0)['farms']
    m0, m1 = (f[0]['money'], f[1]['money']) if seat == 0 else (f[1]['money'], f[0]['money'])
    C[0]['MONEY'] = m0; C[1]['MONEY'] = m1
    return opp, dict(C[0]), dict(C[1])


if __name__ == '__main__':
    from multiprocessing import Pool
    NS = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    SEEDS = [1000003 + 7919 * (i + 200) for i in range(NS)]     # 全新种子块
    jobs = [(o, s, seat) for o in STRONG for s in SEEDS for seat in (0, 1)]
    print('多强者共性提取:%d 强者 × %d 种子 × 双席 = %d 局(全新种子块)' % (len(STRONG), NS, len(jobs)), flush=True)
    res = Pool(12).map(_w, jobs)
    mine = collections.defaultdict(list); theirs = collections.defaultdict(lambda: collections.defaultdict(list))
    for opp, a, b in res:
        for k, v in a.items(): mine[(opp, k)].append(v)
        for k, v in b.items(): theirs[opp][k].append(v)
    KEYS = set()
    for opp in STRONG:
        KEYS |= set(theirs[opp].keys())
    for (o, k) in mine: KEYS.add(k)
    rows = []
    for k in sorted(KEYS):
        vals = []
        for opp in STRONG:
            m = np.mean(mine.get((opp, k), [0]) or [0])
            t = np.mean(theirs[opp].get(k, [0]) or [0])
            vals.append((m, t))
        if max(max(m, t) for m, t in vals) < 3 and k != 'MONEY':
            continue
        d = [t - m for m, t in vals]          # 强者 − 我方
        same = all(x > 0 for x in d) or all(x < 0 for x in d)
        rows.append((k, vals, d, same))
    print()
    print('=' * 108)
    print('★ 三个强者【全部同向】偏离我方的维度(个体特质已被过滤)')
    print('=' * 108)
    print('%-22s %10s | %s' % ('维度', '我方均值', ' '.join('%-22s' % ('%s 差' % o[:12]) for o in STRONG)))
    sel = [r for r in rows if r[3]]
    sel.sort(key=lambda r: -abs(np.mean(r[2]) / max(1.0, np.mean([v[0] for v in r[1]]))))
    for k, vals, d, _ in sel:
        mm = np.mean([v[0] for v in vals])
        rel = 100.0 * np.mean(d) / max(1e-9, mm)
        print('%-22s %10.0f | %s  均 %+9.0f (%+.0f%%)'
              % (k, mm, ' '.join('%+9.0f            ' % x for x in d), np.mean(d), rel))
    print()
    print('  —— 以下为【方向不一致】的维度(个体特质, 不可作为共性证据)——')
    ns = [r for r in rows if not r[3]]
    print('  ' + ', '.join(r[0] for r in ns[:30]))
