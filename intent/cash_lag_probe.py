# -*- coding: utf-8 -*-
# 现金周转探针:③ 日内二次编译值多少?
#   逐日量:h0 现金 · 当日收获件数(HARVEST 动作)· h23 时【手上未入仓】的件数(明天才卖)·
#          h23 仓存市值(卖不掉/没卖的)· 当日 BUY_SEED 件数 · 当日 PLANT 数
#   关键读数 = 资本在「手上/仓里过夜」的比例, 以及「收获 → 再投资」的滞后天数。
import os, sys, json, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
import numpy as np
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
import kagsim, grand_arena as GA
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
a = GA.load_agent('/mnt/d/kaggle/kaggriculture/dev_vR2.py', 'vr2')
g = kagsim.Game(int(os.environ.get('SEED', '1000003')))
SELL_ITEMS = ('WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER')
rows = []
for d in range(30):
    harv = plant = buyseed = sold_units = 0; money_h0 = None
    for h in range(24):
        o = g.observe(0); f = o['farms'][0]
        if h == 0: money_h0 = f['money']
        A = a.agent(o)
        for u in [A['farmer']] + A['hands'][:len(f.get('hands') or [])]:
            if u and u[0] == 'HARVEST': harv += 1
            if u and u[0] == 'PLANT': plant += 1
        for m in A['market']:
            if m and m[0] == 'BUY_SEED': buyseed += int(m[2])
            if m and m[0] == 'SELL': sold_units += int(m[2])
        g.step(A, PASS)
    o = g.observe(0); f = o['farms'][0]; pv = o.get('private') or {}
    px = (o.get('market') or {}).get('prices') or {}
    shed = pv.get('shed') or {}
    inv = pv.get('inventories') or []
    on_hand = sum(int(v) for d_ in inv for k, v in (d_ or {}).items() if k in SELL_ITEMS)
    shed_val = sum(int(shed.get(k, 0)) * int(px.get(k, 0)) for k in SELL_ITEMS)
    hand_val = sum(int(v) * int(px.get(k, 0)) for d_ in inv for k, v in (d_ or {}).items() if k in SELL_ITEMS)
    rows.append((d, money_h0, f['money'], harv, plant, buyseed, sold_units, on_hand, hand_val, shed_val))
print('%3s %8s %8s %5s %5s %6s %6s %7s %9s %9s %9s' % ('日', '现金h0', '现金h23', '收获', '种植', '买种', '卖出', '手上过夜', '手上市值', '仓市值', '闲置/现金'))
tot_hand = tot_shed = tot_cash = 0
for d, m0, m1, hv, pl, bs, so, oh, hval, sval in rows:
    idle = hval + sval; tot_hand += hval; tot_shed += sval; tot_cash += m1
    print('%3d %8.0f %8.0f %5d %5d %6d %6d %7d %9.0f %9.0f %8.0f%%' % (d, m0, m1, hv, pl, bs, so, oh, hval, sval, 100.0 * idle / max(1, m1 + idle)))
print()
print('30 天合计:手上过夜市值 $%.0f · 仓内过夜市值 $%.0f · 现金 $%.0f  ⇒ 平均每天有 %.0f%% 的流动资本没在工作'
      % (tot_hand, tot_shed, tot_cash, 100.0 * (tot_hand + tot_shed) / max(1, tot_hand + tot_shed + tot_cash)))
print('读法:「手上过夜」= 收获后没回仓, 明天才能卖 ⇒ 至少 1 天滞后;仓市值高 = 卖单滴灌太慢或地板太高。')
print('      日内二次编译的收益上限 ≈ 把这两项的滞后天数乘以当期复利率。')
