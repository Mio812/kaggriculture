# -*- coding: utf-8 -*-
# 胡萝卜链路探针:PLANT/HARVEST/SELL 按作物计数, 仓存峰值;看自适应目标是否真的落地。
import os, sys, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'; TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
import kagsim, grand_arena as GA
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
a = GA.load_agent('/mnt/d/kaggle/kaggriculture/dev_vR2.py', 'vr2c')
g = kagsim.Game(int(os.environ.get('SEED', '17645741')))
plant = collections.Counter(); harv = collections.Counter(); sold = collections.Counter(); peak = collections.Counter(); buy = collections.Counter()
for i in range(719):
    o = g.observe(0); f = o['farms'][0]; T = f['tiles']
    A = a.agent(o)
    units = [(A['farmer'], tuple(f['farmer']))] + list(zip(A['hands'], [tuple(h) for h in f.get('hands') or []]))
    for act, pos in units:
        if not act: continue
        if act[0] == 'PLANT': plant[act[1]] += 1
        if act[0] == 'HARVEST':
            t = T[pos[1]][pos[0]]
            if isinstance(t, dict) and t.get('kind') == 'PLANT': harv[t.get('crop') or t.get('what') or '?'] += 1
    for m in A['market'] or []:
        if m and m[0] == 'SELL': sold[m[1]] += int(m[2])
        if m and m[0] == 'BUY_SEED': buy[m[1]] += int(m[2])
    sh = (o.get('private') or {}).get('shed') or {}
    for k, v in sh.items(): peak[k] = max(peak[k], int(v))
    if i % 24 == 0 and i // 24 in (3, 9, 15):
        print('d%d 开店 %s' % (i // 24, o['town']['unlocked_shops']))
    g.step(A, PASS)
print('买种', dict(buy)); print('PLANT', dict(plant)); print('HARVEST', dict(harv)); print('SELL', dict(sold)); print('仓峰值', {k: v for k, v in peak.items() if v})
print('终局 $%.0f' % g.observe(0)['farms'][0]['money'])
