# -*- coding: utf-8 -*-
# 分层显著性: 代理只需要在【早期】准(神谕极差 d8 中位 10,348 vs d18 2,220)。
# 逐切点做配对检验(配对单位 = 决策点, 不是 pair)。
import json, math, itertools, collections
R = json.load(open('/mnt/d/kaggle/data/index/terminal_proxy2.json'))
NAMES = list(R[0][2][0][1].keys())

def acc(cands, nm):
    o = [c[0] for c in cands]; p = [c[1][nm] for c in cands]
    n_ = d_ = 0
    for i, j in itertools.combinations(range(len(o)), 2):
        if o[i] == o[j]: continue
        d_ += 1
        if (o[i] - o[j]) * (p[i] - p[j]) > 0: n_ += 1
    return (n_ / float(d_)) if d_ else None

for cut in (8, 12, 15, 18):
    sub = [r for r in R if r[1] == cut]
    print('=' * 92)
    sp = sorted(max(c[0] for c in r[2]) - min(c[0] for c in r[2]) for r in sub)
    print('d%-3d  %d 个决策点   神谕跨候选极差 中位 %.0f' % (cut, len(sub), sp[len(sp) // 2]))
    print('=' * 92)
    A = {nm: [acc(r[2], nm) for r in sub] for nm in NAMES}
    for nm in NAMES:
        v = [x for x in A[nm] if x is not None]
        m = sum(v) / len(v)
        sd = math.sqrt(sum((x - m) ** 2 for x in v) / max(1, len(v) - 1))
        se = sd / math.sqrt(len(v))
        z = (m - 0.5) / se if se else 0
        tag = ''
        if nm != 'P0 只算现金':
            d = [x - y for x, y in zip(A[nm], A['P0 只算现金'])]
            md = sum(d) / len(d)
            sdd = math.sqrt(sum((x - md) ** 2 for x in d) / max(1, len(d) - 1))
            sed = sdd / math.sqrt(len(d))
            tag = '  vs P0 %+5.1fpp ± %-4.1f (%.2fσ)%s' % (
                100 * md, 100 * sed, abs(md) / sed if sed else 0,
                ' ★' if sed and md / sed > 2 else (' ⛔' if sed and md / sed < -2 else ''))
        print('  %-22s %5.1f%% ± %-4.1f   vs 随机 %+.2fσ%s' % (nm, 100 * m, 100 * se, z, tag))
    print()
