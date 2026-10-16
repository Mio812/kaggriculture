# -*- coding: utf-8 -*-
# 0926 细节审计: 我方 BUY_PRODUCT 被拒(对裸底盘每局多 24.6 件)逐步定位 —— 重放 knife 记录的双方动作(kagsim_tel2),
#   每步看我方 refused_buy_product 增量, 记:天/时、品类(本步我方 BUY_PRODUCT 单)、下单时现金、仓占用(shed 合计), 判原因(钱 / 仓满 / 两者)。
#   用法: python intent/refused_buys.py <knife_dir> [局数上限=40]
import sys, os, json, glob, collections, statistics as st
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/engine/kagsim_tel2'); import kagsim
D = sys.argv[1]; MAXG = int(sys.argv[2]) if len(sys.argv) > 2 else 40
ev = []; per_game = []
for f in sorted(glob.glob(os.path.join(D, 'knife_*.json')))[:MAXG]:
    r = json.load(open(f)); A = r['acts']; acts = [A['0'], A['1']] if isinstance(A, dict) else A; me = r['me']
    kagsim.set_shop_schedule(r['shops']); g = kagsim.Game(r['seed']); prev = g.telemetry(me)['refused_buy_product']; n_me = 0
    for t in range(719):
        o = g.observe(me); money = o['farms'][me]['money']; shed = o['private']['shed']; shed_tot = sum(v for k, v in shed.items())
        buys = [x for x in (acts[me][t].get('market') or []) if x and x[0] == 'BUY_PRODUCT']
        g.step(acts[0][t], acts[1][t])
        cur = g.telemetry(me)['refused_buy_product']
        if cur > prev:
            d = cur - prev; n_me += d
            items = collections.Counter(x[1] for x in buys)
            reason = 'shed' if shed_tot >= 99 else ('money' if money < 200 else '?')
            ev.append({'day': t // 24, 'hour': t % 24, 'units': d, 'items': dict(items), 'money': money, 'shed': shed_tot, 'reason': reason, 'won': r['margin_me'] > 0})
        prev = cur
    kagsim.set_shop_schedule([]); per_game.append((n_me, r['margin_me'] > 0))
print('局数 %d | 我方被拒 BUY_PRODUCT 件数/局 中位 %d, 均 %.1f | 胜局均 %.1f · 负局均 %.1f' % (
    len(per_game), st.median(x[0] for x in per_game), st.mean(x[0] for x in per_game),
    st.mean([x[0] for x in per_game if x[1]] or [0]), st.mean([x[0] for x in per_game if not x[1]] or [0])))
c_reason = collections.Counter(); c_item = collections.Counter(); c_day = collections.Counter()
for e in ev:
    c_reason[e['reason']] += e['units']
    for it in e['items']: c_item[it] += e['units']
    c_day[e['day'] // 3 * 3] += e['units']
print('原因(按件):', dict(c_reason), '| 品类:', dict(c_item))
print('按天(3 天一段):', sorted(c_day.items()))
print('样例:', [(e['day'], e['hour'], e['units'], e['items'], int(e['money']), e['shed'], e['reason']) for e in ev[:12]])
