# -*- coding: utf-8 -*-
# 劳动生产率探针:同一局里双方每天 每单位 的动作构成 —— 生产性(PLANT/WATER/HARVEST/FERTILIZE/FEED/CARE/COLLECT/DIG/BUILD/PLACE)
# vs 走路(N/S/E/W) vs 空转(PASS) vs 仓务(PICKUP/DROP)。r5 同样人数养 58 格+17 畜, 我们只养 25-48 格+8 畜 => 差在每人每天做了多少事。
import os, sys, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
DEV = '/home/mio/kaggriculture/dev'
sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
import kagsim, grand_arena as GA
OPP = os.environ.get('OPP', 'vF1_r5.py')
a = GA.load_agent('/mnt/d/kaggle/kaggriculture/dev_vR2.py', 'vr2')
b = GA.load_agent(DEV + '/' + OPP, 'o')
g = kagsim.Game(int(os.environ.get('SEED', '1000003')))
PROD = {'PLANT', 'WATER', 'HARVEST', 'FERTILIZE', 'FEED', 'CARE', 'COLLECT_FERTILIZER', 'DIG', 'BUILD_COOP', 'BUILD_PASTURE', 'PLACE'}
MOVE = {'NORTH', 'SOUTH', 'EAST', 'WEST'}
SHED = {'PICKUP', 'DROP'}


def cat(op):
    o = op[0] if op else 'PASS'
    if o in PROD: return 'prod'
    if o in MOVE: return 'move'
    if o in SHED: return 'shed'
    return 'pass'


tot = [collections.Counter(), collections.Counter()]
units = [0, 0]
byday = [collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)]
for i in range(719):
    o0, o1 = g.observe(0), g.observe(1)
    A = a.agent(o0); B = b.agent(o1)
    d = i // 24
    for who, act, obs in ((0, A, o0), (1, B, o1)):
        ops = [act.get('farmer') or ['PASS']] + list(act.get('hands') or [])
        n_h = len(obs['farms'][who]['hands'])
        ops = ops[:1 + n_h]
        units[who] += len(ops)
        for op in ops:
            c = cat(op); tot[who][c] += 1; byday[who][d][c] += 1
            if c == 'prod': tot[who]['op:' + op[0]] += 1
    g.step(A, B)
print('对照系 = 引擎几何上界(作用格 = 所站格 ⇒ 每格 ≥ 走 1 + 做 1;24 步/单位·日 ⇒ 上限 12 个生产性动作/单位·日;'
      '同格连做可略高)。对手只是环境, 不是靶子(USER 0911)。')
print('%-8s %10s %8s %8s %8s %8s %10s' % ('', '单位·步', '生产性', '走路', '仓务', '空转', '生产性/单位日'))
print('%-8s %10s %8s %8s %8s %8s %10.1f' % ('引擎上界', '—', '~50%', '~50%', '—', '0%', 12.0))
for who, nm in ((0, '我方'), (1, OPP[:6])):
    t = tot[who]; n = max(1, units[who])
    print('%-8s %10d %7.1f%% %7.1f%% %7.1f%% %7.1f%% %10.1f'
          % (nm, n, 100.0 * t['prod'] / n, 100.0 * t['move'] / n, 100.0 * t['shed'] / n, 100.0 * t['pass'] / n,
             24.0 * t['prod'] / n))
print()
print('生产性动作构成:')
for who, nm in ((0, '我方'), (1, OPP[:6])):
    t = tot[who]
    print('  %-6s %s' % (nm, ' '.join('%s:%d' % (k[3:], v) for k, v in sorted(t.items()) if k.startswith('op:'))))
print()
print('逐日 生产性占比(每 3 天):')
print('  日   ' + ' '.join('%5d' % d for d in range(0, 30, 3)))
for who, nm in ((0, '我方'), (1, OPP[:6])):
    row = []
    for d in range(0, 30, 3):
        c = byday[who][d]; n = max(1, sum(c.values()))
        row.append('%4.0f%%' % (100.0 * c['prod'] / n))
    print('  %-4s ' % nm + ' '.join(row))
