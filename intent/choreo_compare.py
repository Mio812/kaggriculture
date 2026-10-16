# -*- coding: utf-8 -*-
# 派工形态对照(0915):路线录带 vs 编译器动作, 同用 kagsim 单机重放取每步单位位置, 统计每单位·日的
#   活动范围(访问格数 / 包围盒面积)、走路步数、方向反转次数、回仓格次数、同类动作连做长度、任务切换次数;并给出全局的走路/动作比。
# 用法: RID=0 python intent/choreo_compare.py   (编译器动作取 index/compiled_route<RID>.json)
import os, sys, json, collections, statistics
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); import kagsim
V = json.load(open('/mnt/d/kaggle/data/index/routes_tetsutani_v4.json')); ROUTES = {int(k): v for k, v in V['routes'].items()}
NOSW = set(V.get('noswitch') or []); END_STEP = int(V.get('endgame_step', 648)); END_ROUTE = int(V.get('endgame_route', 2))
RID = int(os.environ.get('RID', '0')); T = ROUTES[RID] if (RID in NOSW or RID >= 13) else ROUTES[RID][:END_STEP] + ROUTES[END_ROUTE][END_STEP:]
A = json.load(open('/mnt/d/kaggle/data/index/compiled_route%d.json' % RID))
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
CORE = {(4, 4), (5, 4), (4, 5), (5, 5)}
MOVES = {'NORTH', 'SOUTH', 'EAST', 'WEST'}


def replay(acts):
    g = kagsim.Game(1000003); days = collections.defaultdict(lambda: collections.defaultdict(list))   # day -> unit -> [(pos, op)]
    for t in range(719):
        o = g.observe(0); f = o['farms'][0]; pos = [tuple(f['farmer'])] + [tuple(h) for h in f['hands']]
        a = acts[t] if t < len(acts) else PASS; d = t // 24
        ops = [a.get('farmer') or ['PASS']] + list(a.get('hands') or [])
        for u in range(len(pos)):
            op = ops[u][0] if u < len(ops) and ops[u] else 'PASS'
            days[d][u].append((pos[u], op))
        g.step(a, PASS)
    return days, g.observe(0)['farms'][0]['money']


def stats(days):
    rows = []
    for d, units in days.items():
        for u, seq in units.items():
            tiles = set(p for p, _ in seq); xs = [p[0] for p in tiles]; ys = [p[1] for p in tiles]
            bbox = (max(xs) - min(xs) + 1) * (max(ys) - min(ys) + 1)
            moves = sum(1 for _, op in seq if op in MOVES)
            rev = 0; last = None
            for _, op in seq:
                if op in MOVES:
                    if last and {last, op} in ({'NORTH', 'SOUTH'}, {'EAST', 'WEST'}): rev += 1
                    last = op
            core = sum(1 for i, (p, op) in enumerate(seq) if p in CORE and (i == 0 or seq[i - 1][0] not in CORE))
            work = [op for _, op in seq if op not in MOVES and op != 'PASS']
            chains = []; cur = 1
            for i in range(1, len(work)):
                if work[i] == work[i - 1]: cur += 1
                else: chains.append(cur); cur = 1
            chains.append(cur)
            passes = sum(1 for _, op in seq if op == 'PASS')
            rows.append(dict(day=d, unit=u, tiles=len(tiles), bbox=bbox, moves=moves, rev=rev, core=core, work=len(work), chain=statistics.mean(chains) if chains else 0, passes=passes))
    return rows


def summarize(name, rows, money):
    late = [r for r in rows if r['day'] >= 10]
    f = lambda k, rs: statistics.mean(r[k] for r in rs)
    print('%s 单机 %.0f | 单位·日 %d(d10+ %d)' % (name, money, len(rows), len(late)))
    print('   d10+ 每单位·日均值: 访问格 %.1f 包围盒 %.1f 走 %.1f 反转 %.1f 回仓 %.2f 有效动作 %.1f 连做长度 %.2f PASS %.1f' % tuple(f(k, late) for k in ('tiles', 'bbox', 'moves', 'rev', 'core', 'work', 'chain', 'passes')))
    farmer = [r for r in late if r['unit'] == 0]; hands = [r for r in late if r['unit'] > 0]
    print('   d10+ 农夫: 走 %.1f 回仓 %.2f 有效 %.1f | 雇工: 走 %.1f 回仓 %.2f 有效 %.1f 包围盒 %.1f' % (f('moves', farmer), f('core', farmer), f('work', farmer), f('moves', hands), f('core', hands), f('work', hands), f('bbox', hands)))
    return late


dr, mr = replay(T); rr = stats(dr); lr = summarize('路线 %d' % RID, rr, mr)
da, ma = replay(A); ra = stats(da); la = summarize('编译器   ', ra, ma)
# 分布对照:包围盒 / 走路 的分位数
import math
def q(rs, k, p): v = sorted(r[k] for r in rs); return v[min(len(v) - 1, int(p * len(v)))]
for k in ('bbox', 'moves', 'core', 'chain'):
    print('  %-6s 分位 25/50/75/90: 路线 %s | 编译器 %s' % (k, [q(lr, k, p) for p in (.25, .5, .75, .9)], [q(la, k, p) for p in (.25, .5, .75, .9)]))
# 路线单位一天的样例走位(d15, 三个雇工)
print('路线 d15 走位样例:')
for u in (1, 2, 3):
    seq = dr[15][u]; print('  u%d ' % u + ' '.join('%d,%d:%s' % (p[0], p[1], op[:3]) for p, op in seq[:24]))
print('编译器 d15 走位样例:')
for u in (1, 2, 3):
    seq = da[15][u]; print('  u%d ' % u + ' '.join('%d,%d:%s' % (p[0], p[1], op[:3]) for p, op in seq[:24]))
# 走路归因: 每段连续移动记到它之后的第一个非移动动作(为了做哪类活而走), 路线 vs 编译器(d10+)
def attrib(days):
    c = collections.Counter(); n = collections.Counter()
    for d, units in days.items():
        if d < 10: continue
        for u, seq in units.items():
            run = 0
            for p, op in seq:
                if op in MOVES: run += 1
                elif op == 'PASS': run = 0
                else: c[op] += run; n[op] += 1; run = 0
    return c, n
cr_, nr_ = attrib(dr); ca_, na_ = attrib(da)
print('d10+ 走路归因(步/次): ' + ' | '.join('%s 路线 %d步/%d次(%.1f) 编译器 %d步/%d次(%.1f)' % (k[:6], cr_[k], nr_[k], cr_[k] / max(1, nr_[k]), ca_[k], na_[k], ca_[k] / max(1, na_[k])) for k in ('WATER', 'HARVEST', 'PLANT', 'FEED', 'CARE', 'COLLECT_FERTILIZER', 'FERTILIZE', 'PICKUP', 'DROP', 'PLACE')))
