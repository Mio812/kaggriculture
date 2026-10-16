# -*- coding: utf-8 -*-
# 全新的一把尺子: 不看钱, 看【几何】。
# 856 步的移动差不是经济问题。整天的分析没有一行看过农场的空间结构。
import json, sys, collections, math
F = '/mnt/d/download/106613661.json'
D = json.load(open(F)); names = D['info']['TeamNames']
me = names.index('MioValentine'); op = 1 - me
steps = D['steps']
MOVES = {'NORTH': (0, -1), 'SOUTH': (0, 1), 'EAST': (1, 0), 'WEST': (-1, 0)}

def units_of(farm):
    u = [tuple(farm['farmer'])] if isinstance(farm.get('farmer'), (list, tuple)) else []
    for h in (farm.get('hands') or []):
        u.append(tuple(h) if isinstance(h, (list, tuple)) else tuple(h.get('pos', (0, 0))))
    return u

# 1) 每方: 作物格的分布(重心/半径/象限), 以及棚的位置
snap = {}
for k in (239, 431, 599, 700):        # d10 d18 d25 d29
    o = steps[k][0].get('observation') or {}
    fs = o.get('farms') or []
    if len(fs) < 2: continue
    row = {}
    for who, idx in (('我方', me), ('对手', op)):
        f = fs[idx]
        pl, an, sheds, empt = [], [], [], []
        for y, r in enumerate(f['tiles']):
            for x, t in enumerate(r):
                if isinstance(t, dict):
                    if t.get('animal'): an.append((x, y))
                    elif t.get('kind') == 'PLANT': pl.append((x, y))
                    elif 'SHED' in str(t.get('kind', '')).upper(): sheds.append((x, y))
                elif isinstance(t, str) and 'SHED' in t.upper(): sheds.append((x, y))
                elif t is None: empt.append((x, y))
        work = pl + an
        if not work: continue
        cx = sum(p[0] for p in work) / len(work); cy = sum(p[1] for p in work) / len(work)
        rad = sum(abs(p[0] - cx) + abs(p[1] - cy) for p in work) / len(work)
        # 两两平均曼哈顿距离 = 摊开程度
        pw = 0.0; n = 0
        for i in range(len(work)):
            for j in range(i + 1, len(work)):
                pw += abs(work[i][0] - work[j][0]) + abs(work[i][1] - work[j][1]); n += 1
        pw = pw / max(1, n)
        row[who] = (len(pl), len(an), len(empt), cx, cy, rad, pw, units_of(f))
    snap[k // 24] = row

print('=' * 100)
print('一、工作格的空间分布(作物+动物)')
print('=' * 100)
print('%3s %-5s %6s %6s %6s | %11s %7s %9s' % ('日', '方', '作物', '动物', '空格', '重心', '平均半径', '两两平均距'))
for d, row in snap.items():
    for who, v in row.items():
        print('%3d %-5s %6d %6d %6d | (%4.1f,%4.1f) %7.2f %9.2f' % (d, who, v[0], v[1], v[2], v[3], v[4], v[5], v[6]))
    print()

print('=' * 100)
print('二、单位实际走了多远 —— 逐单位追踪(整局)')
print('=' * 100)
for who, idx in (('我方', me), ('对手', op)):
    mv = 0; work = 0; trips = []; cur = 0
    for st in steps:
        a = st[idx].get('action')
        if not isinstance(a, dict): continue
        for opn in [a.get('farmer')] + list(a.get('hands') or []):
            if not opn: continue
            if opn[0] in MOVES:
                mv += 1; cur += 1
            elif opn[0] != 'PASS':
                work += 1
                if cur: trips.append(cur); cur = 0
            else:
                if cur: trips.append(cur); cur = 0
    t = sorted(trips)
    print('%-5s 移动 %5d  生产 %5d  移动/生产 = %.2f' % (who, mv, work, mv / max(1, work)))
    print('      「一次行程走几步」: 共 %d 次行程, 中位 %d, 均值 %.2f, p90 %d, 最长 %d'
          % (len(t), t[len(t) // 2] if t else 0, sum(t) / max(1, len(t)), t[int(len(t) * .9)] if t else 0, t[-1] if t else 0))
    c = collections.Counter(t)
    print('      行程长度分布: ' + '  '.join('%d步:%d次(%.0f%%)' % (i, c.get(i, 0), 100.0 * c.get(i, 0) / max(1, len(t))) for i in (1, 2, 3, 4, 5)))
    print()
