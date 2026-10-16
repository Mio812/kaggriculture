# -*- coding: utf-8 -*-
# 卖单抢先赛追踪:候选 agent 坐我方原席位 vs 对手录带(原局种子), 记录双方每日钱差与每个 4 步排水窗内各品「谁先卖」(步更小, 同步则序号更小);
#   用法: ROUTES_FILE=.. python intent/race_trace.py <agent.py> <opp_pool_tape.json>
import os, sys, json, collections
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
ag = GA.load_agent(sys.argv[1], 'race')
P = json.load(open(sys.argv[2])); T = P['tape']; sp = int(P['seat']); me = 1 - sp
g = kagsim.Game(int(P['seed']))
sells = collections.defaultdict(list)          # (item) -> [(step, idx, who)]
daily = []
for i in range(719):
    o = g.observe(me)
    A = ag.agent(o); B = T[i] if i < len(T) else PASS
    for who, act in (('me', A), ('op', B)):
        for idx, m in enumerate(act.get('market') or []):
            if m and len(m) > 2 and m[0] == 'SELL' and m[1] not in ('WHEAT', 'FERTILIZER'):
                sells[m[1]].append((i, idx, who, int(m[2])))
    if sp == 0: g.step(B, A)
    else: g.step(A, B)
    if i % 24 == 23:
        f = g.observe(0)['farms']; daily.append((i // 24, f[me]['money'], f[sp]['money']))
f = g.observe(0)['farms']
print('终局 我 %.0f 对手 %.0f 差 %+.0f' % (f[me]['money'], f[sp]['money'], f[me]['money'] - f[sp]['money']))
prev = 0
print('日  我钱    对手钱   差     当日差变化')
for d, a, b in daily:
    print('%2d %7.0f %7.0f %+7.0f %+7.0f' % (d, a, b, a - b, (a - b) - prev)); prev = a - b
# 窗内先手统计:窗 = step//4(排水每 4 步)
first = collections.Counter(); vol_first = collections.Counter()
for item, L in sells.items():
    byw = collections.defaultdict(list)
    for st, idx, who, q in L: byw[st // 4].append((st, idx, who, q))
    for w, ev in byw.items():
        whos = set(x[2] for x in ev)
        if len(whos) < 2: continue          # 只统计双方都在同窗卖的
        ev.sort(key=lambda x: (x[0], x[1]))
        first[(item, ev[0][2])] += 1
        if ev[0][0] == min(x[0] for x in ev if x[2] != ev[0][2]) and ev[0][1] == min(x[1] for x in ev if x[2] != ev[0][2]): first[(item, 'tie')] += 1
items = sorted(set(k[0] for k in first))
print('同窗双方都卖时谁先(窗=4 步):')
for it in items:
    print('  %-11s 我先 %3d  对手先 %3d  同步同序 %3d' % (it, first[(it, 'me')], first[(it, 'op')], first[(it, 'tie')]))
# 对手卖单相对我方卖单的步差分布(同窗)
