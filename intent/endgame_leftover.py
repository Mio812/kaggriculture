# -*- coding: utf-8 -*-
# 终局遗留账:vT7i(打包)vs 镜像对手, 在 step 718 观测(最后一步动作前)统计 畜格未收产品 / 作物可收未收 / 单位背包 / 仓内未卖, 按当时价折钱;再看最后一步后仓里剩什么。
import os, sys, json, collections
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA
AG = os.environ.get('AGENT', '/home/mio/kaggriculture/dev/sub_vT7i_tet.py')
B = GA.load_agent(AG, 'lb'); A = GA.load_agent(AG, 'la')
PROD = {'GOOSE': 'EGG', 'COW': 'MILK', 'SHEEP': 'WOOL'}
seeds = [int(x) for x in os.environ.get('SEEDS', '2000003,2104732,2209461,2314190,2418919,2523648').split(',')]
tot = collections.Counter(); val = collections.Counter()
for seed in seeds:
    g = kagsim.Game(seed)
    for t in range(718):
        g.step(B.agent(g.observe(0)), A.agent(g.observe(1)))
    o = g.observe(0); f = o['farms'][0]; px = o['market']['prices']
    anim = collections.Counter(); crop = collections.Counter(); ready_tiles = 0
    for y in range(10):
        for x in range(10):
            tt = f['tiles'][y][x]
            if not isinstance(tt, dict): continue
            if tt.get('animal') and int(tt.get('yield_units', 0) or 0) > 0:
                anim[PROD[tt['animal']]] += int(tt['yield_units']); ready_tiles += 1
            if tt.get('kind') == 'PLANT' and int(tt.get('yield_units', 0) or 0) > 0:
                crop[tt['crop']] += int(tt['yield_units'])
    inv = collections.Counter()
    for u in (o['private'].get('inventories') or []):
        for k, v in (u or {}).items():
            if k not in ('COW', 'SHEEP', 'GOOSE') and v: inv[k] += int(v)
    # 走完最后一步, 看仓里剩什么(= 没卖掉的)
    g.step(B.agent(o), A.agent(g.observe(1)))
    left = {k: v for k, v in (g.observe(0)['private']['shed'] or {}).items() if v and k not in ('COW', 'SHEEP', 'GOOSE')}
    v_anim = sum(q * float(px.get(k, 0) or 0) for k, q in anim.items()); v_crop = sum(q * float(px.get(k, 0) or 0) for k, q in crop.items()); v_inv = sum(q * float(px.get(k, 0) or 0) for k, q in inv.items())
    print('seed %d step718: 畜格未收 %s(%d 格, ≈$%.0f) | 作物可收未收 %s(≈$%.0f) | 单位背包 %s(≈$%.0f) | 终局仓剩 %s | 价 奶%d 毛%d 蛋%d 莓%d' % (seed, dict(anim), ready_tiles, v_anim, dict(crop), v_crop, dict(inv), v_inv, left, px['MILK'], px['WOOL'], px['EGG'], px['STRAWBERRY']))
    tot['anim'] += v_anim; tot['crop'] += v_crop; tot['inv'] += v_inv
print('均值/局: 畜格未收 ≈$%.0f, 作物未收 ≈$%.0f, 背包未卖 ≈$%.0f' % (tot['anim'] / len(seeds), tot['crop'] / len(seeds), tot['inv'] / len(seeds)))
