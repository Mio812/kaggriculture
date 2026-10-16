# -*- coding: utf-8 -*-
# 决策点价值模型训练与验收(0922):在 features.csv 上做 GroupKFold(按条目 eid)交叉验证, 目标 = 组内中心化差额;
#   验收只认【同组(同状态同未来)跨候选】的序:Spearman / top-1 遗憾 / top-1 胜率, 与四个基线(表模型 rollout 胜率与差额 / 活体模型 rollout / 带级先验 / 随机)并列。
#   用法: python rl/valmodel/train_valmodel.py [MIN_GROUP=3] [FOLDS=5]   → 报表 + analysis/rl/valdata/model_cv.json;MODEL_OUT=path 保存全量模型(lightgbm txt)
import os, sys, json, math, collections
import numpy as np, pandas as pd, lightgbm as lgb
from sklearn.model_selection import GroupKFold
OUT = '/mnt/d/kaggle/data/analysis/rl/valdata'; MIN_GROUP = int(os.environ.get('MIN_GROUP', '3')); FOLDS = int(os.environ.get('FOLDS', '5'))
SRC = os.environ.get('SRC', OUT + '/features_clean.csv'); df = pd.read_csv(SRC, low_memory=False)
if 'singleton' in df.columns: df = df[~df['singleton'].astype(bool)]   # 排序训练只用 ≥2 候选的组
for c in ('_err', '_roll_err', '_tape_err'):
    if c in df.columns: df = df[df[c].isna()]
df = df.dropna(subset=['margin'])
# 组 = 上下文(同 seed/店序/席位/本体/对手) ;条目 = eid(GroupKFold 单位, 同条目的不同未来 k 不跨折)
df['grp'] = df['ctx']; df['gsize'] = df.groupby('grp')['rid'].transform('size')
df['margin_c'] = df['margin'] - df.groupby('grp')['margin'].transform('mean')
df['key'] = df['key'].astype('category').cat.codes
drop = {'ctx', 'eid', 'src', 'body', 'opp', 'rid', 'margin', 'won', 'k', 'seed', 'grp', 'gsize', 'margin_c', 'shops', 'exp_key', 'ctx_key', 'forced_ok', 'tape_hash', 'empty_tape', 'singleton', 'stale', 'key'}   # key 不进模型(线上无类别映射)
feat_cols = [c for c in df.columns if c not in drop and not c.startswith('_') and pd.api.types.is_numeric_dtype(df[c])]
print('rows %d, groups %d (>=%d: %d), features %d' % (len(df), df['grp'].nunique(), MIN_GROUP, (df.groupby('grp').size() >= MIN_GROUP).sum(), len(feat_cols)))
print('by src:', df.groupby('src').size().to_dict())


def spearman(x, y):
    if len(x) < 3 or np.std(x) == 0 or np.std(y) == 0: return np.nan
    return pd.Series(x).rank().corr(pd.Series(y).rank())


def evaluate(d, score_col, name, mask_src=None):
    rows = []
    for g, sub in d.groupby('grp'):
        if len(sub) < MIN_GROUP: continue
        if mask_src and sub['src'].iloc[0] not in mask_src: continue
        s = sub[score_col].values; y = sub['margin'].values
        if np.all(np.isnan(s)): continue
        s = np.where(np.isnan(s), -1e18, s); top = int(np.argmax(s))
        rows.append((spearman(s, y), y.max() - y[top], float(y[top] > 0), float((y > 0).mean())))
    if not rows: return None
    a = np.array(rows, dtype=float)
    return {'name': name, 'groups': len(rows), 'rho': float(np.nanmean(a[:, 0])), 'regret': float(a[:, 1].mean()), 'top1_win': float(a[:, 2].mean()), 'rand_win': float(a[:, 3].mean())}


