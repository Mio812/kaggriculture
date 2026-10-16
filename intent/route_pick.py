# -*- coding: utf-8 -*-
# 最佳应对路线表(0914):对每种 d6 前两店组合 (s1, s2), 用精确市场模型评估 13 条路线的期望终局钱:
#   钱(r | 店, 对手) = solo_money(r) − solo 产品收入(r) + 模型产品收入(r | 已知店 + 未来店期望排水, 对手供给 = 旧表路线的带壳卖出流)。
#   输出 index/route_table_pick.json(新表)与对照表。用法: python intent/route_pick.py
import os, sys, json, itertools, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/intent')
import market_exact as MX
ROUTES_FILE = '/mnt/d/kaggle/data/index/routes_tetsutani.json'; STREAMS_FILE = '/mnt/d/kaggle/data/index/vt8_streams.json'
R = json.load(open(ROUTES_FILE)); TABLE = {tuple(k.split('|')): int(v) for k, v in R['table'].items()}
ST = json.load(open(STREAMS_FILE))['routes']
ITEMS = ('MILK', 'WOOL', 'STRAWBERRY', 'EGG', 'MELON', 'CARROT', 'TOMATO')
SHOPS = sorted(MX.SHOP_MASK)
T0 = 144; LAST = 718
SOLO_SHOPS = ['ICE_CREAM_SHOP', 'SMOOTHIE_SHOP']       # 流文件的单跑店序(seed 1000003)


def exp_drain(item, step, known):
    """已知店 + 未来店(d9 起每 3 天一家, 均匀先验)的期望排水。"""
    d = 0.0
    if step % 4 == 0:
        for s in known:
            if item in MX.SHOP_MASK[s]: d += MX.SHOP_MULT.get(s, 1)
        n_future = max(0, min(8, (step // 24) // 3) - len(known))           # 到该步已开店数 − 已知数
        avg = sum(MX.SHOP_MULT.get(s, 1) for s in SHOPS if item in MX.SHOP_MASK[s]) / 8.0
        d += n_future * avg
    if step % 24 == 0 and item != 'FERTILIZER': d += 1
    return d


def rev_stream(item, my, opp, drains, inv0):
    """逐单位精确结算(同步同序号交错), 库存按期望排水走(浮点)。"""
    I = float(inv0); r = 0.0
    for t in range(T0, LAST + 1):
        s = my.get(t, 0); o = opp.get(t, 0)
        me, op = s, o
        while me > 0 or op > 0:
            p = MX.price(item, I)
            if me > 0: r += p; me -= 1; I += (p > 1)
            if op > 0: op -= 1; I += (p > 1)
        I -= drains[t]
    return r


def streams(r, key):
    return {it: {int(t): q for t, q in ST[str(r)][key][it].items()} for it in ITEMS}


solo_rev = {}
for r in ST:
    my = streams(r, 'route_sold')
    solo_rev[int(r)] = sum(rev_stream(it, my[it], {}, {t: exp_drain(it, t, SOLO_SHOPS) for t in range(T0, LAST + 1)}, 10000 - 6) for it in ITEMS)
print('solo 产品收入(模型):', {r: int(v) for r, v in sorted(solo_rev.items())})
new_table = {}; report = []
for s1, s2 in itertools.product(SHOPS, SHOPS):
    known = [s1, s2]; old = TABLE.get((s1, s2), 0)
    opp = streams(old, 'opp')                                                # 对手 = 旧表路线 + lead2 壳
    drains = {it: {t: exp_drain(it, t, known) for t in range(T0, LAST + 1)} for it in ITEMS}
    scores = {}
    for r in range(len(ST)):
        my = streams(r, 'route_sold')
        rev = sum(rev_stream(it, my[it], opp[it], drains[it], 10000 - 6) for it in ITEMS)
        scores[r] = ST[str(r)]['solo_money'] - solo_rev[r] + rev
    # 对手视角:旧表路线对阵我方每条 r 的钱 ⇒ 差额目标(评分只认胜负)
    margin = {}
    for r in range(len(ST)):
        opp_rev = sum(rev_stream(it, streams(old, 'route_sold')[it], streams(r, 'opp')[it], drains[it], 10000 - 6) for it in ITEMS)
        margin[r] = scores[r] - (ST[str(old)]['solo_money'] - solo_rev[old] + opp_rev)
    best = max(margin, key=margin.get)
    new_table['%s|%s' % (s1, s2)] = best
    report.append((s1, s2, old, int(scores[old]), int(margin[old]), best, int(scores[best]), int(margin[best])))
json.dump({'table': new_table, 'method': 'exact market model, opp = old-table route with lead2 shell, future shops uniform', 'source': 'intent/route_pick.py 0914'}, open('/mnt/d/kaggle/data/index/route_table_pick.json', 'w'))
changed = [x for x in report if x[2] != x[5]]
print('64 组合中新表改选 %d 组' % len(changed))
print('%-16s %-16s 旧路线 旧钱 旧差额 → 新路线 新钱 新差额' % ('店1', '店2'))
for s1, s2, old, so, mo, best, sb, mb in report:
    print('%-16s %-16s %2d %7d %+7d → %2d %7d %+7d %s' % (s1, s2, old, so, mo, best, sb, mb, '*' if old != best else ''))
