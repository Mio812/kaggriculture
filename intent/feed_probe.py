# -*- coding: utf-8 -*-
# 喂食链路探针:d0-dN 逐日打印 —— 仓麦(h0/h23)、当日 BUY_PRODUCT WHEAT、PICKUP WHEAT、FEED 动作数、
# 每头牛 h23 时的 (fed_today, consecutive_unfed)。找牛为什么会逃。
import os, sys, json, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
import kagsim, grand_arena as GA
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
a = GA.load_agent('/mnt/d/kaggle/kaggriculture/dev_vR2.py', 'vr2')
g = kagsim.Game(int(os.environ.get('SEED', '1000003')))
DAYS = int(os.environ.get('DAYS', '9'))
for d in range(DAYS):
    buy = pick = feed = 0; wheat_h0 = None; feed_fail = 0
    for h in range(24):
        o = g.observe(0)
        f = o['farms'][0]; pv = o.get('private') or {}
        if h == 0:
            wheat_h0 = int((pv.get('shed') or {}).get('WHEAT', 0))
        A = a.agent(o)
        for m in A['market']:
            if m and m[0] == 'BUY_PRODUCT' and m[1] == 'WHEAT': buy += int(m[2])
        for u in [A['farmer']] + A['hands']:
            if u and u[0] == 'PICKUP' and len(u) > 1 and u[1] == 'WHEAT': pick += int(u[2])
            if u and u[0] == 'FEED': feed += 1
        g.step(A, PASS)
    o = g.observe(0); f = o['farms'][0]; pv = o.get('private') or {}
    cows = []
    for y, row in enumerate(f['tiles']):
        for x, t in enumerate(row):
            if isinstance(t, dict) and t.get('animal'):
                cows.append('%s@(%d,%d) fed=%d unfed=%d' % (t['animal'][:3], x, y, int(t.get('fed_today', 0)), int(t.get('consecutive_unfed', 0))))
    print('d%-2d $%-6.0f 仓麦 h0=%-3s h23=%-3d 买麦 %-3d 取麦 %-3d FEED %-3d 畜 %d 仓畜 %s'
          % (d, f['money'], wheat_h0, int((pv.get('shed') or {}).get('WHEAT', 0)), buy, pick, feed, len(cows),
             {k: v for k, v in (pv.get('shed') or {}).items() if k in ('COW', 'SHEEP', 'GOOSE') and v}))
    for c in cows:
        print('      ' + c)
