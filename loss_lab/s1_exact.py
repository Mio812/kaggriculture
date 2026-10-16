# -*- coding: utf-8 -*-
"""S1: 位精确验收 + 顶层账。四局各跑一次, 结果缓存到 pkl 供后续步骤复用。"""
import json
import os
import pickle
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core

EPS = ['105870797', '105828238', '105827275', '105820809']
CACHE = '/mnt/d/kaggle/kaggriculture/loss_lab/cache'
os.makedirs(CACHE, exist_ok=True)

print('%-11s %-13s %-24s %-24s %-6s %s' % ('ep', 'seed', 'seat0', 'seat1', 'ours', 'replay'))
for ep in EPS:
    R = core.load(ep)
    out = core.replay(R)
    tag = 'EXACT' if out['exact'] else 'MISMATCH'
    print('%-11s %-13d %-24s %-24s seat%d  %-9s sim %.0f/%.0f  rec %.0f/%.0f' % (
        ep, R['seed'], str(R['names'][0])[:24], str(R['names'][1])[:24], R['me'], tag,
        out['money'][0], out['money'][1], R['rewards'][0], R['rewards'][1]))
    me, op = R['me'], R['op']
    for lbl, s in (('OURS ', me), ('THEM ', op)):
        t = out['tel'][s]
        print('   %s rev $%.0f  spend $%.0f  hire $%.0f  sold %d u  shed_disc %d u  '
              'refused(seed/prod/anim/land/hire) %d/%d/%d/%d/%d' % (
                  lbl, t['sell_revenue'], t['total_spend'], t['hire_paid'], t['sold_units'],
                  t['shed_discarded_units'], t['refused_buy_seed'], t['refused_buy_product'],
                  t['refused_buy_animal'], t['refused_buy_land'], t['refused_hire']))
    with open(os.path.join(CACHE, '%s.pkl' % ep), 'wb') as f:
        pickle.dump({'R': {k: v for k, v in R.items() if k != 'rep'}, 'out': out}, f, protocol=4)
    print('   -> cached %s.pkl (%.1f MB)' % (ep, os.path.getsize(os.path.join(CACHE, '%s.pkl' % ep)) / 1e6))
