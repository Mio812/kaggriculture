# -*- coding: utf-8 -*-
# 对手(带壳血统)与店序表路线的卖单时刻表逐品对照:step:qty 串;并按品汇总 总量/批次数/均批量/相对路线的步差分布。用法: ROUTES_FILE=.. python intent/sell_sched_diff.py <opp_pool_tape.json> <replay.json>
import os, sys, json, collections
R = json.load(open(os.environ['ROUTES_FILE'])); ROUTES = {int(k): v for k, v in R['routes'].items()}; TABLE = {tuple(k.split('|')): int(v) for k, v in R['table'].items()}
P = json.load(open(sys.argv[1])); T = P['tape']; os_ = int(P['seat'])
j = json.load(open(sys.argv[2])); ob = j['steps'][144][os_]['observation']
shops = tuple(list((ob.get('town') or {}).get('unlocked_shops') or [])[:2]); r = TABLE.get(shops, 0); RT = ROUTES[r]
print('店序', shops, '路线', r)
def sched(tape, lo, hi):
    d = collections.defaultdict(list)
    for t in range(lo, hi):
        for idx, m in enumerate(tape[t].get('market') or []):
            if m and len(m) > 2 and m[0] == 'SELL': d[m[1]].append((t, idx, int(m[2])))
    return d
A = sched(T, 144, 719); B = sched(RT, 144, 719)
for it in ('MILK', 'WOOL', 'STRAWBERRY', 'EGG', 'MELON', 'CARROT', 'TOMATO', 'WHEAT', 'FERTILIZER'):
    a = A.get(it, []); b = B.get(it, [])
    qa = sum(x[2] for x in a); qb = sum(x[2] for x in b)
    print('%-11s 对手 总量 %4d 批次 %3d 均批 %4.1f | 路线 总量 %4d 批次 %3d 均批 %4.1f' % (it, qa, len(a), qa / max(1, len(a)), qb, len(b), qb / max(1, len(b))))
    # 按天列 d16-d19 的明细
    for d in (16, 17, 18, 19):
        sa = ' '.join('%d:%d' % (t % 24, q) for t, i, q in a if t // 24 == d); sb = ' '.join('%d:%d' % (t % 24, q) for t, i, q in b if t // 24 == d)
        if sa or sb: print('    d%d 对手[h:qty] %-40s | 路线 %s' % (d, sa[:40], sb[:60]))
