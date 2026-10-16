# -*- coding: utf-8 -*-
# 决定安装与否的那一个数: P4 vs 【现役 TV1】的配对差(配对单位 = 决策点)。
import json, math, itertools
R = json.load(open('/mnt/d/kaggle/data/index/terminal_proxy5.json'))
NAMES = list(R[0][2][0][1].keys())

def acc(c, nm):
    o = [x[0] for x in c]; p = [x[1][nm] for x in c]
    n_ = d_ = 0
    for i, j in itertools.combinations(range(len(o)), 2):
        if o[i] == o[j]: continue
        d_ += 1
        if (o[i] - o[j]) * (p[i] - p[j]) > 0: n_ += 1
    return n_ / float(d_) if d_ else None

def paired(a, b, rows):
    d = [acc(r[2], a) - acc(r[2], b) for r in rows]
    m = sum(d) / len(d)
    sd = math.sqrt(sum((x - m) ** 2 for x in d) / max(1, len(d) - 1))
    se = sd / math.sqrt(len(d))
    return m, se, (abs(m) / se if se else 0), len(d)

print('=' * 84)
print('安装判据: 候选 vs 【现役 TV1】(配对到决策点)')
print('=' * 84)
for nm in NAMES:
    if nm == 'TV1 现役代理': continue
    m, se, z, n = paired(nm, 'TV1 现役代理', R)
    tag = '★★ 装' if m > 0 and z > 2.8 else ('★ 优但欠门槛' if m > 0 and z > 2 else ('⛔ 更差' if m < 0 and z > 2 else '不显著'))
    print('  %-22s %+6.1fpp ± %-4.1f  (%.2fσ, n=%d)  %s' % (nm, 100 * m, 100 * se, z, n, tag))
print()
print('分切点(候选 − 现役 TV1):')
for cut in (6, 8, 10):
    sub = [r for r in R if r[1] == cut]
    line = '  d%-3d ' % cut
    for nm in ('P3 +自己管线', 'P4 +自己−对手管线'):
        m, se, z, n = paired(nm, 'TV1 现役代理', sub)
        line += ' %s %+5.1fpp(%.2fσ) ' % (nm.split()[0], 100 * m, z)
    print(line)
