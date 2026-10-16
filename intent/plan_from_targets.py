# -*- coding: utf-8 -*-
# 把逐日计划目标表(plan_targets.json 的某一套)转成执行器可读的逐日计划:每天 牛/羊/鹅 目标头数、麦/瓜/莓/萝卜 目标格数、雇工数、象限数、现金储备。
# 用法: python intent/plan_from_targets.py strong3 <out json>
import sys, json
IDX = '/mnt/d/kaggle/data/index'
_arg = sys.argv[1]
if '@' in _arg:                                          # <file>@<key>:玩家计划(intent/player_plan.py 的输出)
    _f, _k = _arg.split('@', 1); T = json.load(open(_f))[_k]
else:
    T = json.load(open(IDX + '/plan_targets.json'))[_arg]
plan = []
for d, x in enumerate(T['days']):
    c = x['crops']; a = x['animals']
    plan.append({'day': d, 'COW': int(round(a['COW'] or 0)), 'SHEEP': int(round(a['SHEEP'] or 0)), 'GOOSE': int(round(a['GOOSE'] or 0)),
                 'WHEAT': int(round(c['WHEAT'] or 0)), 'MELON': int(round(c['MELON'] or 0)), 'STRAWBERRY': int(round(c['STRAWBERRY'] or 0)), 'CARROT': int(round(c['CARROT'] or 0)), 'TOMATO': int(round(c['TOMATO'] or 0)),
                 'hires': int(round(x['hires'] or 0)), 'quads': int(round(x['quads'] or 1)), 'money': int(round(x['money'] or 0)),
                 'sell': {k: int(round(v or 0)) for k, v in x['sell'].items()}, 'buy_feed': int(round(x['buy_feed'] or 0)), 'buy_fert': int(round(x['buy_fert'] or 0))})
# 当天的种植/买畜目标 = 明天 h0 该有的数(作物次日才算入格数);允许下降(路线 d6 麦 7→3 腾格给莓, 收完不补种)
for d in range(29):
    for k in ('WHEAT', 'MELON', 'STRAWBERRY', 'CARROT', 'TOMATO'):
        if k in ('STRAWBERRY', 'TOMATO'):
            plan[d]['plant_' + k] = plan[d + 1][k]                                  # 长命作物:补到明天应有数
        else:
            plan[d]['plant_' + k] = min(plan[min(29, d + j)][k] for j in (1, 2, 3))  # 短周期作物:目标随后三天要降就不补种(中位轨迹逐日不自洽, 取最小)
    for k in ('COW', 'SHEEP', 'GOOSE'):
        plan[d]['buy_' + k] = max(plan[d][k], plan[d + 1][k])
for k in ('WHEAT', 'MELON', 'STRAWBERRY', 'CARROT', 'TOMATO'):
    plan[29]['plant_' + k] = plan[29][k]
for k in ('COW', 'SHEEP', 'GOOSE'):
    plan[29]['buy_' + k] = plan[29][k]
json.dump(plan, open(sys.argv[2], 'w'))
print('逐日计划 %s → %s;检查点:' % (sys.argv[1], sys.argv[2]))
for d in (0, 1, 5, 6, 8, 9, 11, 12, 15, 20):
    p = plan[d]; print('  d%2d 种:麦 %2d 瓜 %2d 莓 %2d | 畜:牛 %d 羊 %2d | 雇 %2d 象限 %d 现金 %5d' % (d, p['plant_WHEAT'], p['plant_MELON'], p['plant_STRAWBERRY'], p['buy_COW'], p['buy_SHEEP'], p['hires'], p['quads'], p['money']))
