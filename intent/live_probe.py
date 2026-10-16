# -*- coding: utf-8 -*-
# 活体单局探针:我方基因组 vs 指定对手, 一个种子;VR2_RAISE=1 让编译错误当场炸出(gap_decomp 会把异常吞成 PASS);逐日打印双方钱/我方畜/作物/仓存。
import os, sys, traceback, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'; TOOLS = '/mnt/d/kaggle/kaggriculture/tools'; DEV = '/home/mio/kaggriculture/dev'
sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
import kagsim, grand_arena as GA
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
a = GA.load_agent('/mnt/d/kaggle/kaggriculture/dev_vR2.py', 'vr2live')
opp = os.environ.get('OPP', 'vF1_r5.py')
b = GA.load_agent(DEV + '/' + opp, 'opp_' + opp.replace('.py', ''))
g = kagsim.Game(int(os.environ.get('SEED', '1000003')))
for i in range(719):
    o0, o1 = g.observe(0), g.observe(1)
    try:
        A = a.agent(o0)
    except Exception:
        print('!!! 我方在 step %d (d%d h%d) 抛异常:' % (i, i // 24, i % 24)); traceback.print_exc(); A = dict(PASS)
        break
    try: B = b.agent(o1)
    except Exception: B = dict(PASS)
    if i % 24 == 0:
        f = o0['farms'][0]; sh = (o0.get('private') or {}).get('shed') or {}
        an = sum(1 for row in f['tiles'] for t in row if isinstance(t, dict) and t.get('animal'))
        cr = sum(1 for row in f['tiles'] for t in row if isinstance(t, dict) and t.get('kind') == 'PLANT')
        print('d%-2d 我 $%-7.0f 对 $%-7.0f 畜 %2d 作物 %2d 人 %2d 仓 %3d  麦价 %s 店 %s' % (i // 24, f['money'], o0['farms'][1]['money'], an, cr,
              len(f.get('hands') or []), sum(int(v) for v in sh.values()), o0['market']['prices']['WHEAT'], ','.join(s[:4] for s in o0['town']['unlocked_shops'])))
    g.step(A, B)
f = g.observe(0)['farms']; print('终局 我 $%.0f 对 $%.0f' % (f[0]['money'], f[1]['money']))
