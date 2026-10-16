# 按单位分账的走路税: 某天每个单位 移动数 / 各类动作数 / 首个动作位置→末位置, 判断谁在走、为什么走
# 用法: python walk_by_unit.py vN9i.py 300001 day [opp=pass]
import sys
from collections import Counter
from kaggle_environments import make

path = sys.argv[1]; seed = int(sys.argv[2]); day = int(sys.argv[3])
opp = sys.argv[4] if len(sys.argv) > 4 else 'pass'
env = make('kaggriculture', configuration={'seed': seed})
env.run([path, opp])
MOVES = {'NORTH', 'SOUTH', 'EAST', 'WEST'}
per = {}
paths = {}
for h in range(24):
    si = day * 24 + h
    if si + 1 >= len(env.steps): break
    ob = env.steps[si][0]['observation']; me = ob['farms'][0]
    a = env.steps[si + 1][0].get('action') or {}
    units = [tuple(me['farmer'])] + [tuple(x) for x in me['hands']]
    ops = [a.get('farmer')] + list(a.get('hands') or [])
    for i, u in enumerate(units):
        o = ops[i] if i < len(ops) and ops[i] else ['PASS']
        c = per.setdefault(i, Counter())
        c['MOVE' if o[0] in MOVES else o[0]] += 1
        paths.setdefault(i, []).append(u)
print('== %s seed%d day%d vs %s final %.0f ==' % (path, seed, day, opp, env.state[0]['reward'] or 0))
print('unit  MOVE WATER HARV PLANT FERTZ FEED CARE COLF PICK DROP DIG PASS | 位置轨迹(每2小时)')
tot = Counter()
for i in sorted(per):
    c = per[i]; tot.update(c)
    tr = ' '.join('%d,%d' % p for p in paths[i][::2])
    print('%4d  %4d %5d %4d %5d %5d %4d %4d %4d %4d %4d %3d %4d | %s' % (
        i, c['MOVE'], c['WATER'], c['HARVEST'], c['PLANT'], c['FERTILIZE'], c['FEED'], c['CARE'],
        c['COLLECT_FERTILIZER'], c['PICKUP'], c['DROP'], c['DIG'], c['PASS'], tr))
print('合计 MOVE %d  WATER %d  HARVEST %d  PASS %d' % (tot['MOVE'], tot['WATER'], tot['HARVEST'], tot['PASS']))
# 地图: P=牧场/棚 S=莓 M=瓜 W=麦 .=空 #=锁
ob = env.steps[day * 24 + 12][0]['observation']; me = ob['farms'][0]
print('地图 d%d h12 (行=y):' % day)
for y in range(10):
    row = ''
    for x in range(10):
        t = me['tiles'][y][x]
        if t is None: ch = '.'
        elif t == 'LOCKED': ch = '#'
        elif isinstance(t, dict):
            k = t.get('kind')
            ch = {'PASTURE': 'P', 'COOP': 'G', 'WEED': 'w'}.get(k, {'STRAWBERRY': 'S', 'MELON': 'M', 'WHEAT': 'W'}.get(t.get('crop'), '?'))
        else: ch = '#'
        row += ch
    print('  ' + row)
