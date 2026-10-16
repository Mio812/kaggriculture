# -*- coding: utf-8 -*-
# 调试:一条录带在 kagsim 里对 PASS 对手单跑, 打印每日钱 + agent 抛出的异常(agent_vs_pool 会把异常吞成 PASS)。用法: TAPE_FILE=.. python intent/debug_tape_shift.py <agent.py>
import os, sys, json, traceback
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA
a = GA.load_agent(sys.argv[1], 'dbg')
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
g = kagsim.Game(1000003); nerr = 0
for i in range(719):
    o = g.observe(0)
    try:
        A = a.agent(o)
    except Exception:
        nerr += 1
        if nerr <= 3: print('step', i, 'EXC'); traceback.print_exc(limit=2)
        A = dict(PASS)
    if i < 3: print('step', i, 'money', o['farms'][0]['money'], 'act', json.dumps(A)[:300])
    g.step(A, PASS)
    if i % 72 == 71: print('day', (i + 1) // 24, 'money', g.observe(0)['farms'][0]['money'])
print('exceptions', nerr, 'final', g.observe(0)['farms'][0]['money'])
