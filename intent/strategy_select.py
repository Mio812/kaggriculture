# -*- coding: utf-8 -*-
# 策略驱动选材:用策略规格的结构变量(不是对局结果)给拼接带打分 —— 综合分 = z(卖毛) + z(d20 麦格) + z(卖肥) − z(雇工) − z(买饲料);
# 输出 tape_matrix 格式的分表(winrate = 综合分归一化, diff = 0)供 build_router6 用。用法: python intent/strategy_select.py <out scores json>
import os, sys, json, numpy as np
IDX = '/mnt/d/kaggle/data/index'; AN = '/mnt/d/kaggle/data/analysis'
L = {r['key']: r for r in json.load(open(IDX + '/strategy_ledger.json'))}
K2 = {os.path.basename(r['cand'])[:-5]: r for r in json.load(open(IDX + '/splice_feelB_k2.json'))}
E = {os.path.basename(r['cand'])[:-5]: r['winrate'] for r in json.load(open(IDX + '/splice_feelB_elite.json'))}
keys = [k for k in K2 if k in L]
def f(r):
    d = r['days']
    return [sum(x['sell'][4] for x in d), (d[20]['s']['crops'][0] if d[20]['s'] else np.nan), sum(x['sell'][6] for x in d), sum(x['hires'] for x in d), sum(x['buy_feed'] for x in d)]
X = np.array([f(L[k]) for k in keys], dtype=float)
ok = ~np.isnan(X).any(axis=1); keys = [k for k, o in zip(keys, ok) if o]; X = X[ok]
Z = (X - X.mean(0)) / (X.std(0) + 1e-9)
comp = Z[:, 0] + Z[:, 1] + Z[:, 2] - Z[:, 3] - Z[:, 4]
comp01 = (comp - comp.min()) / (comp.max() - comp.min())
rows = [dict(cand=K2[k]['cand'], winrate=float(comp01[i]), diff=0.0, per=[]) for i, k in enumerate(keys)]
rows.sort(key=lambda r: -r['winrate'])
json.dump(rows, open(sys.argv[1], 'w'))
print('策略综合分:%d 条;前 10 名(综合分 | 对强者 elite | 旧池 K2 | 卖毛/d20麦/卖肥/雇工/饲料):' % len(rows))
order = np.argsort(-comp)
for i in order[:10]:
    k = keys[i]
    print('  %-22s %-14s %5.2f | %5.1f%% | %5.1f%% | %s' % (k[:22], (L[k]['name'] or '')[:14], comp[i], 100 * E.get(k, float('nan')), 100 * K2[k]['winrate'], '/'.join('%.0f' % v for v in X[i])))
top = order[:120]
print('综合分前 120 的 elite 均值 %.1f%%(全体 %.1f%%), 旧池均值 %.1f%%(全体 %.1f%%)' % (100 * np.mean([E.get(keys[i], 0) for i in top]), 100 * np.mean(list(E.values())), 100 * np.mean([K2[keys[i]]['winrate'] for i in top]), 100 * np.mean([r['winrate'] for r in K2.values()])))
