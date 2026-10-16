# -*- coding: utf-8 -*-
# 0914 架构诊断:精英语料(≥2600)里「生产是否随店序/时段变化」。
#   ① 按店数条件化的种植/买畜均值(全语料 / 我方族 / 3000+ 非血统);② 按旬的种植(d0-9/10-19/20-29)对比我方路线;③ 同店序类里 3000+ 家族 vs 血统的钱。
import json, collections, statistics as S
rows = json.load(open('/mnt/d/kaggle/data/index/corpus_table_0914.json'))
OURK6 = '0a1e6d97'
def shopn(r, names): return sum(1 for s in (r.get('shops') or []) if s in names)
top = lambda r: (r['score'] or 0) >= 3000 and r['k6'] != OURK6
print('语料 %d 条; 店序非空 %d' % (len(rows), sum(1 for r in rows if r.get('shops'))))
for label, names, key, kind in (('披萨/农贸 → 番茄种植', ('PIZZA_SHOP', 'FARMERS_MARKET'), 'TOMATO', 'plants'), ('农贸/冰沙 → 萝卜种植', ('FARMERS_MARKET', 'SMOOTHIE_SHOP'), 'CARROT', 'plants'), ('宠物咖啡 → 鹅', ('PET_CAFE',), 'GOOSE', 'anim'), ('面包店/早午餐 → 麦种植', ('BAKERY', 'BRUNCH_SPOT'), 'WHEAT', 'plants'), ('毛线店 → 羊', ('YARN_STORE',), 'SHEEP', 'anim'), ('冰淇淋/冰沙 → 草莓种植', ('ICE_CREAM_SHOP', 'SMOOTHIE_SHOP'), 'STRAWBERRY', 'plants')):
    print('== %s(均值, n)' % label)
    for fam, sel in (('全语料', lambda r: True), ('血统(我方族)', lambda r: r['k6'] == OURK6), ('非血统 3000+', top)):
        parts = []
        for n in range(0, 5):
            g = [r for r in rows if sel(r) and min(shopn(r, names), 4) == n]
            if len(g) >= 15: parts.append('店%d: %.1f (n=%d)' % (n, S.mean(r[kind].get(key, 0) for r in g), len(g)))
        print('   %-12s %s' % (fam, ' | '.join(parts)))
print('== 按旬种植/买畜(均值):全语料 vs 我方族 vs 3000+ 非血统 vs 我方路线0')
for crop in ('WHEAT', 'STRAWBERRY', 'CARROT', 'TOMATO', 'MELON'):
    line = []
    for fam, sel in (('全语料', lambda r: True), ('我方族', lambda r: r['k6'] == OURK6), ('3000+非血统', top)):
        g = [r for r in rows if sel(r)]
        v = [S.mean((r['pdec'].get(crop) or [0, 0, 0])[i] for r in g) for i in range(3)]
        line.append('%s %s' % (fam, '/'.join('%.0f' % x for x in v)))
    print('   %-10s %s' % (crop, ' | '.join(line)))
for an in ('COW', 'SHEEP', 'GOOSE'):
    line = []
    for fam, sel in (('全语料', lambda r: True), ('我方族', lambda r: r['k6'] == OURK6), ('3000+非血统', top)):
        g = [r for r in rows if sel(r)]
        v = [S.mean((r['adec'].get(an) or [0, 0, 0])[i] for r in g) for i in range(3)]
        line.append('%s %s' % (fam, '/'.join('%.1f' % x for x in v)))
    print('   %-10s %s' % (an, ' | '.join(line)))
print('   我方路线0: WHEAT 31/75/57 STRAWBERRY 20/13/0 CARROT 0/0/31 TOMATO 0/0/0 MELON 12/0/0 | COW 8/0/0 SHEEP 6/0/0 GOOSE 0/3/0')
# 萝卜种植数与店序:3000+ 非血统里 萝卜 d20-29 种植 vs 农贸/冰沙店数
print('== 3000+ 非血统:d20-29 萝卜/番茄种植 vs 店数')
for names, key, lab in ((('FARMERS_MARKET', 'SMOOTHIE_SHOP'), 'CARROT', '农贸/冰沙→萝卜 d20-29'), (('PIZZA_SHOP', 'FARMERS_MARKET'), 'TOMATO', '披萨/农贸→番茄 d10-29')):
    parts = []
    for n in range(0, 5):
        g = [r for r in rows if top(r) and min(shopn(r, names), 4) == n]
        if len(g) >= 15:
            idx = [2] if key == 'CARROT' else [1, 2]
            parts.append('店%d: %.1f (n=%d)' % (n, S.mean(sum((r['pdec'].get(key) or [0, 0, 0])[i] for i in idx) for r in g), len(g)))
    print('   %s: %s' % (lab, ' | '.join(parts)))
# 同店序类(前两家店)里 3000+ 家族 vs 血统的钱
print('== 前两店类 × 家族 钱(均值, n≥8)')
cls = collections.defaultdict(lambda: {'top': [], 'lin': []})
for r in rows:
    sh = r.get('shops') or []
    if len(sh) < 2 or not r['bank']: continue
    k = '|'.join(sorted(sh[:2]))
    if top(r): cls[k]['top'].append(r['bank'])
    elif r['k6'] == OURK6: cls[k]['lin'].append(r['bank'])
out = []
for k, v in cls.items():
    if len(v['top']) >= 8 and len(v['lin']) >= 8: out.append((k, S.mean(v['top']), len(v['top']), S.mean(v['lin']), len(v['lin'])))
for k, a, na, b, nb in sorted(out, key=lambda x: -(x[1] - x[3]))[:12]: print('   %-32s 3000+ %6.0f (n=%d) | 血统 %6.0f (n=%d) | 差 %+6.0f' % (k, a, na, b, nb, a - b))
if out: print('   平均差(3000+ − 血统, 类均) %+.0f over %d 类' % (S.mean(x[1] - x[3] for x in out), len(out)))
