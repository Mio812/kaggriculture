# -*- coding: utf-8 -*-
# 逐小时探针(某一天):每小时 HARVEST 数 / DROP 数 / PLANT 数 / SELL 件数 / 仓麦 / 现金 / 各单位在做什么(首字母)
# 用来看「收获 → 入仓 → 卖出」的时序到底卡在哪一环。
import os, sys, collections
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
DAY = int(os.environ.get('DAY', '4'))
ABBR = {'HARVEST': 'H', 'DROP': 'D', 'PLANT': 'P', 'WATER': 'W', 'FERTILIZE': 'F', 'FEED': 'f', 'CARE': 'c',
        'COLLECT_FERTILIZER': 'k', 'PICKUP': 'p', 'PLACE': 'L', 'DIG': 'x', 'BUILD_PASTURE': 'B', 'BUILD_COOP': 'B',
        'NORTH': '·', 'SOUTH': '·', 'EAST': '·', 'WEST': '·', 'PASS': '_'}
for i in range(24 * (DAY + 1)):
    o = g.observe(0); f = o['farms'][0]; pv = o.get('private') or {}
    A = a.agent(o)
    d, h = i // 24, i % 24
    if d == DAY:
        ops = [A['farmer']] + A['hands'][:len(f.get('hands') or [])]
        cnt = collections.Counter(op[0] for op in ops if op)
        sell = sum(int(m[2]) for m in A['market'] if m and m[0] == 'SELL' and len(m) > 2)
        buys = [m[0][:3] + (':' + str(m[1])[:3] if len(m) > 1 else '') for m in A['market'] if m and m[0] != 'SELL']
        print('h%02d $%-6.0f 仓麦 %-3d 手上麦 %-3d | H%-2d D%-2d P%-2d | 卖 %-3d %-28s | %s'
              % (h, f['money'], int((pv.get('shed') or {}).get('WHEAT', 0)),
                 sum(int((inv or {}).get('WHEAT', 0)) for inv in (pv.get('inventories') or [])),
                 cnt['HARVEST'], cnt['DROP'], cnt['PLANT'], sell, ' '.join(buys)[:28],
                 ''.join(ABBR.get(op[0], '?') for op in ops if op)))
    g.step(A, PASS)
