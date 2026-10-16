# -*- coding: utf-8 -*-
# ⭐ 官方 overview 原文: "The actual coin difference in a match does not affect the
#    rating change—only the win, loss, or tie outcome matters."
#    => 今天(以及 0907-0909)全部判据用的【钱差均值】不是评分函数。本脚本把所有已存的
#       逐局结果按【胜/负/平】重算, 并用配对的 McNemar 检验(而不是配对 t)出显著性。
#
# 判据换算: diff>0 胜, diff==0 平, diff<0 负。评分意义上的目标量 = 胜率(平算半胜)。
# 显著性: 与基线逐局配对 => 只有【不一致对】携带信息(McNemar 精确二项检验)。
# 另报按录带聚类的稳健 SE(同一条录带的两个席位不独立)。
import json, math, os, glob

IDX = '/mnt/d/kaggle/data/index'
pool = json.load(open(os.path.join(IDX, 'ruler.json')))['pool']     # [tape, seat, block]
TAPE = [p[0] for p in pool]

def binom_two_sided(k, n):
    """H0: p=0.5 的精确二项双侧 p 值。"""
    if n == 0:
        return 1.0
    def c(n, i):
        return math.comb(n, i)
    pk = c(n, k) * 0.5 ** n
    s = 0.0
    for i in range(n + 1):
        pi = c(n, i) * 0.5 ** n
        if pi <= pk * (1 + 1e-9):
            s += pi
    return min(1.0, s)

def outcome(d):
    return 1.0 if d > 0 else (0.5 if d == 0 else 0.0)

def cluster_se(vals, keys):
    """按 key 聚类的稳健 SE(每簇取簇内均值, 再按簇算 SE)。"""
    g = {}
    for v, k in zip(vals, keys):
        g.setdefault(k, []).append(v)
    m = [sum(x) / len(x) for x in g.values()]
    n = len(m)
    if n < 2:
        return float('nan')
    mu = sum(m) / n
    var = sum((x - mu) ** 2 for x in m) / (n - 1)
    return math.sqrt(var / n)

FILES = ['knob_ladder_0907.json', 'ruler_net_0907.json',
         'occ_ladder_0908.json', 'planner_ruler_0909.json']

print('=' * 96)
print('胜率重算 —— 官方评分只认 胜/负/平, 不认钱差大小')
print('=' * 96)
print('%-34s %8s %8s %7s %6s %8s   %s' %
      ('臂', '钱差均值', '胜率%', '±簇SE', '胜-平-负', 'McNemar', '与基线的判决'))
print('-' * 96)

BASE_KEY = None
base = None
allrows = []
for fn in FILES:
    p = os.path.join(IDX, fn)
    if not os.path.exists(p):
        continue
    d = json.load(open(p))
    # 该文件内的基线 = 第一个键(约定: 各 runner 都把 vN22a 写在最前)
    bk = list(d)[0]
    bdiffs = d[bk]
    bout = [outcome(x) for x in bdiffs]
    print('[%s]' % fn)
    for k in d:
        diffs = d[k]
        n = len(diffs)
        out = [outcome(x) for x in diffs]
        wins = sum(1 for x in diffs if x > 0)
        ties = sum(1 for x in diffs if x == 0)
        loss = n - wins - ties
        wr = 100.0 * sum(out) / n
        se = 100.0 * cluster_se(out, TAPE[:n])
        money = sum(diffs) / n
        if k == bk:
            verdict = '(基线)'
            mc = ''
        else:
            # McNemar: 只数结果不同的局
            a = sum(1 for x, y in zip(out, bout) if x > y)   # 臂胜基线负/平
            b = sum(1 for x, y in zip(out, bout) if x < y)
            pv = binom_two_sided(min(a, b), a + b)
            mc = 'a=%d b=%d p=%.3f' % (a, b, pv)
            dwr = wr - 100.0 * sum(bout) / n
            if a + b == 0:
                verdict = '⛔逐局逐字节同结果'
            elif pv < 0.05:
                verdict = ('★胜率 %+.1fpp 显著' % dwr)
            else:
                verdict = ('胜率 %+.1fpp 不显著' % dwr)
        print('  %-32s %8.0f %8.1f %7.1f %2d-%d-%-2d %-16s %s' %
              (k[:32], money, wr, se, wins, ties, loss, mc, verdict))
        allrows.append((fn, k, money, wr, wins, ties, loss))
    print()
