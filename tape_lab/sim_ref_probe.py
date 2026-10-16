# -*- coding: utf-8 -*-
"""sim_ref_probe.py — 找出已有 12 条带里 `sim_to_r5` 的原始口径。

候选口径:
  A 同局我方(r5s4)录下的动作流         (tape_build.py 现用)
  B 裸 r5(dev/vF1_r5.py)在同一 seed、我方原席位、对手=该带 跑出来的动作流
只跑已有带里 sim_to_r5 与口径 A 不符的那几条 + 两条相符的当对照。
"""
import json
import os
import sys

sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim  # noqa: E402
import grand_arena as GA  # noqa: E402

DEV = '/home/mio/kaggriculture/dev'
EXIST = '/mnt/d/kaggle/data/analysis/ladder_opp_tapes'
REPDIR = '/mnt/d/kaggle/data/ladder_56011090'
STEPS = 719
REF = os.environ.get('REF_AGENT', 'vF1_r5.py')


def my_seat_of(ep):
    with open(os.path.join(REPDIR, '%s.json' % ep)) as f:
        rep = json.load(f)
    names = (rep.get('info') or {}).get('TeamNames') or []
    me = [i for i, n in enumerate(names) if str(n) == 'MioValentine'][0]
    return me


print('ref agent =', REF)
print('%-11s %-22s %8s %8s %8s   %s' % ('ep', 'opp', 'stored', 'A(r5s4)', 'B(ref)', 'first_div A/B'))
for f in sorted(os.listdir(EXIST)):
    if not f.endswith('.json'):
        continue
    d = json.load(open(os.path.join(EXIST, f)))
    ep = d['ep']
    tape_path = os.path.join(EXIST, f)
    me = my_seat_of(ep)
    os.environ['TAPE_FILE'] = tape_path
    a = GA.load_agent(os.path.join(DEV, REF), 'c')
    b = GA.load_agent(os.path.join(DEV, 'tape_agent.py'), 'o')
    g = kagsim.Game(int(d['seed']))
    ref_stream = []
    for t in range(STEPS):
        am = a.agent(g.observe(me))
        ao = b.agent(g.observe(1 - me))
        ref_stream.append(am)
        g.step(am if me == 0 else ao, ao if me == 0 else am)
    same = sum(1 for x, y in zip(ref_stream, d['tape']) if x == y)
    fdB = STEPS
    for i, (x, y) in enumerate(zip(ref_stream, d['tape'])):
        if x != y:
            fdB = i
            break
    # 口径 A 从回放重算
    with open(os.path.join(REPDIR, '%s.json' % ep)) as fh:
        rep = json.load(fh)
    a_me = [rep['steps'][t][me].get('action') for t in range(1, STEPS + 1)]
    sameA = sum(1 for x, y in zip(a_me, d['tape']) if x == y)
    fdA = STEPS
    for i, (x, y) in enumerate(zip(a_me, d['tape'])):
        if x != y:
            fdA = i
            break
    print('%-11s %-22s %8.4f %8.4f %8.4f   %d/%d %s' % (
        ep, str(d['name'])[:22], d['sim_to_r5'], sameA / float(STEPS), same / float(STEPS), fdA, fdB,
        'B_MATCH' if abs(same / float(STEPS) - d['sim_to_r5']) < 1e-9 else ('A_MATCH' if abs(sameA / float(STEPS) - d['sim_to_r5']) < 1e-9 else '')))
