# -*- coding: utf-8 -*-
# 肥料分配探针:逐日 计划施肥数(按作物, 读 agent 的 S['plots'] 日程) · 实际 FERTILIZE(按所站格作物) · 仓肥 h0 · 买肥 · 卖肥 · 肥价。
import os, sys, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'; TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
import kagsim, grand_arena as GA
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
a = GA.load_agent('/mnt/d/kaggle/kaggriculture/dev_vR2.py', 'vr2fa')
g = kagsim.Game(int(os.environ.get('SEED', '1000003')))
DAYS = int(os.environ.get('DAYS', '30'))
tot = collections.Counter()
print('%-3s %-22s %-22s %5s %5s %5s %5s' % ('日', '计划施肥(莓/瓜/麦)', '实际施肥(莓/瓜/麦)', '仓肥h0', '买肥', '卖肥', '肥价'))
for d in range(DAYS):
    plan = collections.Counter(); done = collections.Counter(); mk = collections.Counter(); sh0 = None; px = None
    for h in range(24):
        o = g.observe(0); f = o['farms'][0]; T = f['tiles']; sh = (o.get('private') or {}).get('shed') or {}
        A = a.agent(o)
        if h == 0:
            sh0 = int(sh.get('FERTILIZER', 0)); px = o['market']['prices']['FERTILIZER']
            for tile, pl in a.S['plots'].items():
                if 'FERTILIZE' in pl['sched'].get(d, []): plan[pl['crop']] += 1
        units = [(A['farmer'], tuple(f['farmer']))] + list(zip(A['hands'], [tuple(hh) for hh in f.get('hands') or []]))
        for act, pos in units:
            if act and act[0] == 'FERTILIZE':
                t = T[pos[1]][pos[0]]
                done[(t.get('crop') or t.get('what') or '?') if isinstance(t, dict) else '?'] += 1
        for m in A['market'] or []:
            if m and m[0] == 'SELL' and m[1] == 'FERTILIZER': mk['卖'] += int(m[2])
            if m and m[0] == 'BUY_PRODUCT' and m[1] == 'FERTILIZER': mk['买'] += int(m[2])
        g.step(A, PASS)
    for k, v in plan.items(): tot['plan_' + k] += v
    for k, v in done.items(): tot['done_' + k] += v
    tot['买'] += mk['买']; tot['卖'] += mk['卖']
    print('%-3d %-22s %-22s %5d %5d %5d %5d' % (d, '%d/%d/%d' % (plan['STRAWBERRY'], plan['MELON'], plan['WHEAT']),
          '%d/%d/%d' % (done['STRAWBERRY'], done['MELON'], done['WHEAT']), sh0, mk['买'], mk['卖'], px))
print('合计', dict(tot))
