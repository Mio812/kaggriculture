# -*- coding: utf-8 -*-
"""tape_consume_check.py — 新带能不能被尺子直接吃: 走 executor_lab/r1_tapes.py 完全相同的路径
(TAPE_FILE + dev/tape_agent.py 坐对手席, 我方席放 PASS, 城 = 带自带 seed, 719 步), 报对手 solo 钱。
只读, 不改任何东西。
"""
import glob
import json
import os
import sys

sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim  # noqa: E402
import grand_arena as GA  # noqa: E402

DEV = '/home/mio/kaggriculture/dev'
DIRS = sys.argv[1:] or ['/mnt/d/kaggle/data/analysis/ladder_opp_tapes_new']
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
KEYS = ['ep', 'seed', 'name', 'h100', 'sim_to_r5', 'first_div', 'tape']

print('%-30s %6s %9s %9s  %s' % ('tape file', 'steps', 'solo钱', '对局钱', 'schema'))
bad = 0
for d in DIRS:
    for p in sorted(glob.glob(os.path.join(d, '*.json'))):
        j = json.load(open(p))
        schema_ok = (list(j.keys()) == KEYS and isinstance(j['ep'], str) and isinstance(j['seed'], int)
                     and isinstance(j['first_div'], int) and len(j['tape']) == 719
                     and all(isinstance(a, dict) and set(a.keys()) == {'farmer', 'hands', 'market'} for a in j['tape']))
        os.environ['TAPE_FILE'] = p
        b = GA.load_agent(os.path.join(DEV, 'tape_agent.py'), 'o')
        g = kagsim.Game(int(j['seed']))
        try:
            for _ in range(719):
                g.step(PASS, b.agent(g.observe(1)))
            money = g.observe(1)['farms'][1]['money']
        except Exception as e:
            money = None
            print('  ERR %s %s' % (p, str(e)[:80]))
        ok = schema_ok and money is not None
        bad += (0 if ok else 1)
        print('%-30s %6d %9s %9s  %s' % (os.path.basename(p), len(j['tape']),
                                         ('%.0f' % money) if money is not None else 'ERR', '-',
                                         'OK' if schema_ok else 'SCHEMA_BAD'))
print('不合格 %d 条' % bad)
