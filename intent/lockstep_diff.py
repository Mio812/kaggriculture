# -*- coding: utf-8 -*-
# 官方引擎 vs kagsim 锁步对照:同一提交文件各载入一份(独立模块状态), 各喂各的观测, 逐步比较 动作 / 现金 / 仓存 / 雇工数;
# 打印第一次分歧的步与双方的观测差异。用途:精检里官方 $200 vs kagsim $117k 的分叉点在哪。
import os, sys, importlib.util, json
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
import kagsim
from kaggle_environments import make
SUB = os.environ.get('SUB', '/home/mio/kaggriculture/dev/vR2_A17.py')
SEED = int(os.environ.get('SEED', '11'))


def load(name):
    spec = importlib.util.spec_from_file_location(name, SUB); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


A, B = load('sub_official'), load('sub_kagsim')
env = make('kaggriculture', configuration={'seed': SEED}); env.reset()
g = kagsim.Game(SEED)
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}


def summ(o):
    f = o['farms'][0]; sh = o['private']['shed']
    return dict(money=round(float(f['money'])), hands=len(f.get('hands') or []), shed={k: int(v) for k, v in sh.items() if v},
                seeds={k: int(v) for k, v in (o['private'].get('seeds') or {}).items() if v}, farmer=list(f['farmer']),
                px={k: o['market']['prices'][k] for k in ('WHEAT', 'FERTILIZER', 'MILK')})


def tiles_diff(o1, o2):
    T1, T2 = o1['farms'][0]['tiles'], o2['farms'][0]['tiles']
    out = []
    for y in range(10):
        for x in range(10):
            if T1[y][x] != T2[y][x]:
                out.append(((x, y), T1[y][x], T2[y][x]))
    return out


first = None
for step in range(719):
    o1 = env.state[0]['observation']; o2 = g.observe(0)
    s1, s2 = summ(o1), summ(o2)
    if s1 != s2 or tiles_diff(o1, o2):
        first = step
        print('=== 第一次状态分歧 step %d (d%d h%d)' % (step, step // 24, step % 24))
        for k in s1:
            if s1[k] != s2[k]: print('  %-7s 官方 %s | kagsim %s' % (k, s1[k], s2[k]))
        for d in tiles_diff(o1, o2)[:6]: print('  tile', d)
        break
    a1 = A.agent(o1); a2 = B.agent(o2)
    if a1 != a2:
        first = step
        print('=== 第一次动作分歧 step %d (d%d h%d)' % (step, step // 24, step % 24))
        print('  官方侧动作', json.dumps(a1)[:300]); print('  kagsim 动作', json.dumps(a2)[:300])
        break
    env.step([a1, dict(PASS)]); g.step(a2, PASS)
if first is None:
    print('720 步全程一致;终局 官方 $%.0f kagsim $%.0f' % (env.state[0]['observation']['farms'][0]['money'], g.observe(0)['farms'][0]['money']))
