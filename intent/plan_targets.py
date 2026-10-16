# -*- coding: utf-8 -*-
# 逐日计划目标表(策略规格的机器可读形式):按分支取每天各作物格数 / 各畜种数 / 象限 / 现金 / 当日雇工 / 当日各品卖量的中位数;
# 默认输出「强分支联合」(43dd38 Jared 支 + ba725a Zhongyi 支 + 86ea5c Andrey/Giulio 支 = 终局钱前三)与主干 89270c 两套。
# 用法: python intent/plan_targets.py <out json>
import os, sys, json, statistics, collections
IDX = '/mnt/d/kaggle/data/index'
L = json.load(open(IDX + '/strategy_ledger.json'))
K144 = '8ce01e427b/ec858a3b58'
SETS = {'strong3': ('43dd38', 'ba725a', '86ea5c'), 'main': ('89270c',), 'prashant_branch': ('022430',)}
CROPS = ('WHEAT', 'STRAWBERRY', 'MELON', 'CARROT', 'TOMATO'); ANIMALS = ('COW', 'SHEEP', 'GOOSE'); P = ('WHEAT', 'STRAWBERRY', 'MELON', 'MILK', 'WOOL', 'EGG', 'FERTILIZER', 'CARROT', 'TOMATO')
out = {}
for name, pref in SETS.items():
    rows = [r for r in L if r.get('c144') == K144 and r.get('c216') and r['c216'].startswith(pref)]
    days = []
    for d in range(30):
        rs = [r['days'][d] for r in rows if r['days'][d]['s']]
        med = lambda f: statistics.median([f(x) for x in rs]) if rs else None
        days.append({'crops': {c: med(lambda x, i=i: x['s']['crops'][i]) for i, c in enumerate(CROPS)}, 'animals': {a: med(lambda x, i=i: x['s']['animals'][i]) for i, a in enumerate(ANIMALS)},
                     'quads': med(lambda x: x['s']['quads']), 'money': med(lambda x: x['s']['money']), 'hires': med(lambda x: x['hires']),
                     'sell': {p: med(lambda x, i=i: x['sell'][i]) for i, p in enumerate(P)}, 'buy_feed': med(lambda x: x['buy_feed']), 'buy_fert': med(lambda x: x['buy_fert'])})
    out[name] = {'n': len(rows), 'won': sum(r['won'] for r in rows) / max(1, len(rows)), 'bank_med': statistics.median([r['bank'] for r in rows]) if rows else None, 'days': days}
json.dump(out, open(sys.argv[1], 'w'), ensure_ascii=False)
for name, o in out.items():
    print('== %s:n=%d 胜率 %.0f%% 终局中位 %.0f' % (name, o['n'], 100 * o['won'], o['bank_med'] or 0))
    print('   day  莓  瓜  麦  萝 | 牛 羊 鹅 | 象限 |  现金 | 雇 | 卖:麦 莓 瓜 奶 毛 蛋 肥')
    for d in (0, 1, 2, 3, 6, 9, 10, 11, 12, 15, 18, 21, 24, 27, 29):
        x = o['days'][d]; c = x['crops']; a = x['animals']; s = x['sell']
        print('   %3d %3.0f %3.0f %3.0f %3.0f | %2.0f %2.0f %2.0f | %4.0f | %5.0f | %2.0f | %3.0f %3.0f %3.0f %3.0f %3.0f %3.0f %3.0f' % (d, c['STRAWBERRY'], c['MELON'], c['WHEAT'], c['CARROT'], a['COW'], a['SHEEP'], a['GOOSE'], x['quads'], x['money'], x['hires'], s['WHEAT'], s['STRAWBERRY'], s['MELON'], s['MILK'], s['WOOL'], s['EGG'], s['FERTILIZER']))
