# -*- coding: utf-8 -*-
# atl132 解剖指向一个机制: 牛奶库存从 9,942 -> 10,076(仅 +134 件, 1.3%)时, 价格从 $226 -> $1。
# 这不是斜坡, 是【悬崖】。直接从引擎的 market_price 把每个品类的曲线画出来, 找到悬崖位置。
import sys, os, importlib.util as ilu
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture')
spec = None
for p in ('/mnt/d/kaggle/kaggriculture/kaggriculture.py',
          '/home/mio/kaggriculture/kaggriculture.py'):
    if os.path.exists(p):
        spec = ilu.spec_from_file_location('K', p); break
K = ilu.module_from_spec(spec); spec.loader.exec_module(K)
ITEMS = ['WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER']
I0 = 10000
print('=' * 104)
print('引擎 market_price 曲线(I0 = %d)。找每个品类的悬崖。' % I0)
print('=' * 104)
OFF = [-1500, -1000, -600, -400, -250, -150, -80, -40, 0, +40, +80, +150, +250, +400, +600]
print('%-11s' % '库存偏移' + ''.join('%7d' % o for o in OFF))
print('-' * 104)
for it in ITEMS:
    row = []
    for o in OFF:
        try: row.append(K.market_price(it, I0 + o))
        except Exception as e: row.append(None)
    if row[0] is None:
        print('%-11s  (market_price 签名不符: %s)' % (it, e)); break
    print('%-11s' % it + ''.join('%7s' % (('%d' % v) if v is not None else '-') for v in row))
print()
print('=' * 104)
print('悬崖定位: 让价格从峰值掉到 50% / 10% / 地板($1) 各需要超供多少件')
print('=' * 104)
print('%-12s %9s %9s | %10s %10s %10s | %s' %
      ('品类', 'P(I0)', '峰值P', '掉到50%', '掉到10%', '掉到$1', '斜率 dP/d件 @I0'))
for it in ITEMS:
    try: p0 = K.market_price(it, I0)
    except Exception: continue
    peak = max(K.market_price(it, I0 + o) for o in range(-3000, 1, 25))
    def find(frac):
        tgt = max(1.0, peak * frac)
        for q in range(0, 4001, 5):
            if K.market_price(it, I0 + q) <= tgt: return q
        return None
    f50, f10, f1 = find(0.5), find(0.1), None
    for q in range(0, 4001, 5):
        if K.market_price(it, I0 + q) <= 1: f1 = q; break
    slope = (K.market_price(it, I0 + 20) - K.market_price(it, I0 - 20)) / 40.0
    print('%-12s %9d %9d | %10s %10s %10s | %+8.2f'
          % (it, p0, peak,
             ('+%d' % f50) if f50 is not None else '>4000',
             ('+%d' % f10) if f10 is not None else '>4000',
             ('+%d' % f1) if f1 is not None else '>4000', slope))
