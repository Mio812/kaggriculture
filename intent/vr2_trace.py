# -*- coding: utf-8 -*-
# vR2 逐小时追踪(d0-d3):每步的 钱 / 雇工数 / 农夫动作 / 雇工动作 / 市场单。看雇工线断在哪。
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
g = kagsim.Game(1000003)
DAYS = int(os.environ.get('DAYS', '3'))
for i in range(24 * DAYS):
    o = g.observe(0)
    f = o['farms'][0]
    A = a.agent(o)
    d, h = i // 24, i % 24
    hands = f.get('hands') or []
    if h < 6 or A['market'] or (A['farmer'][0] != 'PASS') or any(x[0] != 'PASS' for x in A['hands']):
        ha = ' '.join('%s@%s' % ('/'.join(map(str, x))[:10], tuple(p)) for x, p in zip(A['hands'], hands))
        print('d%d h%02d $%-5.0f 雇%-2d 农夫%-16s %s | 市场 %s'
              % (d, h, f['money'], len(hands), '/'.join(map(str, A['farmer']))[:16] + '@' + str(tuple(f['farmer'])),
                 ha[:70], ' '.join('/'.join(map(str, m)) for m in A['market'])[:60]))
    g.step(A, PASS)
    if h == 23:
        o2 = g.observe(0); f2 = o2['farms'][0]; pv = o2.get('private') or {}
        kinds = collections.Counter()
        for row in f2['tiles']:
            for t in row:
                if isinstance(t, dict): kinds[t.get('animal') or t.get('crop') or t.get('kind')] += 1
        print('   === d%d 日终: $%.0f 丢任务 %d 盘面 %s 仓 %s 种子 %s' % (d, f2['money'], getattr(a, 'S', {}).get('dropped_today', 0), dict(kinds),
              {k: v for k, v in (pv.get('shed') or {}).items() if v}, {k: v for k, v in (pv.get('seeds') or {}).items() if v}))
