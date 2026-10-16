# -*- coding: utf-8 -*-
# 肥料/喂食链路探针(单机对 PASS):逐日 COLLECT_FERTILIZER 次数 · FEED 次数 · 仓肥/仓麦 h0→h23 · 卖肥/买麦 · 现金 · 畜数与各畜 unfed。
import os, sys, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
import kagsim, grand_arena as GA
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
a = GA.load_agent('/mnt/d/kaggle/kaggriculture/dev_vR2.py', 'vr2f')
g = kagsim.Game(int(os.environ.get('SEED', '1000003')))
DAYS = int(os.environ.get('DAYS', '8'))
print('%-3s %6s %6s | %5s %5s | %-11s %-11s | %-26s | %s' % ('日', '现金h0', '现金h23', '收肥', '喂', '仓肥h0→23', '仓麦h0→23', '市场(肥/麦)', '畜(unfed)'))
for d in range(DAYS):
    c = collections.Counter(); mk = collections.Counter(); sh0 = None
    for h in range(24):
        o = g.observe(0); f = o['farms'][0]; sh = (o.get('private') or {}).get('shed') or {}
        if h == 0: sh0 = dict(sh); m0 = f['money']
        A = a.agent(o)
        for op in [A['farmer']] + list(A['hands']):
            if op and op[0] in ('COLLECT_FERTILIZER', 'FEED', 'CARE'): c[op[0]] += 1
        for m in A['market'] or []:
            if m and m[0] == 'SELL' and m[1] == 'FERTILIZER': mk['卖肥'] += int(m[2])
            if m and m[0] == 'BUY_PRODUCT' and m[1] == 'WHEAT': mk['买麦'] += int(m[2])
            if m and m[0] == 'SELL' and m[1] == 'WHEAT': mk['卖麦'] += int(m[2])
        g.step(A, PASS)
    o = g.observe(0); f = o['farms'][0]; sh = (o.get('private') or {}).get('shed') or {}
    an = [t for row in f['tiles'] for t in row if isinstance(t, dict) and t.get('animal')]
    st = ' '.join('%s%s' % (t['animal'][:1], t.get('consecutive_unfed', t.get('unfed', '?'))) for t in an)
    print('%-3d %6.0f %6.0f | %5d %5d | %-11s %-11s | %-26s | %d: %s' % (
        d, m0, f['money'], c['COLLECT_FERTILIZER'], c['FEED'],
        '%d→%d' % (sh0.get('FERTILIZER', 0), sh.get('FERTILIZER', 0)), '%d→%d' % (sh0.get('WHEAT', 0), sh.get('WHEAT', 0)),
        ' '.join('%s%d' % (k, v) for k, v in mk.items()), len(an), st[:40]))
