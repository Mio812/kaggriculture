# 实际成交台账(按品): python sales_ledger.py A.py B.py seed
# 引擎: SELL 只从仓出货, 单位动作(DROP 入仓/BUY_PRODUCT 入仓)先于市场结算 [kaggriculture.py L316/L652]
# ⇒ 每步每席 sold[item] = 仓前 + 本步 DROP 入仓 + 本步买入 − 仓后(夜间入仓那一步另算). 以 telemetry sold_units 校验.
import sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grand_arena as GA, kagsim
A, B, seed = sys.argv[1], sys.argv[2], int(sys.argv[3])
a = GA.load_agent(os.path.join(GA.DEV, A), 'a'); b = GA.load_agent(os.path.join(GA.DEV, B), 'b')
g = kagsim.Game(seed)
ITEMS = ['STRAWBERRY', 'MILK', 'WOOL', 'EGG', 'MELON', 'FERTILIZER', 'WHEAT', 'CARROT', 'TOMATO']
sold = {0: collections.Counter(), 1: collections.Counter()}
rev = {0: collections.Counter(), 1: collections.Counter()}
byday = {0: collections.defaultdict(collections.Counter), 1: collections.defaultdict(collections.Counter)}
def units_dropping(act, o, seat, night=False):
    # 返回 (入仓量 add, 出仓量 take): DROP 把该单位背包全放入仓; PICKUP 从仓取; 夜里(h23 步)所有背包自动入仓
    invs = o['private']['inventories']
    acts = [act.get('farmer')] + list(act.get('hands', []))
    add = collections.Counter(); take = collections.Counter()
    for ui, ac in enumerate(acts):
        if ui >= len(invs): continue
        if night or (ac and ac[0] == 'DROP'):
            for k, v in invs[ui].items(): add[k] += v
        if ac and ac[0] == 'PICKUP' and len(ac) >= 3:
            take[ac[1]] += int(ac[2])
    return add, take
for si in range(720):
    o0, o1 = g.observe(0), g.observe(1)
    A0 = a.agent(o0); B1 = b.agent(o1)
    before = {}; adds = {}; takes = {}; buys = {}; px = {}
    for seat, o, act in ((0, o0, A0), (1, o1, B1)):
        before[seat] = dict(o['private']['shed']); adds[seat], takes[seat] = units_dropping(act, o, seat, night=(si % 24 == 23))
        bq = collections.Counter()
        for m in act.get('market', []):
            if m and m[0] == 'BUY_PRODUCT': bq[m[1]] += m[2]
        buys[seat] = bq; px[seat] = dict(o['market']['prices'])
    g.step(A0, B1)
    n0, n1 = g.observe(0), g.observe(1)
    for seat, n in ((0, n0), (1, n1)):
        after = n['private']['shed']
        for it in ITEMS:
            # 取货(PICKUP)也会让仓减少, 夜里所有背包入仓(溢出丢弃的部分算不出, 会略高估当步成交)
            s = before[seat].get(it, 0) + adds[seat].get(it, 0) + buys[seat].get(it, 0) - takes[seat].get(it, 0) - after.get(it, 0)
            if s > 0:
                sold[seat][it] += s; rev[seat][it] += s * float(px[seat].get(it, 0)); byday[seat][si // 24][it] += s
for seat, name in ((0, A), (1, B)):
    t = g.telemetry(seat)
    tot = sum(sold[seat].values())
    print('== %s 席 %d: 差分成交 %d 件 (telemetry sold_units %d, sell_revenue $%.0f, discarded %d, sell_dead %d, spend $%.0f, hire $%.0f) 终钱 %d' % (
        name, seat, tot, t['sold_units'], t['sell_revenue'], t['shed_discarded_units'], t['sell_dead_units'], t['total_spend'], t['hire_paid'], g.observe(seat)['farms'][seat]['money']))
    print('   ' + '  '.join('%s %d/$%.0f' % (it[:5], sold[seat][it], rev[seat][it]) for it in ITEMS if sold[seat][it]))
    buckets = [(0, 9), (10, 13), (14, 17), (18, 21), (22, 25), (26, 29)]
    for lo, hi in buckets:
        c = collections.Counter()
        for d in range(lo, hi + 1): c.update(byday[seat][d])
        print('   d%02d-%02d: ' % (lo, hi) + ' '.join('%s%d' % (it[:2], c[it]) for it in ITEMS if c[it]))
