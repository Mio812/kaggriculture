# -*- coding: utf-8 -*-
# 市场层 RL · 训练与验收(0923):在一步反事实样本上拟合优势模型 A(s, item, frac),验收只认【同状态跨动作】的序;
#   贪心策略 π(s) = argmax_a Â(s,a),若最大优势 < MIN_ADV 则不动(= 用包自带市场层)⇒ 保守改进, 天然含"不作为"动作。
#   用法: [MIN_GROUP=2] [FOLDS=5] [MODEL_OUT=index/mktmodel_0923.txt] python rl/train_market.py
import os, sys, json, glob, collections
import numpy as np, pandas as pd, lightgbm as lgb
from sklearn.model_selection import GroupKFold
AN = '/mnt/d/kaggle/data/analysis'; SRC = AN + '/rl/market'; FOLDS = int(os.environ.get('FOLDS', '5'))
ITEMS = ['WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER']
rows = []
for f in glob.glob(SRC + '/*.json'):
    r = json.load(open(f))
    for b in r['branches']:
        d = dict(b['f']); d.update({'adv': b['adv'], 'margin': b['margin'], 'won': b['won'], 'seed': r['seed'], 'opp': r['opp'], 'seat': r['seat'],
                                    'step': b['step'], 'frac': b['frac'], 'base_margin': r['base_margin']})
        for it in ITEMS: d['act_' + it] = int(b['item'] == it)
        d['act_qty'] = d.get('shed_' + b['item'], 0) * [0.0, 0.25, 0.5, 1.0][b['frac']]
        d['act_shed'] = d.get('shed_' + b['item'], 0); d['act_px'] = d.get('px_' + b['item'], 0); d['act_mi'] = d.get('mi_' + b['item'], 0); d['act_sold'] = d.get('sold_' + b['item'], 0)
        rows.append(d)
df = pd.DataFrame(rows)
if df.empty: print('无样本'); sys.exit(0)
df['grp'] = df['seed'].astype(str) + '_' + df['seat'].astype(str)
drop = {'adv', 'margin', 'won', 'seed', 'opp', 'grp', 'base_margin'}
feat = [c for c in df.columns if c not in drop and pd.api.types.is_numeric_dtype(df[c])]
print('样本 %d 条 / %d 局;特征 %d;优势 >0 %.0f%% 中位 %+.0f' % (len(df), df['grp'].nunique(), len(feat), 100 * (df['adv'] > 0).mean(), df['adv'].median()))
gkf = GroupKFold(n_splits=min(FOLDS, df['grp'].nunique())); oof = pd.Series(np.nan, index=df.index); imps = collections.Counter()
params = dict(objective='regression', learning_rate=0.04, num_leaves=15, min_data_in_leaf=25, feature_fraction=0.8, bagging_fraction=0.8, bagging_freq=1, lambda_l2=10.0, verbose=-1, num_threads=8)
for tr_i, te_i in gkf.split(df, groups=df['grp']):
    m = lgb.train(params, lgb.Dataset(df.iloc[tr_i][feat], df.iloc[tr_i]['adv']), num_boost_round=300)
    oof.iloc[te_i] = m.predict(df.iloc[te_i][feat])
    for k, v in zip(feat, m.feature_importance('gain')): imps[k] += v
df['pred'] = oof
# 验收 1: 留出预测与真实优势的相关 + 按预测分桶的真实优势
c = np.corrcoef(df['pred'], df['adv'])[0, 1]
q = pd.qcut(df['pred'], 5, labels=False, duplicates='drop')
print('留出 相关 %.3f | 按预测五分位的真实优势均值: %s' % (c, [int(df.loc[q == i, 'adv'].mean()) for i in sorted(set(q.dropna()))]))
# 验收 2: 决策规则 —— 只在 Â > 阈值 时动作, 报"被选中的动作"的真实优势
for thr in (0, 200, 500, 1000, 2000):
    sel = df[df['pred'] > thr]
    if len(sel) >= 10:
        print('  阈值 %5d: 触发 %4d 条 (%.0f%%) | 真实优势 均 %+.0f 中位 %+.0f | >0 占 %.0f%%' % (thr, len(sel), 100 * len(sel) / len(df), sel['adv'].mean(), sel['adv'].median(), 100 * (sel['adv'] > 0).mean()))
top = sorted(imps.items(), key=lambda kv: -kv[1])[:15]; tot = sum(imps.values()) or 1
print('特征重要度:', ', '.join('%s %.0f%%' % (k, 100 * v / tot) for k, v in top))
if os.environ.get('MODEL_OUT'):
    m = lgb.train(params, lgb.Dataset(df[feat], df['adv']), num_boost_round=300); m.save_model(os.environ['MODEL_OUT'])
    json.dump(feat, open(os.environ['MODEL_OUT'] + '.feat.json', 'w')); print('saved', os.environ['MODEL_OUT'])
