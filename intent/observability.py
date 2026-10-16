# -*- coding: utf-8 -*-
# 建「对手出货推断器」之前必须先问: 哪些是【直接可观测】的, 哪些才真的要推断?
# (0908 解剖时打印过对手 shed 全是 0 —— 要分清是「被遮蔽」还是「它真的清空了」)
import os, sys, json, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA
TAPE = '/mnt/d/kaggle/data/analysis/ladder_opp_tapes/105468805_35d567.json'
DEV = '/home/mio/kaggriculture/dev'
os.environ['TAPE_FILE'] = TAPE
a = GA.load_agent(DEV + '/vN22c.py', 'c'); b = GA.load_agent(DEV + '/tape_agent.py', 'o')
g = kagsim.Game(int(json.load(open(TAPE))['seed']))
print('=== farm 字段可见性(席位 0 的视角) ===')
shown = False
mine_nz = opp_nz = collections.Counter()
mine_nz, opp_nz = collections.Counter(), collections.Counter()
for step in range(719):
    o0, o1 = g.observe(0), g.observe(1)
    if not shown:
        f0, f1 = o0['farms'][0], o0['farms'][1]
        print('  我方 farm keys :', sorted(f0.keys()))
        print('  对手 farm keys :', sorted(f1.keys()))
        print('  只在我方出现的 :', sorted(set(f0) - set(f1)))
        print('  private        :', sorted((o0.get('private') or {}).keys()))
        shown = True
    f0, f1 = o0['farms'][0], o0['farms'][1]
    for k, v in (f0.get('shed') or {}).items():
        if v: mine_nz[k] += 1
    for k, v in (f1.get('shed') or {}).items():
        if v: opp_nz[k] += 1
    if (f1.get('inventories') or [{}])[0]:
        opp_nz['背包非空'] += 1
    if (f0.get('inventories') or [{}])[0]:
        mine_nz['背包非空'] += 1
    act = a.agent(o0)
    g.step(act, b.agent(o1))
print()
print('=== 719 步里「非零」的步数 ===')
print('%-14s %10s %10s' % ('字段', '我方', '对手'))
for k in sorted(set(mine_nz) | set(opp_nz)):
    print('%-14s %10d %10d %s' % (k, mine_nz.get(k, 0), opp_nz.get(k, 0),
          '<<< 对手侧恒为 0 => 被遮蔽或它真的不囤' if opp_nz.get(k, 0) == 0 and mine_nz.get(k, 0) > 0 else ''))
f = g.observe(0)['farms']
print()
print('对手终局: money=%s  tiles 可见=%s  shed=%s' % (f[1].get('money'), f[1].get('tiles') is not None, f[1].get('shed')))
