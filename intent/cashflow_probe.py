# -*- coding: utf-8 -*-
# 早期现金流探针(单机对 PASS = 纯引擎环境):逐日 卖出(件/$ 按品类)· 买入(畜/种/地/雇工 $)· 现金 h0/h23 · 畜数。
# 问题:d0-d8 现金 $150-1,300 时,引擎里有什么能变成钱、支撑畜群从 5 头到 13 头?
# 用法: AGENT=/home/mio/kaggriculture/dev/vF1_r5.py python intent/cashflow_probe.py   或 AGENT=vr2(默认基因组)
import os, sys, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
import kagsim, grand_arena as GA
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
AG = os.environ.get('AGENT', '/mnt/d/kaggle/kaggriculture/dev_vR2.py')
a = GA.load_agent(AG, 'cf_' + os.path.basename(AG).replace('.py', ''))
g = kagsim.Game(int(os.environ.get('SEED', '1000003')))
DAYS = int(os.environ.get('DAYS', '13'))
SEED_COST = {'WHEAT': 10, 'CARROT': 20, 'TOMATO': 50, 'STRAWBERRY': 100, 'MELON': 80}
ANIMAL_COST = {'GOOSE': 300, 'COW': 400, 'SHEEP': 500}


def fib(n):
    x, y = 1, 1
    for _ in range(n): x, y = y, x + y
    return x


print('%-3s %7s %7s | %-42s | %-38s | %s' % ('日', '现金h0', '现金h23', '卖出(件@$均价)', '买入($)', '畜/作物'))
for d in range(DAYS):
    sold = collections.Counter(); srev = collections.Counter(); buy = collections.Counter(); hires = 0
    m0 = None
    for h in range(24):
        o = g.observe(0); f = o['farms'][0]
        if h == 0: m0 = f['money']
        px = (o.get('market') or {}).get('prices') or {}
        A = a.agent(o)
        for m in A.get('market') or []:
            if not m: continue
            if m[0] == 'SELL' and len(m) > 2:
                n = int(m[2]); sold[m[1]] += n; srev[m[1]] += n * px.get(m[1], 0)
            elif m[0] == 'BUY_ANIMAL' and len(m) > 2: buy['畜'] += int(m[2]) * ANIMAL_COST.get(m[1], 0)
            elif m[0] == 'BUY_SEED' and len(m) > 2: buy['种'] += int(m[2]) * SEED_COST.get(m[1], 0)
            elif m[0] == 'BUY_PRODUCT' and len(m) > 2: buy['品'] += int(m[2]) * px.get(m[1], 0)
            elif m[0] == 'BUY_LAND': buy['地'] += 1000
            elif m[0] == 'HIRE': buy['雇'] += fib(hires); hires += 1
        g.step(A, PASS)
    o = g.observe(0); f = o['farms'][0]
    anim = sum(1 for row in f['tiles'] for t in row if isinstance(t, dict) and t.get('animal'))
    crops = sum(1 for row in f['tiles'] for t in row if isinstance(t, dict) and t.get('kind') == 'PLANT')
    s = ' '.join('%s%d@%.0f' % (k[:3], v, srev[k] / v) for k, v in sold.items() if v)
    b = ' '.join('%s%.0f' % (k, v) for k, v in buy.items() if v)
    print('%-3d %7.0f %7.0f | %-42s | %-38s | 畜%d 作物%d' % (d, m0, f['money'], s[:42], b[:38], anim, crops))
