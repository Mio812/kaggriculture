# -*- coding: utf-8 -*-
"""keiz_diag.py — 只读自查: (a) 6 条带的 h100 是否真的全同(开局脚本化) 与 tape 本体是否互异;
(b) sim_to_r5=0.0320 是不是量法 bug —— 打出与 r5s4 相同的那些步是哪几步、长什么样;
(c) 顺带报每条带的动作构成。"""
import collections
import glob
import json
import os
import sys

sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim  # noqa: E402
import grand_arena as GA  # noqa: E402

TAPES = '/mnt/d/kaggle/data/analysis/ladder_opp_tapes_top'
DEV = '/home/mio/kaggriculture/dev'
META = {r['ep']: r for r in json.load(open('/mnt/d/kaggle/kaggriculture/tape_lab/keiz_tapes_meta.json'))}
STEPS = 719

files = sorted(glob.glob(os.path.join(TAPES, '*.json')))
js = [json.load(open(p)) for p in files]
print('(a) h100 全表:')
for p, j in zip(files, js):
    print('   %-24s h100=%s  seed=%d  len=%d' % (os.path.basename(p), j['h100'], j['seed'], len(j['tape'])))
print('   不同 h100 个数 = %d ; 前100步全同 = %s' % (
    len({j['h100'] for j in js}), all(j['tape'][:100] == js[0]['tape'][:100] for j in js)))
pref = 0
while pref < STEPS and all(j['tape'][pref] == js[0]['tape'][pref] for j in js):
    pref += 1
print('   6 条带共同前缀长度 = %d 步 (即前 %d 步 keiz 完全脚本化, 与盘面无关)' % (pref, pref))
print('   tape 本体互异 = %s' % (len({json.dumps(j['tape'], sort_keys=True) for j in js}) == len(js)))

print('\n(b) sim_to_r5 明细 (v_r5s4pkg 坐对席, 带坐原席):')
for p, j in zip(files, js):
    ep = j['ep']
    cs = 1 - META[ep]['seat']
    a = GA.load_agent(os.path.join(DEV, 'v_r5s4pkg.py'), 'r5')
    g = kagsim.Game(int(j['seed']))
    hits = []
    for t in range(STEPS):
        mine = a.agent(g.observe(cs))
        if mine == j['tape'][t]:
            hits.append(t)
        g.step(mine, j['tape'][t]) if cs == 0 else g.step(j['tape'][t], mine)
    kinds = collections.Counter(json.dumps(j['tape'][t], sort_keys=True) for t in hits)
    print('   %s  同步数=%d/%d=%.4f  步下标前12=%s' % (ep, len(hits), STEPS, len(hits) / float(STEPS), hits[:12]))
    for k, c in kinds.most_common(3):
        print('        x%-3d %s' % (c, k[:110]))

print('\n(c) 带的动作构成(farmer 首词计数, 均值/局):')
agg = collections.Counter()
for j in js:
    for a in j['tape']:
        agg[(a['farmer'] or ['?'])[0]] += 1
for k, c in agg.most_common():
    print('   %-24s %6.1f/局' % (k, c / float(len(js))))
mk = sum(1 for j in js for a in j['tape'] if a.get('market'))
print('   带 market 指令的步: %.1f/局 ; hands 非空: %.1f/局' % (
    mk / float(len(js)), sum(1 for j in js for a in j['tape'] if a.get('hands')) / float(len(js))))
