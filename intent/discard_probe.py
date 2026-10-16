# -*- coding: utf-8 -*-
# 夜里倒仓丢弃探针:h23 各单位手持 + 仓存 vs 次日 h0 仓存 ⇒ 被 drop_inventories 丢掉的件数(仓 100 格)。
import os, sys, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'; TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
import kagsim, grand_arena as GA
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
a = GA.load_agent(os.environ.get('VR2_PATH', '/mnt/d/kaggle/kaggriculture/dev_vR2.py'), 'vr2disc')
g = kagsim.Game(int(os.environ.get('SEED', '1000003')))
tot = 0; rows = []
for i in range(719):
    o = g.observe(0); A = a.agent(o)
    if i % 24 == 23:
        pv = o.get('private') or {}; sh = pv.get('shed') or {}
        shed23 = sum(int(v) for v in sh.values())
        carried = sum(int(n) for inv in (pv.get('inventories') or []) for n in inv.values())
        # 本步(h23)的市场单还会改变仓存;近似忽略
        g.step(A, PASS)
        o2 = g.observe(0); sh2 = (o2.get('private') or {}).get('shed') or {}
        shed0 = sum(int(v) for v in sh2.values())
        lost = max(0, shed23 + carried - shed0)
        tot += lost
        rows.append((i // 24, shed23, carried, shed0, lost))
        continue
    g.step(A, PASS)
print('日  h23仓存  h23手持  次日h0仓存  丢弃(下界)')
for r in rows:
    if r[4] > 0 or r[0] % 5 == 0:
        print('%-3d %6d %7d %9d %8d' % r)
print('全局丢弃(下界)合计 %d 件;终局 $%.0f' % (tot, g.observe(0)['farms'][0]['money']))
