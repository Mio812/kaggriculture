# -*- coding: utf-8 -*-
# 把 LightGBM 价值模型导出成纯 Python 可评估的紧凑 JSON(线上无 numpy/lightgbm):trees = 嵌套列表, 叶子 = 数值;含特征名与带级先验
#   用法: python tools/export_valmodel.py index/valmodel_0922.txt index/valmodel_0922.json
import sys, json, math
import lightgbm as lgb
src, dst = sys.argv[1], sys.argv[2]
b = lgb.Booster(model_file=src); d = b.dump_model(); names = d['feature_names']


def conv(node):
    if 'leaf_value' in node: return float(node['leaf_value'])
    assert node['decision_type'] == '<=', node['decision_type']
    return [int(node['split_feature']), float(node['threshold']), bool(node['default_left']), conv(node['left_child']), conv(node['right_child'])]


trees = [conv(t['tree_structure']) for t in d['tree_info']]
prior = json.load(open(src + '.prior.json'))
out = {'feature_names': names, 'trees': trees, 'prior': prior, 'n_trees': len(trees)}
json.dump(out, open(dst, 'w'), separators=(',', ':'))


def predict(feats):
    x = [feats.get(n, float('nan')) for n in names]; s = 0.0
    for t in trees:
        n = t
        while not isinstance(n, float):
            v = x[n[0]]
            if v != v: n = n[3] if n[2] else n[4]
            else: n = n[3] if v <= n[1] else n[4]
        s += n
    return s


# 自检: 与 lightgbm 预测逐条一致
import pandas as pd, numpy as np
df = pd.read_csv('/mnt/d/kaggle/data/analysis/valdata/features_clean.csv', low_memory=False).head(300)
pr = {}
for k, (mval, cnt) in prior.items(): pr[int(k)] = (mval, cnt)
rows = []
for _, r in df.iterrows():
    f = {n: (float(r[n]) if n in r and r[n] == r[n] else float('nan')) for n in names if n not in ('prior_mg', 'prior_n')}
    p = pr.get(int(r['rid']), (0.0, 0)); f['prior_mg'] = p[0]; f['prior_n'] = p[1]; rows.append(f)
X = pd.DataFrame(rows)[names]
ref = b.predict(X); mine = np.array([predict(f) for f in rows])
print('trees %d, features %d, size %.1f MB, 自检 max|diff| = %.6f' % (len(trees), len(names), len(json.dumps(out)) / 1e6, float(np.abs(ref - mine).max())))
