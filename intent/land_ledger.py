# -*- coding: utf-8 -*-
# 土地账本(单机):逐日 已解锁格 · 在产 · 栏舍 · 空地 · 杂草 · 预留;看 31 格在产是被什么卡住的(地没买 / 空着 / 长草 / 预留)。
import os, sys, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'; TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
import kagsim, grand_arena as GA
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
a = GA.load_agent(os.environ.get('VR2_PATH', '/mnt/d/kaggle/kaggriculture/dev_vR2.py'), 'vr2land')
g = kagsim.Game(int(os.environ.get('SEED', '1000003')))
print('%-3s %5s %5s %5s %5s %5s %5s %5s | %s' % ('日', '解锁', '在产', '栏舍', '空地', '杂草', '预留', '现金', '按作物'))
tot = collections.Counter()
for d in range(30):
    for h in range(24):
        o = g.observe(0); A = a.agent(o)
        if h == 12:
            f = o['farms'][0]; T = f['tiles']
            c = collections.Counter(); crops = collections.Counter()
            for y, row in enumerate(T):
                for x, t in enumerate(row):
                    if t == 'LOCKED': c['locked'] += 1
                    elif t is None: c['empty'] += 1
                    elif isinstance(t, dict):
                        k = t.get('kind')
                        if k == 'PLANT': c['plant'] += 1; crops[t.get('crop', '?')[:3]] += 1
                        elif k == 'WEED': c['weed'] += 1
                        elif k in ('PASTURE', 'COOP'): c['struct'] += 1
                        else: c[k] += 1
            unlocked = 100 - c['locked'] - 4      # 仓 2×2 不可用
            res = len(getattr(a, 'S', {}).get('reserved', ()))
            print('%-3d %5d %5d %5d %5d %5d %5d %5.0f | %s' % (d, unlocked, c['plant'], c['struct'], c['empty'] - 4, c['weed'], res, f['money'],
                  ' '.join('%s%d' % (k, v) for k, v in sorted(crops.items()))))
            tot['plant'] += c['plant']; tot['empty'] += c['empty'] - 4; tot['weed'] += c['weed']; tot['unlocked'] += unlocked
        g.step(A, PASS)
print('日均:解锁 %.1f 在产 %.1f 空地 %.1f 杂草 %.1f  (在产/解锁 = %.0f%%)' % (tot['unlocked'] / 30, tot['plant'] / 30, tot['empty'] / 30, tot['weed'] / 30, 100.0 * tot['plant'] / max(1, tot['unlocked'])))
