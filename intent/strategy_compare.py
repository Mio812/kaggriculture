# -*- coding: utf-8 -*-
# 策略对比:按 216 步分支簇分组, 输出各分支逐日策略变量的中位数(草莓/瓜/麦格数, 牛羊鹅, 雇工, 各品卖量, 现金, 首卖瓜小时), 及胜率/终局钱。
# 用法: python intent/strategy_compare.py [簇前缀,...]   默认对比 022430(Prashant/CemBas) 44f547(Jesse) 43dd38(Jared) 89270c(主干) 9a44fe(feel)
import os, sys, json, collections, statistics
IDX = '/mnt/d/kaggle/data/index'
L = json.load(open(IDX + '/strategy_ledger.json'))
K144 = '8ce01e427b/ec858a3b58'
want = (sys.argv[1].split(',') if len(sys.argv) > 1 else ['022430', '44f547', '43dd38', '89270c', '9a44fe', 'ba725a', '86ea5c'])
groups = collections.defaultdict(list)
for r in L:
    if r.get('c144') != K144 or not r.get('c216'):
        continue
    for w in want:
        if r['c216'].startswith(w):
            groups[w].append(r)
CROPS = ('WHEAT', 'STRAWBERRY', 'MELON', 'CARROT', 'TOMATO'); ANIMALS = ('COW', 'SHEEP', 'GOOSE'); PRODUCTS = ('WHEAT', 'STRAWBERRY', 'MELON', 'MILK', 'WOOL', 'EGG', 'FERTILIZER', 'CARROT', 'TOMATO')


def med(xs):
    xs = [x for x in xs if x is not None]
    return statistics.median(xs) if xs else float('nan')


def fmt_row(label, vals):
    return '%-26s ' % label + ' '.join('%7s' % ('%.0f' % v if v == v else '-') for v in vals)


print('%-26s ' % '分支' + ' '.join('%7s' % w for w in want))
print(fmt_row('席位数', [len(groups[w]) for w in want]))
print(fmt_row('胜率 %', [100.0 * sum(r['won'] for r in groups[w]) / max(1, len(groups[w])) for w in want]))
print(fmt_row('终局钱中位 k', [med([r['bank'] for r in groups[w]]) / 1000 for w in want]))
for d in (6, 9, 12, 15, 20, 25):
    for ci, cn in ((1, '草莓格'), (2, '瓜格'), (0, '麦格')):
        print(fmt_row('d%d %s' % (d, cn), [med([r['days'][d]['s']['crops'][ci] for r in groups[w] if r['days'][d]['s']]) for w in want]))
    print(fmt_row('d%d 牛/羊/鹅' % d, [med([sum(r['days'][d]['s']['animals']) for r in groups[w] if r['days'][d]['s']]) for w in want]))
    print(fmt_row('d%d 鹅' % d, [med([r['days'][d]['s']['animals'][2] for r in groups[w] if r['days'][d]['s']]) for w in want]))
    print(fmt_row('d%d 现金 k' % d, [med([r['days'][d]['s']['money'] for r in groups[w] if r['days'][d]['s']]) / 1000 for w in want]))
    print(fmt_row('d%d 象限' % d, [med([r['days'][d]['s']['quads'] for r in groups[w] if r['days'][d]['s']]) for w in want]))
print('--- 全局累计(中位)')
print(fmt_row('雇工总数', [med([sum(x['hires'] for x in r['days']) for r in groups[w]]) for w in want]))
print(fmt_row('买麦(饲料)总', [med([sum(x['buy_feed'] for x in r['days']) for r in groups[w]]) for w in want]))
print(fmt_row('买肥总', [med([sum(x['buy_fert'] for x in r['days']) for r in groups[w]]) for w in want]))
for pi, pn in enumerate(PRODUCTS):
    print(fmt_row('卖 %s 总件' % pn, [med([sum(x['sell'][pi] for x in r['days']) for r in groups[w]]) for w in want]))
for pi, pn in enumerate(PRODUCTS):
    print(fmt_row('卖 %s 估计收入 k' % pn, [med([sum(x['rev'][pi] for x in r['days']) for r in groups[w]]) / 1000 for w in want]))
print(fmt_row('首卖瓜 步(d10=240)', [med([r['days'][10]['melon_h'] if r['days'][10]['melon_h'] is not None else None for r in groups[w]]) for w in want]))
print(fmt_row('d10 卖瓜件', [med([r['days'][10]['sell'][2] for r in groups[w]]) for w in want]))
print(fmt_row('d15-29 日均卖草莓', [med([sum(x['sell'][1] for x in r['days'][15:]) / 15.0 for r in groups[w]]) for w in want]))
print(fmt_row('d15-29 日均卖奶', [med([sum(x['sell'][3] for x in r['days'][15:]) / 15.0 for r in groups[w]]) for w in want]))
print(fmt_row('d15-29 日均雇工', [med([sum(x['hires'] for x in r['days'][15:]) / 15.0 for r in groups[w]]) for w in want]))
