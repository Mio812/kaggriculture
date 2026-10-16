# -*- coding: utf-8 -*-
# ⛔ 自查: 上一格的 r(-A, B-A)=+0.634 天然被均值回归污染
#    (Cov(-A, B-A) = Var(A) - Cov(A,B), A 的噪声会凭空造出正相关)。
#    我方旧坑: memory/selfmade-corpus-channel-dead「挑子结构前先算 r(基线, Δ)」。
# 干净做法: 分半 —— 用【席位0】的 A 当强度代理, 用【席位1】的 Δ 当结果。
#    两者的测量噪声独立 => 相关若还在, 就不是均值回归。
import json, collections, math
D = json.load(open('/mnt/d/kaggle/data/index/clean_holdout_0909.json'))
A, B, pool = D['vN22a'], D['vN22c'], D['pool']
g = collections.defaultdict(lambda: collections.defaultdict(list))
for (tp, nm, s), a, b in zip(pool, A, B):
    g[nm][s].append((a, b))

def pear(xs, ys):
    n = len(xs); mx = sum(xs)/n; my = sum(ys)/n
    sx = math.sqrt(sum((x-mx)**2 for x in xs)/(n-1)); sy = math.sqrt(sum((y-my)**2 for y in ys)/(n-1))
    if sx == 0 or sy == 0: return float('nan'), n
    return sum((x-mx)*(y-my) for x, y in zip(xs, ys))/((n-1)*sx*sy), n

for s_x, s_y, tag in ((0, 1, '席位0 定强度 -> 席位1 看增益'), (1, 0, '席位1 定强度 -> 席位0 看增益')):
    xs, ys = [], []
    for nm, d2 in g.items():
        if not d2[s_x] or not d2[s_y]: continue
        ax = sum(a for a, b in d2[s_x]) / len(d2[s_x])
        dy = sum(b - a for a, b in d2[s_y]) / len(d2[s_y])
        xs.append(-ax); ys.append(dy)
    r, n = pear(xs, ys)
    print('%s :  r = %+.3f  (n=%d 个对手)' % (tag, r, n))
# 同席位(被污染的版本)作对照
xs, ys = [], []
for nm, d2 in g.items():
    v = d2[0] + d2[1]
    ax = sum(a for a, b in v)/len(v); dy = sum(b-a for a, b in v)/len(v)
    xs.append(-ax); ys.append(dy)
r, n = pear(xs, ys)
print('%s :  r = %+.3f  (n=%d)  <= 被均值回归污染的那个' % ('同席位(对照)                ', r, n))
print()
# 量化污染幅度: 席位内噪声占比
gm = collections.defaultdict(list)
for (tp, nm, s), a in zip(pool, A): gm[nm].append(a)
grand = sum(A)/len(A)
ssb = sum(len(v)*(sum(v)/len(v)-grand)**2 for v in gm.values())
ssw = sum((x-sum(v)/len(v))**2 for v in gm.values() for x in v)
print('vN22a 钱差的 ICC(对手) = %.3f  => 每个对手的 A 几乎无噪 => 均值回归伪影很小' % (ssb/(ssb+ssw)))
