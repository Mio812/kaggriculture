# -*- coding: utf-8 -*-
# 意识②(回归版, 0914):用语料数据集训练「看到一方在第 d 天的可见状态(农场 + 店序 + 已卖)→ 它后面到终局各品还会卖多少」。
#   基线 A = 全体均值;基线 B = 店序表路线在同一天的未来卖量(现在 rollout 里对手模型的假设);模型 = 梯度提升(每品一个)。
#   评价:5 折 CV 的 MAE(按品), 与两个基线比。用法: DAY=9 python intent/supply_predictor.py
import os, sys, json, collections, random
import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.model_selection import KFold
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); import kagsim
DAY = int(os.environ.get('DAY', '9')); ITEMS = ['WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER']
SHOPS = ['BAKERY', 'BRUNCH_SPOT', 'FARMERS_MARKET', 'ICE_CREAM_SHOP', 'PET_CAFE', 'PIZZA_SHOP', 'SMOOTHIE_SHOP', 'YARN_STORE']
rows = [r for r in json.load(open('/mnt/d/kaggle/data/index/supply_dataset_0914.json')) if r['day'] == DAY]
print('样本', len(rows), 'day', DAY)
def feat(r):
    ff = r['feat']; sh = r['shops']; cnt = [sum(1 for s in sh if s == k) for k in SHOPS]
    return [ff['crop_' + k] for k in ITEMS[:5]] + [ff['anim_' + k] for k in ('GOOSE', 'COW', 'SHEEP')] + [ff['empty'], ff['quads'], ff['units'], ff['money'] / 1000.0] + cnt + [r['sold_sofar'][it] for it in ITEMS] + [r['shed'][it] for it in ITEMS] + [r.get('score') or 0]
X = np.array([feat(r) for r in rows], dtype=float); Y = np.array([[r['future']['end'][it] for it in ITEMS] for r in rows], dtype=float)
# 基线 B:店序表路线的未来卖量(路线单机重放, 从 DAY 起到终局的卖量)
V = json.load(open('/mnt/d/kaggle/data/index/routes_tetsutani_v4.json')); ROUTES = {int(k): v for k, v in V['routes'].items()}; TABLE = {tuple(k.split('|')): int(v) for k, v in V['table'].items()}
NOSW = set(V.get('noswitch') or []); END_STEP = int(V.get('endgame_step', 648)); END_ROUTE = int(V.get('endgame_route', 2)); PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
def full_route(rid):
    T = ROUTES[rid]; return T if (rid in NOSW or rid >= 13) else T[:END_STEP] + ROUTES[END_ROUTE][END_STEP:]
rfut = {}
for rid in ROUTES:
    g = kagsim.Game(1000003); T = full_route(rid); s0 = None
    for t in range(719):
        if t == DAY * 24: s0 = dict(g.telemetry(0)['sold_by_item'])
        g.step(T[t], PASS)
    s1 = g.telemetry(0)['sold_by_item']; rfut[rid] = np.array([s1[it] - s0[it] for it in ITEMS], dtype=float)
B = np.array([rfut[TABLE.get(tuple(r['shops'][:2]), 0)] for r in rows])
maeA = np.abs(Y - Y.mean(0)).mean(0); maeB = np.abs(Y - B).mean(0)
kf = KFold(5, shuffle=True, random_state=0); pred = np.zeros_like(Y)
for tr, te in kf.split(X):
    for i in range(Y.shape[1]):
        m = HistGradientBoostingRegressor(max_iter=200, learning_rate=0.08, max_leaf_nodes=31, random_state=0).fit(X[tr], Y[tr, i]); pred[te, i] = m.predict(X[te])
maeM = np.abs(Y - pred).mean(0)
print('%-11s %8s %8s %8s %8s' % ('品', '均值', '基线均值', '基线表路线', '模型CV'))
for i, it in enumerate(ITEMS): print('%-11s %8.1f %8.1f %8.1f %8.1f' % (it, Y[:, i].mean(), maeA[i], maeB[i], maeM[i]))
print('合计 MAE: 均值基线 %.1f | 表路线基线 %.1f | 模型 %.1f' % (maeA.sum(), maeB.sum(), maeM.sum()))
# 特征重要性(粗):按品用全量拟合后的 permutation 简版略;保存模型供线上试验
import pickle
models = [HistGradientBoostingRegressor(max_iter=200, learning_rate=0.08, max_leaf_nodes=31, random_state=0).fit(X, Y[:, i]) for i in range(Y.shape[1])]
pickle.dump({'day': DAY, 'items': ITEMS, 'models': models}, open('/mnt/d/kaggle/data/index/supply_predictor_d%d.pkl' % DAY, 'wb')); print('saved supply_predictor_d%d.pkl' % DAY)
