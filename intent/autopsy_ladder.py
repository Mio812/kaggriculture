# -*- coding: utf-8 -*-
# 解剖 USER 指定的天梯局 106613661 (Sakthei vs MioValentine)。
# 用与 atl132 相同的一套: 逐日钱/价格/库存 + 双方卖出结构, 判断「被压制」是真的还是产能差。
import json, sys, collections
F = sys.argv[1] if len(sys.argv) > 1 else '/mnt/d/download/106613661.json'
D = json.load(open(F))
ME_NAME = 'MioValentine'
names = D['info']['TeamNames']
me = names.index(ME_NAME); op = 1 - me
print('对局 %s   席位: 我方=%d(%s)  对手=%d(%s)' % (D['info']['EpisodeId'], me, names[me], op, names[op]))
print('rewards =', D['rewards'], '  statuses =', D['statuses'])
steps = D['steps']
ITEMS = ['WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER']

def obs_of(st, i):
    o = st[i].get('observation') or {}
    return o

# 每步: 双方 money / 市场价 / 库存 / 双方 market 动作
rows = []
sell_req = [collections.Counter(), collections.Counter()]
acts = [collections.Counter(), collections.Counter()]
for k, st in enumerate(steps):
    o = obs_of(st, 0)
    farms = o.get('farms') or []
    mk = o.get('market') or {}
    if len(farms) < 2: continue
    for i in (0, 1):
        a = st[i].get('action')
        if isinstance(a, dict):
            for opn in [a.get('farmer')] + list(a.get('hands') or []):
                if opn: acts[i][opn[0]] += 1
            for mo in (a.get('market') or []):
                if mo and mo[0] == 'SELL' and len(mo) > 2 and isinstance(mo[1], str):
                    sell_req[i][mo[1]] += 1        # 只数「下过几次单」, 不数件数(全卖哨兵不可信)
                elif mo and mo[0] in ('HIRE', 'BUY_LAND', 'BUY_PRODUCT', 'BUY_ANIMAL', 'BUY_SEED'):
                    acts[i]['MKT_' + mo[0]] += 1
    if k % 24 == 23:
        rows.append((k // 24, farms[me].get('money'), farms[op].get('money'),
                     dict((mk.get('prices') or {})), dict((mk.get('inventory') or {}))))
print()
print('=' * 104)
print('%3s | %10s %10s %10s | %s' % ('日', '我方钱', '对手钱', '钱差', '价格 (麦/萝/番/莓/瓜/蛋/奶/毛)'))
print('=' * 104)
for d, m, o2, px, inv in rows:
    print('%3d | %10.0f %10.0f %+10.0f | %s' % (d, m, o2, m - o2,
          ' '.join('%4d' % (px.get(i) or 0) for i in ITEMS[:8])))
print()
print('=' * 104)
print('库存(I0=10000;低于 10000 = 稀缺高价, 高于 = 被砸)')
print('=' * 104)
print('%3s | %s' % ('日', ' '.join('%6s' % i[:6] for i in ITEMS[:8])))
for d, m, o2, px, inv in rows:
    print('%3d | %s' % (d, ' '.join('%+6d' % ((inv.get(i) or 10000) - 10000) for i in ITEMS[:8])))
print()
print('=' * 104)
print('双方动作画像(全局计数)')
print('=' * 104)
print('%-22s %12s %12s' % ('动作', names[me][:12], names[op][:12]))
for k2 in sorted(set(acts[me]) | set(acts[op]), key=lambda x: -(acts[me].get(x, 0) + acts[op].get(x, 0))):
    print('%-22s %12d %12d' % (k2, acts[me].get(k2, 0), acts[op].get(k2, 0)))
print()
print('%-22s %12s %12s' % ('SELL 下单次数', names[me][:12], names[op][:12]))
for k2 in sorted(set(sell_req[me]) | set(sell_req[op]), key=lambda x: -(sell_req[me].get(x, 0) + sell_req[op].get(x, 0))):
    print('%-22s %12d %12d' % (k2, sell_req[me].get(k2, 0), sell_req[op].get(k2, 0)))
