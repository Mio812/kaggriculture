# -*- coding: utf-8 -*-
"""把 vN22a 与「vN25a + 它自己的计划」在同一条录带上并排跑, 打印前 N 处动作分歧(只看 market 段)。
用来解释 T1 自跟踪为什么不是恒等复现。
"""
import argparse, json, os, sys

sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA

DEV = '/home/mio/kaggriculture/dev'
LAB = '/mnt/d/kaggle/kaggriculture/mpc_lab'

ap = argparse.ArgumentParser()
ap.add_argument('--tape', default='/mnt/d/kaggle/data/analysis/ladder_opp_tapes/105465257_48b2bc.json')
ap.add_argument('--plan', default=None)
ap.add_argument('--mode', type=int, default=0)
ap.add_argument('--n', type=int, default=8)
a = ap.parse_args()

seed = json.load(open(a.tape))['seed']
plan = a.plan or os.path.join(LAB, 'plans/vN22a_self_%d.json' % seed)
os.environ['TAPE_FILE'] = a.tape
os.environ.pop('PLAN_FILE', None)

m1 = GA.load_agent(os.path.join(DEV, 'vN25a.py'), 'c'); m1._P['plan_file'] = plan; m1._P['plan_sell_mode'] = a.mode
m2 = GA.load_agent(os.path.join(DEV, 'vN22a.py'), 'r')
o1 = GA.load_agent(os.path.join(DEV, 'tape_agent.py'), 'o1')
o2 = GA.load_agent(os.path.join(DEV, 'tape_agent.py'), 'o2')
g1 = kagsim.Game(seed); g2 = kagsim.Game(seed)

P = json.load(open(plan))
pdays = {int(e['day']): e['sell'] for e in P['days']}

n = 0
print('plan=%s mode=%d tape=%s seed=%d' % (os.path.basename(plan), a.mode, os.path.basename(a.tape), seed))
for t in range(719):
    ob1 = g1.observe(0); ob2 = g2.observe(0)
    A = m1.agent(ob1); B = m2.agent(ob2)
    ma = [o for o in A['market'] if o[0] == 'SELL']
    mb = [o for o in B['market'] if o[0] == 'SELL']
    same_state = json.dumps(ob1['private'], sort_keys=True) == json.dumps(ob2['private'], sort_keys=True)
    if json.dumps(A, sort_keys=True) != json.dumps(B, sort_keys=True) and n < a.n:
        d, h = ob1['day'], ob1['hour']
        pl = {k: [w for w in v if w[0] <= h <= w[1]] for k, v in (pdays.get(d) or {}).items()}
        pl = {k: v for k, v in pl.items() if v}
        print('\n#%d step=%d d%d h%d  同状态=%s' % (n, t, d, h, same_state))
        print('   shed(me) =%s' % {k: v for k, v in ob1['private']['shed'].items() if v})
        print('   shed(ref)=%s' % {k: v for k, v in ob2['private']['shed'].items() if v})
        print('   计划本小时窗口: %s' % pl)
        print('   me  SELL=%s | 全单 %s' % (ma, json.dumps(A['market'])[:220]))
        print('   ref SELL=%s | 全单 %s' % (mb, json.dumps(B['market'])[:220]))
        if A.get('farmer') != B.get('farmer') or A.get('hands') != B.get('hands'):
            print('   单位动作也不同: me farmer=%s hands=%s / ref farmer=%s hands=%s' % (A['farmer'], A['hands'], B['farmer'], B['hands']))
        n += 1
    g1.step(A, o1.agent(g1.observe(1)))
    g2.step(B, o2.agent(g2.observe(1)))

f1 = g1.observe(0)['farms']; f2 = g2.observe(0)['farms']
t1 = g1.telemetry(0); t2 = g2.telemetry(0)
print('\n终局 me=%.0f (opp %.0f)  ref=%.0f (opp %.0f)' % (f1[0]['money'], f1[1]['money'], f2[0]['money'], f2[1]['money']))
print('sold_units me=%d ref=%d | sell_dead me=%d ref=%d | discard me=%d ref=%d' % (
    t1['sold_units'], t2['sold_units'], t1['sell_dead_units'], t2['sell_dead_units'],
    sum(t1['discarded_by_item'].values()), sum(t2['discarded_by_item'].values())))
print('sold me =%s' % {k: v for k, v in t1['sold_by_item'].items() if v})
print('sold ref=%s' % {k: v for k, v in t2['sold_by_item'].items() if v})
