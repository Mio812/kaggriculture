# -*- coding: utf-8 -*-
# 同一局并排:vR2(默认基因组) vs r5,逐日打印双方 钱/雇工/在产格数/动物/仓 —— 找出差距的形态
import os, sys, json, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
DEV = '/home/mio/kaggriculture/dev'
sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
import kagsim, grand_arena as GA
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
OPP = os.environ.get('OPP', 'vF1_r5.py')
a = GA.load_agent('/mnt/d/kaggle/kaggriculture/dev_vR2.py', 'vr2')
b = GA.load_agent(DEV + '/' + OPP, 'o')
g = kagsim.Game(int(os.environ.get('SEED', '1000003')))


def summ(f):
    k = collections.Counter(); crops = 0; anim = 0
    for row in f['tiles']:
        for t in row:
            if isinstance(t, dict):
                if t.get('kind') == 'PLANT': crops += 1; k[t.get('crop')[:3]] += 1
                elif t.get('animal'): anim += 1; k[t['animal'][:3]] += 1
                elif t.get('kind') == 'WEED': k['WEED'] += 1
    return crops, anim, dict(k)


hands_hist = [collections.Counter(), collections.Counter()]
sold = [collections.Counter(), collections.Counter()]
for i in range(719):
    o0, o1 = g.observe(0), g.observe(1)
    A = a.agent(o0); B = b.agent(o1)
    d, h = i // 24, i % 24
    for who, act in ((0, A), (1, B)):
        for m in act.get('market') or []:
            if m and m[0] == 'HIRE': hands_hist[who][d] += 1
            if m and m[0] == 'SELL' and len(m) > 2:
                try: sold[who][m[1]] += int(m[2])
                except Exception: pass
    if h == 23 and d % 3 == 2:
        f0, f1 = o0['farms'][0], o0['farms'][1]
        c0, a0, k0 = summ(f0); c1, a1, k1 = summ(f1)
        print('d%-2d  我方 $%-6.0f 雇%-2d 作物%-2d 畜%-2d %-42s | %s $%-6.0f 雇%-2d 作物%-2d 畜%-2d %s'
              % (d, f0['money'], hands_hist[0][d], c0, a0, str(k0)[:42], OPP[:6], f1['money'], hands_hist[1][d], c1, a1, str(k1)[:42]))
    g.step(A, B)
f = g.observe(0)['farms']
print()
print('终局  我方 $%.0f   %s $%.0f     [参照系 = 引擎 LP 双人上界 $123-163k(economy-ceiling-lp);对手只是环境, 不是靶子]'
      % (f[0]['money'], OPP, f[1]['money']))
print('累计卖出  我方 %s' % dict(sold[0]))
print('          %s %s' % (OPP[:6], dict(sold[1])))