# 带级先验(留组): 每个 rid 在【训练折】里的组内中心化差额均值
def add_prior(tr, te):
    agg = tr.groupby('rid')['margin_c'].agg(['sum', 'count'])
    te = te.copy(); te['prior_mg'] = te['rid'].map(agg['sum'] / agg['count']).fillna(0.0); te['prior_n'] = te['rid'].map(agg['count']).fillna(0)
    tr = tr.copy(); s = tr['rid'].map(agg['sum']); n = tr['rid'].map(agg['count'])
    tr['prior_mg'] = ((s - tr['margin_c']) / (n - 1).replace(0, np.nan)).fillna(0.0); tr['prior_n'] = (n - 1)   # 训练行: 去掉自身
    return tr, te


if os.environ.get('TRANSFER') == '1':   # 迁移检验: 旧本体(h12)数据训 → 新本体(h16 vs v13/V53)数据测
    tr_all = df[df['body'] == 'h12']; te_all = df[df['body'] == 'h16']
    tr, te = add_prior(tr_all, te_all); cols = feat_cols + ['prior_mg', 'prior_n']
    params_t = dict(objective='regression', learning_rate=0.03, num_leaves=31, min_data_in_leaf=40, feature_fraction=0.8, bagging_fraction=0.8, bagging_freq=1, lambda_l2=5.0, verbose=-1, num_threads=8)
    mdl = lgb.train(params_t, lgb.Dataset(tr[cols], tr['margin_c']), num_boost_round=300)
    te = te.copy(); te['pred_reg'] = mdl.predict(te[cols]); te['prior_all'] = te['prior_mg']; te['rand'] = np.random.RandomState(0).rand(len(te))
    print('==== 迁移检验: 训 h12 本体 %d 行 → 测 h16 本体 %d 行(组 ≥%d)' % (len(tr), len(te), MIN_GROUP))
    for col, name in (('pred_reg', 'LGB 回归(仅旧数据训)'), ('ro_tab_win', '基线: 表模型 rollout 胜率'), ('ro_tab_mg', '基线: 表模型 rollout 差额'), ('ro_live_win', '基线: 活体模型 rollout 胜率'), ('ro_live_mg', '基线: 活体模型 rollout 差额'), ('prior_all', '基线: 带级先验(旧数据)'), ('rand', '基线: 随机')):
        r = evaluate(te, col, name)
        if r: print('  %-34s %6d %7.3f %+10.0f %8.1f%% %8.1f%%' % (r['name'], r['groups'], r['rho'], r['regret'], 100 * r['top1_win'], 100 * r['rand_win']))
    sys.exit(0)
gkf = GroupKFold(n_splits=FOLDS); oof = pd.Series(np.nan, index=df.index); oof_rank = pd.Series(np.nan, index=df.index); imps = collections.Counter()
params = dict(objective='regression', learning_rate=0.03, num_leaves=31, min_data_in_leaf=40, feature_fraction=0.8, bagging_fraction=0.8, bagging_freq=1, lambda_l2=5.0, verbose=-1, num_threads=8)
for fi, (tr_i, te_i) in enumerate(gkf.split(df, groups=df['eid'])):
    tr, te = add_prior(df.iloc[tr_i], df.iloc[te_i]); cols = feat_cols + ['prior_mg', 'prior_n']
    mdl = lgb.train(params, lgb.Dataset(tr[cols], tr['margin_c']), num_boost_round=600, valid_sets=[lgb.Dataset(te[cols], te['margin_c'])], callbacks=[lgb.early_stopping(50, verbose=False)])
    oof.iloc[te_i] = mdl.predict(te[cols], num_iteration=mdl.best_iteration)
    for k_, v_ in zip(cols, mdl.feature_importance('gain')): imps[k_] += v_
    # lambdarank(组内序目标)
    trs = tr.sort_values('grp'); tes = te.sort_values('grp')
    rel = trs.groupby('grp')['margin'].rank(method='first').astype(int) - 1; rel = rel.clip(upper=30)
    rk = lgb.train(dict(objective='lambdarank', learning_rate=0.05, num_leaves=31, min_data_in_leaf=30, feature_fraction=0.8, verbose=-1, num_threads=8, label_gain=list(range(31))),
                   lgb.Dataset(trs[cols], rel, group=trs.groupby('grp', sort=False).size().values), num_boost_round=300)
    oof_rank.loc[tes.index] = rk.predict(tes[cols])
    print('fold %d: best_iter %d, test rows %d' % (fi, mdl.best_iteration, len(te)), flush=True)
