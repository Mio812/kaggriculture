# -*- coding: utf-8 -*-
# 面板标定验收: 从循环赛胜率反推每个 agent 的【面板内 Elo】, 与天梯真分比。
# 通过条件 = 面板 Elo 与天梯真分的秩相关高, 且没有大幅错位; 不达标就不许用它判候选。
import re, sys, math, json
import numpy as np

TRUE = {'vF1_r5': 2460.0, 'tt_pub': 1923.6, 'vN22c': 1363.0, 'vN12q': 1350.5,
        'vN22a': 1248.9, 'vN14a': 1133.6, 'vN12t': 1128.6, 'vN12o': 1085.5,
        'vN42a': 1085.3, 'vNB7_sub': 1072.1, 'vN12n': 1022.3}

pat = re.compile(r'^\s+(\S+)\s+vs\s+(\S+)\s+:\s+(\d+)/(\d+)')
W = {}
for ln in open(sys.argv[1] if len(sys.argv) > 1 else
               '/mnt/d/kaggle/data/index/panel_run.log', encoding='utf-8'):
    m = pat.match(ln.rstrip('\n'))
    if m:
        a, b, w, n = m.group(1), m.group(2), int(m.group(3)), int(m.group(4))
        W[(a, b)] = (w, n)
names = sorted(TRUE, key=lambda k: -TRUE[k])
print('循环赛读到 %d 对 / 应有 %d 对' % (len(W), len(names) * (len(names) - 1) // 2))


def exp(ra, rb):
    return 1.0 / (1.0 + 10 ** ((rb - ra) / 400.0))


# 极大似然拟合面板 Elo(锚定均值 = 天梯真分均值, 尺度自由)
R = {k: 1500.0 for k in names}
for _ in range(4000):
    g = {k: 0.0 for k in names}
    for (a, b), (w, n) in W.items():
        p = exp(R[a], R[b])
        g[a] += (w - n * p); g[b] -= (w - n * p)
    for k in names:
        R[k] += 0.6 * g[k]
m = np.mean([R[k] for k in names]); t = np.mean([TRUE[k] for k in names])
for k in names:
    R[k] += t - m

x = np.array([TRUE[k] for k in names]); y = np.array([R[k] for k in names])
from scipy.stats import spearmanr, pearsonr
rs = spearmanr(x, y).correlation
rp = pearsonr(x, y)[0]
print()
print('%-12s %10s %12s %10s' % ('agent', '天梯真分', '面板拟合 Elo', '差'))
print('-' * 48)
for k in names:
    print('%-12s %10.1f %12.0f %+10.0f' % (k, TRUE[k], R[k], R[k] - TRUE[k]))
print()
print('=' * 60)
print('秩相关 Spearman = %+.3f    线性相关 Pearson = %+.3f' % (rs, rp))
order_true = [k for k in names]
order_panel = sorted(names, key=lambda k: -R[k])
inv = sum(1 for i in range(len(names)) for j in range(i + 1, len(names))
          if order_panel.index(order_true[i]) > order_panel.index(order_true[j]))
tot = len(names) * (len(names) - 1) // 2
print('逆序对 %d/%d(方向一致 %.0f%%)' % (inv, tot, 100.0 * (tot - inv) / tot))
print('面板排序: %s' % ' > '.join(order_panel))
print('天梯排序: %s' % ' > '.join(order_true))
print('=' * 60)
print('验收标准(预注册): Spearman >= 0.80 且逆序对 <= 10%% 才允许拿它判候选。')
print('判定: %s' % ('通过' if (rs >= 0.80 and inv <= 0.1 * tot) else '★不通过 —— 不许用它判候选'))
json.dump({'panel_elo': R, 'true': TRUE, 'spearman': rs, 'inversions': inv},
          open('/mnt/d/kaggle/data/index/panel_fit.json', 'w'))
