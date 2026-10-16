# -*- coding: utf-8 -*-
# 开店抽签 × 基因组:同一批 A/B 种子, 列出每局开的店(PASS 局读 town.unlocked_shops), 与两基因组的单机钱并排。
# 问题:herd17 在部分种子 −25k —— 是不是「没开奶店 / 没开毛线店」的局?(drain-is-stochastic:外生随机 = 开店抽签, d3 起可观测)
import os, sys, json, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/intent')
from scale_probe import _w, SIM
sys.path.insert(0, SIM)
import kagsim
MILK_SHOPS = {'ICE_CREAM_SHOP', 'PIZZA_SHOP', 'SMOOTHIE_SHOP'}
STRAW_SHOPS = {'BRUNCH_SPOT', 'FARMERS_MARKET', 'ICE_CREAM_SHOP', 'SMOOTHIE_SHOP'}


def shops_of(seed):
    g = kagsim.Game(int(seed)); P = {'farmer': ['PASS'], 'hands': [], 'market': []}
    for _ in range(719): g.step(P, P)
    return list(g.observe(0)['town']['unlocked_shops'])


if __name__ == '__main__':
    from multiprocessing import Pool
    N = int(os.environ.get('NSEED', '24'))
    SEEDS = [1000003 + 7919 * (i + 2100) for i in range(N)]
    paths = sys.argv[1:]
    P = Pool(12, maxtasksperchild=2)
    res = {p: P.map(_w, [(p, s) for s in SEEDS]) for p in paths}
    shops = P.map(shops_of, SEEDS)
    P.close(); P.join()
    print('%-9s %-3s %-4s %-4s %-4s | %s | %s' % ('种子', '奶店', '毛店', '莓店', '店数', '  '.join('%10s' % os.path.basename(p)[:10] for p in paths), 'Δ(末−首)'))
    rows = []
    for k, s in enumerate(SEEDS):
        sh = shops[k]; c = collections.Counter(sh)
        nm = sum(v for n, v in c.items() if n in MILK_SHOPS); nw = c.get('YARN_STORE', 0) * 2; ns = sum(v for n, v in c.items() if n in STRAW_SHOPS)
        ms = [res[p][k]['money'] for p in paths]
        rows.append((nm, nw, ns, ms))
        print('%-9d %-3d %-4d %-4d %-4d | %s | %+8.0f   %s' % (s, nm, nw, ns, len(sh), '  '.join('%10.0f' % m for m in ms), ms[-1] - ms[0], ','.join(x[:4] for x in sh)))
    for name, idx in (('奶店 0 vs ≥1', 0), ('毛店 0 vs ≥1', 1)):
        a = [r[3][-1] - r[3][0] for r in rows if r[idx] == 0]; b = [r[3][-1] - r[3][0] for r in rows if r[idx] > 0]
        if a and b:
            print('%s:  Δ 均 %+.0f (n=%d)  vs  %+.0f (n=%d)' % (name, np.mean(a), len(a), np.mean(b), len(b)))
