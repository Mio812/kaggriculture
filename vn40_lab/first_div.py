# -*- coding: utf-8 -*-
"""父版本 vs 跟踪版 在同一 seed+录带上的【逐步逐动作】对照: 报前 N 个分歧步与上下文。
用法: python first_div.py <tape.json> <plan.json> [N] [knobs_json]
两局各自独立推进(分歧之后状态就不同了), 所以只有【第一个】分歧是纯净的, 后面的只作趋势参考。"""
import json, os, sys
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA

DEV = '/home/mio/kaggriculture/dev'
TAPE = sys.argv[1]
PLAN = sys.argv[2]
N = int(sys.argv[3]) if len(sys.argv) > 3 else 6
KN = json.loads(sys.argv[4]) if len(sys.argv) > 4 else {}
os.environ['TAPE_FILE'] = TAPE
os.environ['PLAN_FILE'] = ''

a = GA.load_agent(os.path.join(DEV, 'vN22a.py'), 'p')
b = GA.load_agent(os.path.join(DEV, 'vN40a.py'), 'c')
b._P['plan_file'] = PLAN
b._P.update(KN)
o1 = GA.load_agent(os.path.join(DEV, 'tape_agent.py'), 'o1')
o2 = GA.load_agent(os.path.join(DEV, 'tape_agent.py'), 'o2')
seed = int(json.load(open(TAPE))['seed'])
g1 = kagsim.Game(seed); g2 = kagsim.Game(seed)
pl = {int(e['day']): e for e in json.load(open(PLAN))['days']}

norm = lambda x: json.dumps(x, sort_keys=True, default=str)
nd = 0
for t in range(719):
    ob1 = g1.observe(0); ob2 = g2.observe(0)
    A = a.agent(ob1); B = b.agent(ob2)
    if norm(A) != norm(B) and nd < N:
        nd += 1
        d, h = ob1['day'], ob1['hour']
        e = pl.get(d, {})
        print('=== 分歧 #%d  step=%d  d%d h%d ===' % (nd, t, d, h))
        print('  计划: plant=%s herd=%s hands=%s land=%s' % (e.get('plant'), e.get('herd'), e.get('hands'), e.get('land')))
        for tag, ob in (('par', ob1), ('trk', ob2)):
            pr = ob['private']; f = ob['farms'][0]
            nc = {}
            for row in f['tiles']:
                for x in row:
                    if isinstance(x, dict) and x.get('kind') == 'PLANT':
                        nc[x.get('crop')] = nc.get(x.get('crop'), 0) + 1
                    elif isinstance(x, dict) and x.get('animal'):
                        nc[x['animal']] = nc.get(x['animal'], 0) + 1
            print('  %s money=%8.1f hands=%d tiles=%s seeds=%s shed=%s' % (
                tag, f['money'], len(f['hands']), {k: v for k, v in sorted(nc.items())},
                {k: v for k, v in (pr.get('seeds') or {}).items() if v},
                {k: v for k, v in (pr.get('shed') or {}).items() if v}))
        print('  par market=%s' % (A['market'],))
        print('  trk market=%s' % (B['market'],))
        if A['farmer'] != B['farmer'] or A['hands'] != B['hands']:
            print('  par ops=%s %s' % (A['farmer'], A['hands']))
            print('  trk ops=%s %s' % (B['farmer'], B['hands']))
        print()
    g1.step(A, o1.agent(g1.observe(1)))
    g2.step(B, o2.agent(g2.observe(1)))
f1 = g1.observe(0)['farms']; f2 = g2.observe(0)['farms']
print('终局 par me=%.0f op=%.0f diff=%+.0f | trk me=%.0f op=%.0f diff=%+.0f' % (
    f1[0]['money'], f1[1]['money'], f1[0]['money'] - f1[1]['money'],
    f2[0]['money'], f2[1]['money'], f2[0]['money'] - f2[1]['money']))
