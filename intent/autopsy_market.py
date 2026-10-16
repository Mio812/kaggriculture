# -*- coding: utf-8 -*-
# 崩盘不是我方经济垮了(我方钱 91,366 -> 86,964, 只差 −4,402),
# 而是【对手多赚了 +20,341】。对手是录带(动作逐条固定) => 唯一能变的是【成交价】。
# 引擎: 价格是库存的减函数, 双方共享同一条曲线 => 我方卖出 = 压低对手的实现价 = 压制。
# 假设 H: vN22c 早收早卖, 把供给前移;到 d22-28 对手大量出货时市场已被城镇排空、价高 => 对手多赚。
import json, collections
ITEMS = ['WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL']
D = json.load(open('/mnt/d/kaggle/data/index/autopsy_atl132_s0.json'))
A, B = D['a'], D['b']
print('=' * 100)
print('一、我方每日卖出件数 vs 对手每日进账')
print('=' * 100)
print('%3s | %7s %7s %7s | %9s %9s %9s | %s' %
      ('日', 'a卖件', 'c卖件', 'Δ卖', 'a对手日入', 'c对手日入', 'Δ对手日入', '我方日入 a / c'))
pa = pb = poa = pob = 0
cum = 0
for i, (ra, rb) in enumerate(zip(A, B)):
    sa = ra['acts'].get('sold_units', 0); sb = rb['acts'].get('sold_units', 0)
    oa = ra['opp'] - poa; ob = rb['opp'] - pob
    ma = ra['money'] - pa; mb = rb['money'] - pb
    poa, pob, pa, pb = ra['opp'], rb['opp'], ra['money'], rb['money']
    cum += ob - oa
    print('%3d | %7d %7d %+7d | %9d %9d %+9d | %7d %7d   (对手累计Δ %+8d)'
          % (ra['day'], sa, sb, sb - sa, oa, ob, ob - oa, ma, mb, cum))
print()
print('=' * 100)
print('二、市场库存(我方卖出会推高它 => 价格下跌 => 对手实现价下跌)')
print('=' * 100)
for it in ITEMS:
    va = [r['inv'].get(it) or 0 for r in A]
    vb = [r['inv'].get(it) or 0 for r in B]
    if max(va + vb) == min(va + vb): continue
    print('  %-11s d10 %6d/%6d   d16 %6d/%6d   d22 %6d/%6d   d28 %6d/%6d   (a/c)'
          % (it, va[10], vb[10], va[16], vb[16], va[22], vb[22], va[28], vb[28]))
print()
print('=' * 100)
print('三、我方卖出的时间分布(前移了吗)')
print('=' * 100)
for tag, R in (('vN22a', A), ('vN22c', B)):
    s = [r['acts'].get('sold_units', 0) for r in R]
    tot = sum(s)
    e = sum(s[:15]); l = sum(s[15:])
    # 重心
    cg = sum(i * x for i, x in enumerate(s)) / max(1, tot)
    print('  %-6s 总卖 %5d 件   d0-14 %5d (%4.1f%%)   d15-28 %5d (%4.1f%%)   卖出重心 = 第 %.2f 天'
          % (tag, tot, e, 100.*e/max(1,tot), l, 100.*l/max(1,tot), cg))
print()
print('=' * 100)
print('四、收获时间分布(早收假设)')
print('=' * 100)
for tag, R in (('vN22a', A), ('vN22c', B)):
    h = [r['acts'].get('HARVEST', 0) for r in R]
    tot = sum(h)
    cg = sum(i * x for i, x in enumerate(h)) / max(1, tot)
    print('  %-6s 总收 %4d 次   d0-14 %4d   d15-28 %4d   收获重心 = 第 %.2f 天' %
          (tag, tot, sum(h[:15]), sum(h[15:]), cg))
