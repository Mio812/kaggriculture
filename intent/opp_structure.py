# -*- coding: utf-8 -*-
# 胜负到底由【对手是谁】决定, 还是由【我们打得多好】决定?
# 若前者主导 => 提升钱差不换分, 必须整只对手地翻过来;判据也该按对手分层。
import json, os, math, collections
IDX = '/mnt/d/kaggle/data/index'
R = json.load(open(os.path.join(IDX, 'ruler.json')))
b = R['base_diffs']; pool = R['pool']; n = len(b)

g = collections.defaultdict(list)
for (tape, seat, blk), d in zip(pool, b):
    g[tape].append((seat, d))

print('=' * 96)
print('一、按对手(录带)分层 —— 68 局 = %d 个对手 x 席位' % len(g))
print('=' * 96)
print('%-30s %9s %9s %8s %s' % ('对手录带', '席位A钱差', '席位B钱差', '两席均值', '判决'))
rows = []
for t in sorted(g, key=lambda k: sum(x[1] for x in g[k]) / len(g[k])):
    ds = dict(g[t])
    A = ds.get(0, ds.get('A'))
    B = ds.get(1, ds.get('B'))
    vals = [x[1] for x in g[t]]
    m = sum(vals) / len(vals)
    sgn = [1 if v > 0 else 0 for v in vals]
    if len(vals) == 2:
        tag = '双席全负' if sum(sgn) == 0 else ('双席全胜' if sum(sgn) == 2 else '席位翻转')
    else:
        tag = '单席'
    rows.append((t, A, B, m, tag))
    print('%-30s %9s %9s %8.0f %s' % (t[:30],
          ('%.0f' % A) if A is not None else '-',
          ('%.0f' % B) if B is not None else '-', m, tag))

print()
print('=' * 96)
print('二、方差分解: 对手间 vs 对手内(席位)')
print('=' * 96)
mus = []
within = []
for t, vals in g.items():
    v = [x[1] for x in vals]
    mu = sum(v) / len(v)
    mus.append((mu, len(v)))
    for x in v:
        within.append(x - mu)
gm = sum(b) / n
ss_between = sum(k * (m - gm) ** 2 for m, k in mus)
ss_within = sum(x * x for x in within)
print('  对手间平方和 %12.0f  (%.1f%%)' % (ss_between, 100.0 * ss_between / (ss_between + ss_within)))
print('  对手内平方和 %12.0f  (%.1f%%)' % (ss_within, 100.0 * ss_within / (ss_between + ss_within)))
print('  => ICC(对手) = %.3f' % (ss_between / (ss_between + ss_within)))
print()
cnt = collections.Counter(r[4] for r in rows)
print('  双席一致的对手: 全负 %d / 全胜 %d ;席位翻转 %d ;单席 %d'
      % (cnt['双席全负'], cnt['双席全胜'], cnt['席位翻转'], cnt['单席']))
print()
print('=' * 96)
print('三、可翻盘的对手清单(双席均值在 -8000 ~ 0)')
print('=' * 96)
cand = [r for r in rows if -8000 < r[3] <= 0]
for t, A, B, m, tag in cand:
    print('  %-32s 均值 %8.0f  %s' % (t[:32], m, tag))
print('  共 %d 个对手 = %d 局 = %.1f%% 的池子' % (len(cand), 2 * len(cand), 100.0 * 2 * len(cand) / n))
print()
hopeless = [r for r in rows if r[3] <= -8000]
print('  ⛔ 差距 ≥8000 的对手 %d 个(%d 局, %.1f%%): 靠调参数翻不过来'
      % (len(hopeless), 2 * len(hopeless), 100.0 * 2 * len(hopeless) / n))
won = [r for r in rows if r[3] > 0]
print('  ✅ 已经赢的对手 %d 个(%d 局, %.1f%%)' % (len(won), 2 * len(won), 100.0 * 2 * len(won) / n))
