# -*- coding: utf-8 -*-
# 从参照路线在活对手池 41 局里的实际逐日状态(gap_pool_ref_feelB80.json)取均值, 生成执行器计划表 index/plan_ref41.json:
#   这就是参照在这些局里真正做的事(不是族中位数), 是「同计划复现」最严格的目标。
import json, sys
I = '/mnt/d/kaggle/data/index'
R = json.load(open(I + '/gap_pool_ref_feelB80.json'))
n = len(R)
CROPS = ('WHEAT', 'STRAWBERRY', 'MELON', 'CARROT', 'TOMATO'); ANI = ('COW', 'SHEEP', 'GOOSE')
PRODUCTS = ('WHEAT', 'STRAWBERRY', 'MELON', 'MILK', 'WOOL', 'EGG', 'FERTILIZER', 'CARROT', 'TOMATO')
plan = []
for d in range(30):
    row = {'day': d, 'money': int(sum(r['days'][d]['money'] for r in R) / n), 'quads': int(round(sum(r['days'][d]['quads'] for r in R) / n)),
           'hires': int(round(sum(r['days'][d]['hires'] for r in R) / n)), 'sell': {}, 'buy_feed': 0, 'buy_fert': 0, 'fert': {'STRAWBERRY': 1}}
    for j, c in enumerate(CROPS):
        row[c] = int(round(sum(r['days'][d]['crops'][j] for r in R) / n))
    for j, a in enumerate(ANI):
        row[a] = int(round(sum(r['days'][d]['animals'][j] for r in R) / n))
    for j, pr in enumerate(PRODUCTS):
        row['sell'][pr] = int(round(sum(r['days'][d]['sell'][j] for r in R) / n))
    plan.append(row)
# 目标提前一天(执行器 h0 按「明天应有」种/买);短周期作物取未来三天最小(轨迹要降就不补)
for d in range(30):
    for c in CROPS:
        if c in ('STRAWBERRY', 'TOMATO'):
            plan[d]['plant_' + c] = plan[min(29, d + 1)][c]
        else:
            plan[d]['plant_' + c] = min(plan[min(29, d + j)][c] for j in (1, 2, 3))
    for a in ANI:
        plan[d]['buy_' + a] = max(plan[d][a], plan[min(29, d + 1)][a])
# 象限:用均值 ≥ x.5 取整已含;确保单调
for d in range(1, 30):
    plan[d]['quads'] = max(plan[d]['quads'], plan[d - 1]['quads'])
json.dump(plan, open(I + '/plan_ref41.json', 'w'))
for d in (0, 1, 3, 6, 8, 9, 11, 12, 15, 20, 24, 26, 28, 29):
    p = plan[d]
    print('d%02d 麦 %2d 瓜 %2d 莓 %2d 萝 %2d | 牛 %d 羊 %d 鹅 %d | 雇 %2d 象限 %d 现金 %6d | 种:麦 %2d 莓 %2d 萝 %2d' % (
        d, p['WHEAT'], p['MELON'], p['STRAWBERRY'], p['CARROT'], p['COW'], p['SHEEP'], p['GOOSE'], p['hires'], p['quads'], p['money'], p['plant_WHEAT'], p['plant_STRAWBERRY'], p['plant_CARROT']))
