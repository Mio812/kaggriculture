# -*- coding: utf-8 -*-
# 0926: 天梯全部对局(官方日包里的整局回放)按「d6 对手类型」分组的胜率 —— 回答「在役票输在哪一类对手」。
#   类型: self = d6 双方逐格相同且钱差 0(同底盘克隆, 锁不触发)· lock = 逐格相同且我方领先(镜像锁触发)· behind = 逐格相同但我方落后 · nonmirror = d6 农场不同
#   我方席位: 回放 TeamNames 含我方队名(Z-A / MioValentine), 且终局钱 = ListEpisodes 的 my_reward(队友 v70 同队名, 用钱区分)。
#   用法: python intent/ladder_type_winrate.py <rows.json> <daily_dir> [更多 rows.json:日包目录 ...]
import sys, os, json, collections
MY = {'Z-A', 'MioValentine'}
def cell(x):
    if x is None: return None
    if not isinstance(x, dict): return (str(x),)
    if x.get('kind') == 'WEED': return None
    return (x.get('kind'), x.get('crop') or x.get('animal') or x.get('building') or '', x.get('planted_day'), x.get('placed_day'), x.get('yield_units'),
            x.get('fertilized_until_day'), x.get('consecutive_unwatered'), x.get('max_lifespan_step'), x.get('consecutive_unfed'), x.get('pending_care_bonus'))
rows = json.load(open(sys.argv[1])); D = sys.argv[2]
res = []; missing = 0
for r in rows:
    fp = os.path.join(D, '%s.json' % r['ep'])
    if not os.path.exists(fp): missing += 1; continue
    try: J = json.load(open(fp))
    except Exception: missing += 1; continue
    names = J['info'].get('TeamNames') or []; ST = J['steps']
    fin = ST[-1][0]['observation']['farms']
    me = None
    for s in (0, 1):
        if names and names[s] in MY and abs(fin[s]['money'] - (r.get('my_reward') or -1)) < 0.5: me = s
    if me is None: missing += 1; continue
    op = 1 - me; o = ST[144][0]['observation']['farms']
    a = [[cell(x) for x in row] for row in o[me]['tiles']]; b = [[cell(x) for x in row] for row in o[op]['tiles']]
    nd = sum(1 for y in range(10) for x in range(10) if a[y][x] != b[y][x]); lead = o[me]['money'] - o[op]['money']
    typ = 'nonmirror' if nd > 0 else ('self' if abs(lead) < 0.5 else ('lock' if lead >= 1 else 'behind'))
    res.append((typ, float(r.get('opp_score') or 0), fin[me]['money'] > fin[op]['money'], fin[me]['money'] - fin[op]['money'], names[op], lead))
print('读到 %d 局(缺 %d)' % (len(res), missing))
bands = [(0, 2100), (2100, 2200), (2200, 2300), (2300, 2400), (2400, 9999)]
print('%-10s %s' % ('类型', ' '.join('%11s' % ('%d-%d' % (lo, hi if hi < 9999 else 0)) for lo, hi in bands)) + '       合计')
for typ in ('self', 'lock', 'behind', 'nonmirror'):
    cells = []; T = [x for x in res if x[0] == typ]
    for lo, hi in bands:
        G = [x for x in T if lo <= x[1] < hi]
        cells.append('%4d/%-4d' % (sum(x[2] for x in G), len(G)) if G else '     -   ')
    if T: print('%-10s %s   %d/%d (%.0f%%)' % (typ, ' '.join('%11s' % c for c in cells), sum(x[2] for x in T), len(T), 100 * sum(x[2] for x in T) / len(T)))
for typ in ('self', 'lock', 'behind', 'nonmirror'):
    T = [x for x in res if x[0] == typ and not x[2]]
    if T:
        m = sorted(x[3] for x in T)
        print('  %s 负局 %d: 差额中位 %+.0f, 在 $1k 内 %d | lead 值 %s' % (typ, len(T), m[len(m) // 2], sum(1 for v in m if v > -1000), sorted(collections.Counter(round(x[5]) for x in T).items())[:6]))
