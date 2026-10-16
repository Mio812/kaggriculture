# -*- coding: utf-8 -*-
# 实现产量探针:整局里每种作物 HARVEST 次数 vs 实际产出件数 => 每次收获实现多少件(编译器单格上限:麦 6 / 莓 8 / 瓜 6 / 番茄 8)。
# LP 记忆:r5 麦实测 3.19/6、我莓 5.55/8 —— 全局里施肥漏做、窗口浇水漏做会把单产打折。参照系 = 编译器/引擎上限。
# 产出估计 = 卖出 + 终局仓存 + 喂食消耗(麦);动作归属 = 执行 HARVEST 时单位所站格的作物/动物。
import os, sys, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
SIM = '/home/mio/kaggriculture/kaggriculture-cppsim'
TOOLS = '/mnt/d/kaggle/kaggriculture/tools'
sys.path.insert(0, SIM); sys.path.insert(0, TOOLS)
import kagsim, grand_arena as GA
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
a = GA.load_agent('/mnt/d/kaggle/kaggriculture/dev_vR2.py', 'vr2')
g = kagsim.Game(int(os.environ.get('SEED', '1000003')))
harv = collections.Counter(); fert = collections.Counter(); water = collections.Counter()
sold = collections.Counter(); fed = 0
PROD_OF = {'COW': 'MILK', 'SHEEP': 'WOOL', 'GOOSE': 'EGG'}
for i in range(719):
    o = g.observe(0); f = o['farms'][0]
    A = a.agent(o)
    pos = [tuple(f['farmer'])] + [tuple(h) for h in (f.get('hands') or [])]
    ops = [A['farmer']] + A['hands'][:len(pos) - 1]
    for (x, y), op in zip(pos, ops):
        if not op: continue
        t = f['tiles'][y][x]
        key = None
        if isinstance(t, dict):
            key = t.get('crop') or t.get('animal')
        if op[0] == 'HARVEST' and key: harv[key] += 1
        if op[0] == 'FERTILIZE' and key: fert[key] += 1
        if op[0] == 'WATER' and key: water[key] += 1
        if op[0] == 'FEED' and key: fed += 1
    for m in A['market']:
        if m and m[0] == 'SELL' and len(m) > 2:
            try: sold[m[1]] += int(m[2])
            except Exception: pass
    g.step(A, PASS)
o = g.observe(0); shed = (o.get('private') or {}).get('shed') or {}
CAP = {'WHEAT': 6, 'CARROT': 4, 'MELON': 6, 'STRAWBERRY': 8, 'TOMATO': 8}
print('%-11s %7s %7s %7s %9s %9s %10s' % ('品类', '收获次', '施肥次', '浇水次', '产出件', '件/收获', '编译器上限'))
print('-' * 66)
for c in ('WHEAT', 'MELON', 'STRAWBERRY', 'CARROT', 'TOMATO'):
    if harv[c] == 0: continue
    produced = sold[c] + int(shed.get(c, 0)) + (fed if c == 'WHEAT' else 0)
    # 非 ongoing 一次收获 = 一个生命周期;ongoing 每次产出后收一次
    print('%-11s %7d %7d %7d %9d %9.2f %10s' % (c, harv[c], fert[c], water[c], produced, produced / harv[c],
          ('%d/周期' % CAP[c]) if c in ('WHEAT', 'MELON', 'CARROT') else ('2/次(施肥) 1/次(不施)')))
for an in ('COW', 'SHEEP', 'GOOSE'):
    if harv[an] == 0: continue
    pr = PROD_OF[an]; produced = sold[pr] + int(shed.get(pr, 0))
    print('%-11s %7d %7s %7s %9d %9.2f %10s' % (an + '→' + pr, harv[an], '—', '—', produced, produced / harv[an],
          '牛3/2天·羊4/3天(全喂照)'))
print()
print('读法:麦 件/收获 < 6 = 窗口内漏浇或漏肥(一次施肥盖 3 天, 龄 2 施即可);莓 < 2/次 = 产出前夜没浇+肥。')
print('      施肥次/收获次:麦应 ≈1, 莓每次产出前夜 1 次。参照系是编译器验证过的引擎上限, 不是任何对手。')
