# -*- coding: utf-8 -*-
# 同局双方某一天的逐小时轨迹:每个单位 位置→动作(缩写), 看 r5 的一个雇工一天怎么走、做什么, 与我们并排。
import os, sys, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'; TOOLS = '/mnt/d/kaggle/kaggriculture/tools'; DEV = '/home/mio/kaggriculture/dev'
sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
import kagsim, grand_arena as GA
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
os.environ.setdefault('VR2_GENOME', '/mnt/d/kaggle/data/index/cem_vr2/g_h13_p4.json')
a = GA.load_agent(os.environ.get('VR2_PATH', '/mnt/d/kaggle/kaggriculture/dev_vR2.py'), 'vr2dt')
opp = os.environ.get('OPP', 'vF1_r5.py'); b = GA.load_agent(DEV + '/' + opp, 'dto_' + opp.replace('.py', ''))
g = kagsim.Game(int(os.environ.get('SEED', '1000003')))
DAY = int(os.environ.get('DAY', '12'))
AB = {'NORTH': '↑', 'SOUTH': '↓', 'EAST': '→', 'WEST': '←', 'WATER': 'W', 'HARVEST': 'H', 'PLANT': 'P', 'FERTILIZE': 'F', 'FEED': 'f', 'CARE': 'c',
      'COLLECT_FERTILIZER': 'k', 'PICKUP': 'u', 'DROP': 'd', 'PLACE': 'p', 'DIG': 'D', 'PASS': '.', 'BUILD_PASTURE': 'B', 'BUILD_COOP': 'B'}
tr = [collections.defaultdict(list), collections.defaultdict(list)]
for i in range(719):
    o0, o1 = g.observe(0), g.observe(1)
    A = a.agent(o0); B = b.agent(o1)
    if i // 24 == DAY:
        for who, act, o in ((0, A, o0), (1, B, o1)):
            f = o['farms'][who]
            units = [(act.get('farmer') or ['PASS'], tuple(f['farmer']))] + list(zip(act.get('hands') or [], [tuple(h) for h in f.get('hands') or []]))
            for k, (op, pos) in enumerate(units):
                tr[who][k].append('%d%d%s' % (pos[0], pos[1], AB.get(op[0] if op else 'PASS', '?')))
    g.step(A, B)
for who, name in ((0, 'vR2'), (1, opp)):
    print('=' * 30, name, 'day', DAY, '=' * 30)
    for k in sorted(tr[who]):
        seq = tr[who][k]
        prod = sum(1 for s in seq if s[2] in 'WHPFfckDBp'); mv = sum(1 for s in seq if s[2] in '↑↓→←'); idle = sum(1 for s in seq if s[2] == '.')
        print('u%-2d 产%2d 走%2d 闲%2d | %s' % (k, prod, mv, idle, ' '.join(seq)))
