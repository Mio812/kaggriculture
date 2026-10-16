# -*- coding: utf-8 -*-
# 对手按日种植统计(活体):每方每种作物按天的 PLANT 次数, 看 r5 的莓什么时候种。
import os, sys, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'; TOOLS = '/mnt/d/kaggle/kaggriculture/tools'; DEV = '/home/mio/kaggriculture/dev'
sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
import kagsim, grand_arena as GA
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
os.environ.setdefault('VR2_GENOME', '/mnt/d/kaggle/data/index/cem_vr2/g_h13_p4.json')
a = GA.load_agent(os.environ.get('VR2_PATH', '/mnt/d/kaggle/kaggriculture/dev_vR2.py'), 'vr2pd')
opp = os.environ.get('OPP', 'vF1_r5.py'); b = GA.load_agent(DEV + '/' + opp, 'pdo_' + opp.replace('.py', ''))
g = kagsim.Game(int(os.environ.get('SEED', '1000003')))
C = [collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)]
for i in range(719):
    o0, o1 = g.observe(0), g.observe(1); A = a.agent(o0); B = b.agent(o1); d = i // 24
    for who, act in ((0, A), (1, B)):
        for op in [act.get('farmer') or ['PASS']] + list(act.get('hands') or []):
            if op and op[0] == 'PLANT' and len(op) > 1: C[who][op[1]][d] += 1
    g.step(A, B)
for who, name in ((0, 'vR2'), (1, opp)):
    print('==', name)
    for c in ('WHEAT', 'STRAWBERRY', 'MELON', 'CARROT', 'TOMATO'):
        if C[who][c]: print('  %-11s 共 %3d | %s' % (c, sum(C[who][c].values()), ' '.join('d%d:%d' % (d, n) for d, n in sorted(C[who][c].items()))))
