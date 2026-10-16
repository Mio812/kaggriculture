# -*- coding: utf-8 -*-
"""父版本 vs 跟踪版 在同一条录带上的机制对账: 逐品产量/卖量/收入/花费 + 逐日 现金/仓/卖单件数。"""
import json, os, sys
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA

DEV = '/home/mio/kaggriculture/dev'
ITEMS = ('WHEAT', 'STRAWBERRY', 'MELON', 'TOMATO', 'MILK', 'WOOL', 'EGG', 'FERTILIZER')
TAPE = sys.argv[1] if len(sys.argv) > 1 else '/mnt/d/kaggle/data/analysis/ladder_opp_tapes/105468805_35d567.json'
PLAN = sys.argv[2] if len(sys.argv) > 2 else '/mnt/d/kaggle/kaggriculture/vn40_lab/plans/vN22a/105468805.json'
KN = json.loads(sys.argv[4]) if len(sys.argv) > 4 else {}


def run(agent_file, plan_path):
    os.environ['TAPE_FILE'] = TAPE
    os.environ['PLAN_FILE'] = plan_path or ''
    a = GA.load_agent(os.path.join(DEV, agent_file), 'c')
    a._P['plan_file'] = plan_path or ''
    if plan_path:
        a._P.update(KN)
    b = GA.load_agent(os.path.join(DEV, 'tape_agent.py'), 'o')
    g = kagsim.Game(int(json.load(open(TAPE))['seed']))
    daily = []
    buys = {}
    for t in range(719):
        ob = g.observe(0)
        d, h = ob['day'], ob['hour']
        act = a.agent(ob)
        for o in (act.get('market') or [])[:10]:
            if o and o[0] in ('BUY_SEED', 'BUY_PRODUCT', 'BUY_ANIMAL', 'BUY_LAND', 'HIRE'):
                k = o[0] + ':' + (o[1] if len(o) > 1 else '')
                buys[k] = buys.get(k, 0) + (int(o[2]) if len(o) > 2 else 1)
        g.step(act, b.agent(g.observe(1)))
        if h == 23:
            o2 = g.observe(0)
            pr = o2['farms'][0]
            daily.append((d, pr['money'], sum((o2['private'].get('shed') or {}).values()),
                          float((o2.get('market') or {}).get('prices', {}).get('WHEAT', 0)),
                          float((o2.get('market') or {}).get('prices', {}).get('STRAWBERRY', 0)),
                          float((o2.get('market') or {}).get('prices', {}).get('MILK', 0))))
    t0, t1 = g.telemetry(0), g.telemetry(1)
    f = g.observe(0)['farms']
    return {'me': f[0]['money'], 'op': f[1]['money'], 'tel': t0, 'otel': t1, 'daily': daily, 'buys': buys}


A = run('vN22a.py', '')
B = run('vN40a.py', PLAN)
print('tape=%s' % os.path.basename(TAPE))
print('%-14s %10s %10s %10s' % ('', 'parent', 'track', 'delta'))
for k in ('me', 'op'):
    print('%-14s %10.0f %10.0f %10.0f' % (k, A[k], B[k], B[k] - A[k]))
for k in ('sell_revenue', 'total_spend', 'sold_units', 'shed_discarded_units', 'sell_dead_units', 'hire_paid'):
    if k in A['tel']:
        print('%-14s %10.0f %10.0f %10.0f' % (k, A['tel'][k], B['tel'][k], B['tel'][k] - A['tel'][k]))
print()
print('%-12s %8s %8s %8s | %8s %8s %8s | %8s %8s %8s' % ('item', 'prod_p', 'prod_t', 'Δprod', 'sold_p', 'sold_t', 'Δsold', 'osold_p', 'osold_t', 'Δosold'))
for it in ITEMS:
    pp = A['tel']['produced_by_item'].get(it, 0); pt = B['tel']['produced_by_item'].get(it, 0)
    sp = A['tel']['sold_by_item'].get(it, 0); stk = B['tel']['sold_by_item'].get(it, 0)
    op_ = A['otel']['sold_by_item'].get(it, 0); ot = B['otel']['sold_by_item'].get(it, 0)
    print('%-12s %8.0f %8.0f %+8.0f | %8.0f %8.0f %+8.0f | %8.0f %8.0f %+8.0f' % (it, pp, pt, pt - pp, sp, stk, stk - sp, op_, ot, ot - op_))
print()
print('买单件数(下单口径):')
ks = sorted(set(A['buys']) | set(B['buys']))
for k in ks:
    print('  %-22s %8d %8d %+8d' % (k, A['buys'].get(k, 0), B['buys'].get(k, 0), B['buys'].get(k, 0) - A['buys'].get(k, 0)))
print()
print('逐日 h23 后: 钱 / 仓件数 / 麦价 / 莓价 / 奶价')
print('  %-4s %9s %9s %5s %5s | %9s %9s %5s %5s' % ('d', 'money_p', 'money_t', 'shd_p', 'shd_t', 'pWHT_p', 'pWHT_t', 'pB_p', 'pB_t'))
for i in range(len(A['daily'])):
    ap, bp = A['daily'][i], B['daily'][i]
    print('  %-4d %9.0f %9.0f %5d %5d | %9.1f %9.1f %5.0f %5.0f' % (ap[0], ap[1], bp[1], ap[2], bp[2], ap[3], bp[3], ap[4], bp[4]))
