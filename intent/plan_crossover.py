# -*- coding: utf-8 -*-
# 决定性前置实验: 「按局面换整套计划」有没有头部空间?
# 判据 = 是否存在【交叉】: 同一个改动在某类开店抽签下为正、另一类下为负。
#   若有交叉 => 单一固定计划在数学上不可能最优, 计划选择有真实收益上界。
#   若某个改动在所有抽签下同号 => 那只是个全局更好/更差的常数, 选择器无事可做。
# 用 h2h(SE 480)才测得动。
import os, sys, json, math, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
DEV = '/home/mio/kaggriculture/dev'

def _w(args):
    ka, kb, seed, want_shops = args
    sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
    import kagsim, grand_arena as GA
    a = GA.load_agent(DEV + '/vN22c.py', 'a'); b = GA.load_agent(DEV + '/vN22c.py', 'b')
    for k, v in ka: a._P[k] = v
    for k, v in kb: b._P[k] = v
    g = kagsim.Game(int(seed))
    shops = None
    for st in range(719):
        o0, o1 = g.observe(0), g.observe(1)
        if st == 24 * 12 and want_shops:
            shops = tuple(sorted((o0.get('town') or {}).get('unlocked_shops') or []))
        g.step(a.agent(o0), b.agent(o1))
    f = g.observe(0)['farms']
    return (f[0]['money'], f[1]['money'], shops)

if __name__ == '__main__':
    from multiprocessing import Pool
    SEEDS = [1000003 + 7919 * i for i in range(60)]
    ARMS = {'sheep16': [('cap_sheep', 16)], 'sheep8': [('cap_sheep', 8)],
            'melon25': [('melon_cap', 25)], 'melon8': [('melon_cap', 8)],
            'straw20': [('straw_cap', 20)], 'wheat40': [('wheat_cap', 40)]}
    P = Pool(12)
    # 先取每个种子的开店抽签
    base = P.map(_w, [([], [], s, True) for s in SEEDS])
    shops = {s: r[2] for s, r in zip(SEEDS, base)}
    print('开店抽签(d12 时已解锁的店)的多样性: %d 个种子 -> %d 种不同组合'
          % (len(SEEDS), len(set(shops.values()))))
    # 按「是否有 YARN_STORE / 有几家奶店」分组
    def grp(sh):
        return ('有毛纺' if 'YARN_STORE' in sh else '无毛纺')
    cnt = collections.Counter(grp(v) for v in shops.values())
    print('分组:', dict(cnt))
    print()
    print('%-10s | %-22s | %-22s | %s' % ('臂', '有毛纺', '无毛纺', '交叉?'))
    print('-' * 88)
    for nm, kn in ARMS.items():
        r0 = P.map(_w, [(kn, [], s, False) for s in SEEDS])
        r1 = P.map(_w, [([], kn, s, False) for s in SEEDS])
        rows = []
        for i, s in enumerate(SEEDS):
            rows.append((grp(shops[s]), r0[i][0] - r0[i][1]))
            rows.append((grp(shops[s]), r1[i][1] - r1[i][0]))
        out = {}
        for g_ in ('有毛纺', '无毛纺'):
            v = np.array([x[1] for x in rows if x[0] == g_], float)
            if len(v) < 3: out[g_] = None; continue
            out[g_] = (v.mean(), v.std(ddof=1) / math.sqrt(len(v)), len(v))
        def fmt(t):
            return '—' if t is None else '%+7.0f ± %-5.0f (n=%d)' % t
        a_, b_ = out['有毛纺'], out['无毛纺']
        cross = ''
        if a_ and b_:
            if (a_[0] > 0) != (b_[0] > 0):
                z = abs(a_[0] - b_[0]) / math.sqrt(a_[1] ** 2 + b_[1] ** 2)
                cross = '★ 变号 (差 %.1fσ)' % z
            else:
                z = abs(a_[0] - b_[0]) / math.sqrt(a_[1] ** 2 + b_[1] ** 2)
                cross = '同号 (组间差 %.1fσ)' % z
        print('%-10s | %-22s | %-22s | %s' % (nm, fmt(a_), fmt(b_), cross))
