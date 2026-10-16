# -*- coding: utf-8 -*-
# 席位镜像测试:把席 0 录带的移动方向按 x 镜像(EAST<->WEST)/ y 镜像(NORTH<->SOUTH)/ 两者 变换后放到席 1, 单机对 PASS 比终局钱。
# 若某种镜像的钱 ≈ 席 0 原带的单机钱, 说明两块农田的 LOCKED 区就是那样镜像的, 席 0 强带可以转成席 1 用。
import os, sys, json, copy
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
sys.path.insert(0, SIM)
import kagsim
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
SW = {'x': {'EAST': 'WEST', 'WEST': 'EAST'}, 'y': {'NORTH': 'SOUTH', 'SOUTH': 'NORTH'}}
SW['xy'] = dict(SW['x'], **SW['y'])


def transform(tape, mode):
    if mode == 'none':
        return tape
    m = SW[mode]; out = []
    for a in tape:
        b = {'farmer': [m.get(a['farmer'][0], a['farmer'][0])] + list(a['farmer'][1:]) if a.get('farmer') else ['PASS'],
             'hands': [[m.get(h[0], h[0])] + list(h[1:]) if h else ['PASS'] for h in a.get('hands') or []],
             'market': a.get('market') or []}
        out.append(b)
    return out


def play(tape, seat, seed):
    g = kagsim.Game(int(seed))
    for i in range(719):
        a = tape[i] if i < len(tape) else PASS
        if seat == 0: g.step(a, PASS)
        else: g.step(PASS, a)
    f = g.observe(0)['farms']
    return float(f[seat]['money'])


tp = json.load(open(sys.argv[1])); tape = tp['tape']; seat0 = int(tp.get('seat', 0))
seeds = [1000003 + 7919 * (i + 5000) for i in range(4)]
base = [play(tape, seat0, s) for s in seeds]
print('原席 %d 单机: %s' % (seat0, ' '.join('%.0f' % b for b in base)))
for mode in ('none', 'x', 'y', 'xy'):
    t2 = transform(tape, mode)
    r = [play(t2, 1 - seat0, s) for s in seeds]
    print('镜像 %-4s 放到席 %d: %s' % (mode, 1 - seat0, ' '.join('%.0f' % b for b in r)))
