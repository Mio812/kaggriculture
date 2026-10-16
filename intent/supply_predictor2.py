# -*- coding: utf-8 -*-
# 意识②(回归版 v2, 0914):按决策日 DAY 训练 (a) 各品未来各窗口卖量(w12/w15/…/end), (b) 未来支出, (c) 未来收入;
#   比较 梯度提升 vs 岭回归(线性可只带权重上线, 不依赖线上 sklearn);5 折 CV MAE;保存两种模型(pkl + 线性权重 json)。
#   用法: DAY=9 python intent/supply_predictor2.py
import os, sys, json
import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.model_selection import KFold
DAY = int(os.environ.get('DAY', '9')); ITEMS = ['WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER']
SHOPS = ['BAKERY', 'BRUNCH_SPOT', 'FARMERS_MARKET', 'ICE_CREAM_SHOP', 'PET_CAFE', 'PIZZA_SHOP', 'SMOOTHIE_SHOP', 'YARN_STORE']
rows = [r for r in json.load(open('/mnt/d/kaggle/data/index/supply_dataset_0914.json')) if r['day'] == DAY]
WIN = sorted([k for k in rows[0]['future'] if k != 'end'], key=lambda k: int(k[1:])) + ['end']
print('样本', len(rows), 'day', DAY, '窗口', WIN)
def feat(r):
    ff = r['feat']; sh = r['shops']; cnt = [sum(1 for s in sh if s == k) for k in SHOPS]
    return [ff['crop_' + k] for k in ITEMS[:5]] + [ff['anim_' + k] for k in ('GOOSE', 'COW', 'SHEEP')] + [ff['empty'], ff['quads'], ff['units'], ff['money'] / 1000.0] + cnt + [r['sold_sofar'][it] for it in ITEMS] + [r['shed'][it] for it in ITEMS]
FEAT_NAMES = ['crop_' + k for k in ITEMS[:5]] + ['anim_' + k for k in ('GOOSE', 'COW', 'SHEEP')] + ['empty', 'quads', 'units', 'money_k'] + ['shop_' + s for s in SHOPS] + ['sold_' + it for it in ITEMS] + ['shed_' + it for it in ITEMS]
X = np.array([feat(r) for r in rows], dtype=float)
targets = {}
for w in WIN:
    for it in ITEMS: targets['%s:%s' % (w, it)] = np.array([r['future'][w][it] for r in rows], dtype=float)
targets['spend_future'] = np.array([r['spend_future'] for r in rows], dtype=float); targets['rev_future'] = np.array([r['rev_future'] for r in rows], dtype=float)
kf = KFold(5, shuffle=True, random_state=0); res = {}
mu = X.mean(0); sd = X.std(0) + 1e-9; Xs = (X - mu) / sd
for name, y in targets.items():
    pg = np.zeros_like(y); pl = np.zeros_like(y)
    for tr, te in kf.split(X):
        pg[te] = HistGradientBoostingRegressor(max_iter=150, learning_rate=0.1, max_leaf_nodes=31, random_state=0).fit(X[tr], y[tr]).predict(X[te])
        pl[te] = Ridge(alpha=3.0).fit(Xs[tr], y[tr]).predict(Xs[te])
    res[name] = (np.abs(y - y.mean()).mean(), np.abs(y - pg).mean(), np.abs(y - pl).mean())
print('%-22s %9s %9s %9s' % ('目标', '均值基线', 'GBM', '岭回归'))
for name in ['end:%s' % it for it in ITEMS] + ['spend_future', 'rev_future']: print('%-22s %9.1f %9.1f %9.1f' % ((name,) + res[name]))
tot = lambda i: sum(res['end:%s' % it][i] for it in ITEMS); print('end 合计 MAE: 均值 %.1f | GBM %.1f | 岭 %.1f' % (tot(0), tot(1), tot(2)))
# 保存:线性权重(json, 线上可用)与 GBM(pkl)
lin = {'day': DAY, 'features': FEAT_NAMES, 'mu': mu.tolist(), 'sd': sd.tolist(), 'windows': WIN, 'items': ITEMS, 'coef': {}, 'intercept': {}}
for name, y in targets.items():
    m = Ridge(alpha=3.0).fit(Xs, y); lin['coef'][name] = m.coef_.tolist(); lin['intercept'][name] = float(m.intercept_)
json.dump(lin, open('/mnt/d/kaggle/data/index/supply_linear_d%d.json' % DAY, 'w'))
import pickle
gbm = {name: HistGradientBoostingRegressor(max_iter=150, learning_rate=0.1, max_leaf_nodes=31, random_state=0).fit(X, y) for name, y in targets.items()}
pickle.dump({'day': DAY, 'features': FEAT_NAMES, 'models': gbm, 'windows': WIN, 'items': ITEMS}, open('/mnt/d/kaggle/data/index/supply_gbm_d%d.pkl' % DAY, 'wb'))
print('saved supply_linear_d%d.json / supply_gbm_d%d.pkl' % (DAY, DAY))
