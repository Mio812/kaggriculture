# 共享市场解剖: 同一局里 两席 逐日 钱/畜/莓/雇 + 各品卖出件数与按下单时价估的收入 + 每日 h0 共享价格
# 用法: python market_autopsy.py me.py opp.py seed
import sys
from collections import Counter, defaultdict
from kaggle_environments import make

me, opp = sys.argv[1], sys.argv[2]
seed = int(sys.argv[3]) if len(sys.argv) > 3 else 1400000
env = make('kaggriculture', configuration={'seed': seed})
env.run([me, opp])
n = len(env.steps)
names = [me, opp]
P = ('STRAWBERRY', 'MILK', 'WOOL', 'EGG', 'MELON', 'FERTILIZER', 'WHEAT', 'CARROT', 'TOMATO')
sold = [defaultdict(Counter) for _ in range(2)]   # seat -> day -> item -> units
rev = [defaultdict(Counter) for _ in range(2)]
bought = [defaultdict(Counter) for _ in range(2)]
hires = [Counter() for _ in range(2)]
state = [dict() for _ in range(2)]
price_h0 = {}
for si in range(1, n):
    prev = env.steps[si - 1][0]['observation']
    d = prev['day']; h = prev['hour']
    prices = (prev.get('market') or {}).get('prices') or {}
    if h == 0: price_h0[d] = {k: prices.get(k, 0) for k in P}
    for seat in range(2):
        a = env.steps[si][seat].get('action') or {}
        for o in a.get('market') or []:
            if not o: continue
            if o[0] == 'SELL' and len(o) > 2:
                q = int(o[2]); sold[seat][d][o[1]] += q; rev[seat][d][o[1]] += q * float(prices.get(o[1], 0))
            elif o[0] in ('BUY_SEED', 'BUY_PRODUCT', 'BUY_ANIMAL') and len(o) > 2:
                bought[seat][d][o[1]] += int(o[2])
            elif o[0] == 'HIRE': hires[seat][d] += 1
    if prev['hour'] == 23:
        for seat in range(2):
            f = prev['farms'][seat]
            anim = straw = 0
            for row in f['tiles']:
                for t in row:
                    if isinstance(t, dict):
                        if t.get('animal'): anim += 1
                        elif t.get('crop') == 'STRAWBERRY': straw += 1
            state[seat][d] = (f['money'], anim, straw, len(f['hands']))
print('== seed %d  %s(seat0) vs %s(seat1)  final %s ==' % (seed, me, opp, [s['reward'] for s in env.state]))
print('注: 收入 = 件数 × 下单时市价(大单略高估); 卖出件数来自订单(钱不够/仓空的未成交也计入)')
for seat in range(2):
    print('\n--- seat%d %s ---' % (seat, names[seat]))
    print('day    钱  畜 莓 工 | ' + ' '.join('%10s' % k[:6] for k in P) + ' | 日收入')
    tot = Counter(); totrev = 0.0
    for d in range(30):
        s = state[seat].get(d, (0, 0, 0, 0))
        cells = []
        for k in P:
            q = sold[seat][d].get(k, 0); r = rev[seat][d].get(k, 0.0)
            cells.append('%4d/%5.0f' % (q, r) if q else '          ')
            tot[k] += q; totrev += r
        print('%3d %6.0f %3d %2d %2d | %s | %6.0f' % (d, s[0], s[1], s[2], s[3], ' '.join(cells), sum(rev[seat][d].values())))
    print('合计件数: ' + ' '.join('%s:%d' % (k[:5], tot[k]) for k in P if tot[k]) + '  估计总收入 $%.0f' % totrev)
print('\n--- 共享市场 h0 价格 (莓/奶/毛/蛋/瓜/肥) ---')
for d in range(0, 30, 2):
    p = price_h0.get(d, {})
    print('d%2d ' % d + ' '.join('%s:%3.0f' % (k[:3], p.get(k, 0)) for k in P[:6]))
