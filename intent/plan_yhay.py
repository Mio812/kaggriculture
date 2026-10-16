# -*- coding: utf-8 -*-
# 把 yhay81 shop-router 基带(人群主干, 子代理从 ahmedberatozer 笔记本解码的 13 条录带 base 路线 0)的时刻表写成执行器计划表 plan_yhay.json:
#   d0 瓜 12 麦 7 牛 2 羊 2 雇 5;牛 d2 3 / d3 4 / d6 6 / d7 8;羊 d8 4 / d9 6;鹅 d10 2 / d11 3;莓 d5 4 / d6 12 / d7 16 / d8 20 / d11 33;
#   买地 d6($1000)/ d11($2000);麦 ~30 格轮作;萝卜 d24-27 共 31 格;雇工 d0-5 3-5 / d6-9 7-8 / d10 起 9-11。其余(麦轨迹、雇工、莓衰减)沿用 plan_feel。
import json
I = '/mnt/d/kaggle/data/index'
F = json.load(open(I + '/plan_feel.json'))
P = [dict(r) for r in F]
def setv(key, vals):
    for d, v in vals.items():
        P[d][key] = v
cow = {0: 2, 1: 2, 2: 3, 3: 4, 4: 4, 5: 4, 6: 6}
for d in range(7, 30): cow[d] = 8
sheep = {d: 2 for d in range(0, 8)}; sheep.update({8: 4});
for d in range(9, 30): sheep[d] = 6
goose = {d: 0 for d in range(0, 10)}; goose[10] = 2
for d in range(11, 30): goose[d] = 3
setv('COW', cow); setv('SHEEP', sheep); setv('GOOSE', goose)
straw = {0: 0, 1: 0, 2: 0, 3: 0, 4: 0, 5: 4, 6: 12, 7: 16, 8: 20, 9: 20, 10: 20, 11: 33}
for d in range(12, 30):
    straw[d] = P[d]['STRAWBERRY'] if P[d]['STRAWBERRY'] >= 13 else max(0, min(33, P[d]['STRAWBERRY']))
straw[12] = 33; straw[13] = 33
setv('STRAWBERRY', straw)
melon = {d: 12 for d in range(1, 11)}; melon[0] = 12
for d in range(11, 30): melon[d] = 0
setv('MELON', melon)
quads = {d: 1 for d in range(0, 6)}
for d in range(6, 11): quads[d] = 2
for d in range(11, 30): quads[d] = 3
setv('quads', quads)
carrot = {d: 0 for d in range(30)}
for d in range(24, 29): carrot[d] = 31
carrot[29] = 20
setv('CARROT', carrot)
hires = {0: 5, 1: 4, 2: 4, 3: 5, 4: 4, 5: 5, 6: 8, 7: 8, 8: 10, 9: 9}
for d in range(10, 30): hires[d] = 11
hires[28] = 9; hires[29] = 7
setv('hires', hires)
# 目标提前一天(与 plan_from_targets 一致);短周期作物取未来三天最小
CROPS = ('WHEAT', 'MELON', 'STRAWBERRY', 'CARROT', 'TOMATO'); ANI = ('COW', 'SHEEP', 'GOOSE')
for d in range(30):
    for c in CROPS:
        if c in ('STRAWBERRY', 'TOMATO', 'MELON'):
            P[d]['plant_' + c] = P[min(29, d + 1)][c]
        else:
            P[d]['plant_' + c] = min(P[min(29, d + j)][c] for j in (1, 2, 3))
    for a in ANI:
        P[d]['buy_' + a] = max(P[d][a], P[min(29, d + 1)][a])
    P[d]['fert'] = {'STRAWBERRY': 1}
json.dump(P, open(I + '/plan_yhay.json', 'w'))
for d in (0, 1, 3, 5, 6, 7, 8, 9, 11, 12, 15, 20, 24, 26, 29):
    p = P[d]
    print('d%02d 麦 %2d 瓜 %2d 莓 %2d 萝 %2d | 牛 %d 羊 %2d 鹅 %d | 雇 %2d 象限 %d | 种:麦 %2d 莓 %2d 萝 %2d 买:牛 %d 羊 %2d 鹅 %d' % (
        d, p['WHEAT'], p['MELON'], p['STRAWBERRY'], p['CARROT'], p['COW'], p['SHEEP'], p['GOOSE'], p['hires'], p['quads'],
        p['plant_WHEAT'], p['plant_STRAWBERRY'], p['plant_CARROT'], p['buy_COW'], p['buy_SHEEP'], p['buy_GOOSE']))
