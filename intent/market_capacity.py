# -*- coding: utf-8 -*-
# 把两件事合起来: ①价格悬崖位置(引擎 market_price) ②全季排水量(零输入基线实测 drain_truth.json)
# => 每个品类【整局能吸收多少件】。超过就是把自己的劳动倒进 $1 的坑里, 而且【双方共用同一个坑】。
import json, sys, os, importlib.util as ilu
for p in ('/mnt/d/kaggle/kaggriculture/kaggriculture.py', '/home/mio/kaggriculture/kaggriculture.py'):
    if os.path.exists(p):
        sp = ilu.spec_from_file_location('K', p); break
K = ilu.module_from_spec(sp); sp.loader.exec_module(K)
DR = json.load(open('/mnt/d/kaggle/data/intent/drain_truth.json'))
I0 = 10000
print('=' * 112)
print('市场吸收容量 = 悬崖位置 + 全季排水(排水是唯一把库存拉回来的力量)')
print('=' * 112)
print('%-12s %7s %8s %8s | %9s %9s | %10s %s'
      % ('品类', 'P(I0)', '半价@', '$1@', '全季排水', '排水CV', '整局容量', '判决'))
def q_at(it, frac_of_p0):
    p0 = K.market_price(it, I0)
    for q in range(0, 6001, 5):
        if K.market_price(it, I0 + q) <= max(1.0, p0 * frac_of_p0): return q
    return None
rows = []
for it in ['WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER']:
    v = DR.get(it) or []
    mu = sum(v) / len(v) if v else 0.0
    sd = (sum((x - mu) ** 2 for x in v) / (len(v) - 1)) ** 0.5 if len(v) > 1 else 0.0
    h = q_at(it, 0.5)
    f1 = None
    for q in range(0, 6001, 5):
        if K.market_price(it, I0 + q) <= 1: f1 = q; break
    cap = (f1 if f1 is not None else 6000) + mu
    rows.append((it, K.market_price(it, I0), h, f1, mu, sd, cap))
for it, p0, h, f1, mu, sd, cap in sorted(rows, key=lambda r: r[6]):
    verdict = ('⛔ 悬崖品:双方合计超 %d 件就归零' % cap) if (f1 is not None and f1 <= 200) \
        else ('稳健品:基本压不崩' if f1 is None else '中等')
    print('%-12s %7d %8s %8s | %9.0f %8.0f%% | %10.0f %s'
          % (it, p0, ('+%d' % h) if h is not None else '-',
             ('+%d' % f1) if f1 is not None else '压不到$1',
             mu, 100.0 * sd / max(1e-9, mu), cap, verdict))
print()
print('=' * 112)
print('对照 atl132 那局我方实际卖出量(vN22a / vN22c)')
print('=' * 112)
P = json.load(open('/mnt/d/kaggle/data/index/autopsy_price_atl132.json'))
for it, p0, h, f1, mu, sd, cap in sorted(rows, key=lambda r: r[6]):
    a, b = P['msA'].get(it, 0), P['msB'].get(it, 0)
    if a == 0 and b == 0: continue
    flag = ''
    if f1 is not None and f1 <= 200:
        flag = '⛔ 我方一家就吃掉容量的 %.0f%% / %.0f%%' % (100.0 * a / cap, 100.0 * b / cap)
    print('%-12s 我方卖 a=%4d c=%4d   整局容量 %5.0f   %s' % (it, a, b, cap, flag))