df['pred_reg'] = oof; df['pred_rank'] = oof_rank
# 全量先验(用于基线报数, 留一组)
agg = df.groupby('rid')['margin_c'].agg(['sum', 'count']); s = df['rid'].map(agg['sum']); n = df['rid'].map(agg['count']); df['prior_all'] = ((s - df['margin_c']) / (n - 1).replace(0, np.nan)).fillna(0.0)
df['rand'] = np.random.RandomState(0).rand(len(df))
res = []
for col, name in (('pred_reg', 'LGB 回归(组内中心化差额)'), ('pred_rank', 'LGB lambdarank'), ('ro_tab_win', '基线: 表模型 rollout 胜率(现役法)'), ('ro_tab_mg', '基线: 表模型 rollout 差额'), ('ro_live_win', '基线: 活体模型 rollout 胜率'), ('ro_live_mg', '基线: 活体模型 rollout 差额'), ('prior_all', '基线: 带级先验(留一组)'), ('rand', '基线: 随机')):
    r = evaluate(df, col, name)
    if r: res.append(r)
print('==== 同组跨候选验收(组 ≥%d 候选, GroupKFold by eid, %d 折)' % (MIN_GROUP, FOLDS))
print('  %-34s %6s %7s %10s %9s %9s' % ('打分', '组数', 'ρ均值', 'top1遗憾', 'top1胜率', '随机胜率'))
for r in res: print('  %-34s %6d %7.3f %+10.0f %8.1f%% %8.1f%%' % (r['name'], r['groups'], r['rho'], r['regret'], 100 * r['top1_win'], 100 * r['rand_win']))
print('---- 按来源(LGB 回归 vs 表模型 rollout 胜率)')
for src in sorted(df['src'].unique()):
    a = evaluate(df, 'pred_reg', 'LGB', {src}); b = evaluate(df, 'ro_tab_win', 'tab', {src}); c = evaluate(df, 'ro_live_win', 'live', {src})
    if a and b: print('  %-20s 组 %4d | LGB ρ %.3f top1 %.0f%% 遗憾 %+.0f | 表 ρ %.3f top1 %.0f%% 遗憾 %+.0f | 活体 ρ %.3f top1 %.0f%%' % (src, a['groups'], a['rho'], 100 * a['top1_win'], a['regret'], b['rho'], 100 * b['top1_win'], b['regret'], (c or {}).get('rho', float('nan')), 100 * (c or {}).get('top1_win', float('nan'))))
top = sorted(imps.items(), key=lambda kv: -kv[1])[:25]; tot = sum(imps.values())
print('---- 特征重要度(gain, top 25):', ', '.join('%s %.1f%%' % (k, 100 * v / tot) for k, v in top))
json.dump({'res': res, 'imps': {k: v / tot for k, v in imps.items()}, 'feat_cols': feat_cols}, open(OUT + '/model_cv.json', 'w'), indent=1)
if os.environ.get('MODEL_OUT'):
    tr, _ = add_prior(df, df.iloc[:0]); cols = feat_cols + ['prior_mg', 'prior_n']
    full = lgb.train(params, lgb.Dataset(tr[cols], tr['margin_c']), num_boost_round=400); full.save_model(os.environ['MODEL_OUT'])
    agg = df.groupby('rid')['margin_c'].agg(['mean', 'count']); json.dump({str(k): [float(v['mean']), int(v['count'])] for k, v in agg.iterrows()}, open(os.environ['MODEL_OUT'] + '.prior.json', 'w'))
    print('saved', os.environ['MODEL_OUT'])
