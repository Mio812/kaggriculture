# -*- coding: utf-8 -*-
# 计划 vs 实际 逐日偏差账(校准仪器, MPC_DESIGN §4):同一局里跑候选(可带 VX_REPLAN), 每天 h0 记录
#   「昨天 h0 生效的计划对今天的目标」 vs 「今天 h0 的实况」:各作物格数 / 畜群(含仓) / 雇工 / 现金;当日卖量 计划 vs 实际;
#   以及 LP 当日预测的终局钱(若重解)。用法: VX_PLAN=.. [VX_REPLAN=1 ..] python intent/plan_vs_actual.py <agent.py> <opp tape> [seed]
import os, sys, json, collections
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
CROPS = ('WHEAT', 'MELON', 'STRAWBERRY', 'CARROT', 'TOMATO')
ANI = ('GOOSE', 'COW', 'SHEEP')
PRODUCTS = ('WHEAT', 'STRAWBERRY', 'MELON', 'MILK', 'WOOL', 'EGG', 'FERTILIZER', 'CARROT', 'TOMATO')
ag = sys.argv[1]; opp = json.load(open(sys.argv[2])); seed = int(sys.argv[3]) if len(sys.argv) > 3 else int(opp['seed'])
a = GA.load_agent(ag, 'pva'); M = a if hasattr(a, 'PLAN') else sys.modules[a.__name__]
sp = int(opp.get('seat', 0)); me = 1 - sp
g = kagsim.Game(seed)


def actual(o):
    f = o['farms'][me]; c = collections.Counter(); an = collections.Counter()
    for row in f['tiles']:
        for t in row:
            if isinstance(t, dict):
                if t.get('kind') == 'PLANT':
                    c[t.get('crop')] += 1
                elif t.get('animal'):
                    an[t['animal']] += 1
    sh = (o.get('private') or {}).get('shed') or {}
    for k in ANI:
        an[k] += int(sh.get(k, 0) or 0)
    return c, an, len(f.get('hands') or []), float(f['money'])


plan_yday = None; sells_day = collections.Counter(); hires_day = 0
print('%-3s | %-28s | %-18s | %-6s | %-14s | %s' % ('day', '格 麦/瓜/莓/萝/茄 计划→实际', '畜 鹅/牛/羊 计划→实际', '雇 计→实', '现金 计划→实际', '昨日卖 计划→实际(品:件)'))
for i in range(720):
    o = g.observe(me); day, hour = o['day'], o['hour']
    if hour == 0:
        c, an, nh, money = actual(o)
        if plan_yday is not None:
            p = plan_yday
            ps = p.get('sell') or {}
            sell_txt = ' '.join('%s:%d→%d' % (k[:2], ps.get(k, 0), sells_day.get(k, 0)) for k in PRODUCTS if ps.get(k, 0) or sells_day.get(k, 0))
            print('d%02d | %s | %s | %2d→%2d | %6d→%6.0f | %s' % (
                day, ' '.join('%2d→%-2d' % (p.get(k, 0), c[k]) for k in CROPS), ' '.join('%2d→%-2d' % (p.get(k, 0), an[k]) for k in ANI),
                p.get('hires', 0), hires_day, p.get('money', 0), money, sell_txt))
        sells_day = collections.Counter(); hires_day = 0
    if i == 719:
        break
    try:
        A = M.agent(o)
    except Exception as e:
        A = dict(PASS); print('EXC', e)
    if hour == 0:
        P = M.PLAN
        plan_yday = dict(P[min(29, day + 1)]) if day < 29 else None       # 今天生效计划对「明天 h0」的目标
        if plan_yday is not None:
            plan_yday['sell'] = dict(P[day].get('sell') or {}); plan_yday['hires'] = P[day].get('hires', 0)
    for m in A.get('market') or []:
        if m and m[0] == 'SELL':
            sells_day[m[1]] += int(m[2])
        elif m and m[0] == 'HIRE':
            hires_day += 1
    b = opp['tape'][i] if i < len(opp['tape']) else PASS
    g.step(b, A) if sp == 0 else g.step(A, b)
f = g.observe(0)['farms']; print('终局 我 %.0f 对手 %.0f' % (f[me]['money'], f[sp]['money']))
