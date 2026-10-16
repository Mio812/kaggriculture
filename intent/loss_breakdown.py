# -*- coding: utf-8 -*-
# 负局拆分(0917):对每局回放, 报 ①双方步 0/1 市场单(开局类型:翻单 / 往返 Q / 最小 / 其他)②d1/d3/d6/d9/d12/d18/d24 双方钱与差 ③首次差额落后日
#   ④终局 per-item 成交差(kagsim 遥测)⑤对手血统猜测(步 0 单)。用法: python intent/loss_breakdown.py <replay.json>...  (ME=MioValentine)
import os, sys, json, collections
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); import kagsim
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}; ME = os.environ.get('ME', 'MioValentine')
ITEMS = ('WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER')
DAYS = (1, 3, 6, 9, 12, 15, 18, 21, 24, 27)


def opening_type(mk):
    mk = mk or []
    if mk == [['BUY_PRODUCT', 'WHEAT', 5], ['BUY_PRODUCT', 'WHEAT', 10], ['SELL', 'WHEAT', 60]]: return 'V43翻单'
    if len(mk) == 2 and mk[0][:2] == ['BUY_PRODUCT', 'WHEAT'] and mk[1][:2] == ['SELL', 'WHEAT'] and mk[0][2] == mk[1][2]: return '往返Q%d' % mk[0][2]
    if mk == [['BUY_PRODUCT', 'WHEAT', 5]]: return '最小买5'
    if not mk: return '空'
    return '其他:' + ' '.join('%s%s%s' % (o[0][:1], (o[1][:2] if len(o) > 1 else ''), (o[2] if len(o) > 2 else '')) for o in mk)


agg = collections.Counter(); rows = []
for rp in sys.argv[1:]:
    J = json.load(open(rp)); ST = J['steps']; seed = int(J['info']['seed']); names = J['info'].get('TeamNames') or ['?', '?']
    my = 1 if ME in str(names[1]) else 0; op = 1 - my
    acts = lambda s: [((ST[t + 1][s].get('action') if t + 1 < len(ST) else None) or PASS) for t in range(719)]
    A = [acts(0), acts(1)]
    g = kagsim.Game(seed); curve = {}
    for t in range(719):
        g.step(A[0][t], A[1][t])
        if t % 24 == 23 and (t // 24 + 1) in DAYS:
            f = g.observe(0)['farms']; curve[t // 24 + 1] = (f[my]['money'], f[op]['money'])
    f = g.observe(0)['farms']; tel = [g.telemetry(0), g.telemetry(1)]
    margin = f[my]['money'] - f[op]['money']
    first_behind = next((d for d in DAYS if d in curve and curve[d][0] < curve[d][1]), None)
    fill = {it: int(tel[my]['sold_by_item'].get(it, 0)) - int(tel[op]['sold_by_item'].get(it, 0)) for it in ITEMS}
    rev = tel[my]['sell_revenue'] - tel[op]['sell_revenue']; spend = tel[my]['total_spend'] - tel[op]['total_spend']
    o_my = opening_type(A[my][0].get('market')); o_op = opening_type(A[op][0].get('market'))
    agg[o_op] += 1
    print('== %s 我=席 %d vs %s(%s) 差额 %+.0f | 开局 我 %s / 他 %s | 首次落后 d%s' % (os.path.basename(rp), my, names[op][:14], 'seat%d' % op, margin, o_my, o_op, first_behind))
    print('   钱差(我−他) ' + '  '.join('d%d %+.0f' % (d, curve[d][0] - curve[d][1]) for d in DAYS if d in curve))
    print('   终局成交差 ' + '  '.join('%s %+d' % (it[:4], fill[it]) for it in ITEMS if fill[it]) + ' | 收入差 %+.0f 支出差 %+.0f' % (rev, spend))
print('对手开局类型统计: %s' % dict(agg))
