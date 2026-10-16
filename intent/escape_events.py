# -*- coding: utf-8 -*-
# 0925: 重放 knife 记录的双方动作, 在每天 h23 结算前找「今晚会逃」的畜(consecutive_unfed==1 且今天没喂), 记录 天/格/畜种/我方单位背包麦/仓麦/当天 FEED 次数
import sys, json, glob, os, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/engine/kagsim_tel2'); import kagsim
ev = []; games = 0
for d in sys.argv[1:]:
    for f in sorted(glob.glob(os.path.join(d, 'knife_*.json'))):
        r = json.load(open(f)); A = r['acts']; acts = [A['0'], A['1']]; me = r['me']; games += 1
        kagsim.set_shop_schedule(r['shops']); g = kagsim.Game(r['seed'])
        for t in range(719):
            if t % 24 == 23:
                for s in (0, 1):
                    o = g.observe(s); fm = o['farms'][s]
                    for y, row in enumerate(fm['tiles']):
                        for x, c in enumerate(row):
                            if isinstance(c, dict) and c.get('animal') and c.get('consecutive_unfed', 0) >= 1 and not c.get('fed_today'):
                                day = t // 24
                                feeds = sum(1 for a in acts[s][day * 24: t + 1] for w in [a.get('farmer') or []] + list(a.get('hands') or []) if w and w[0] == 'FEED')
                                bag_w = sum(inv.get('WHEAT', 0) for inv in o['private']['inventories']); shed_w = o['private']['shed'].get('WHEAT', 0)
                                ev.append({'dir': os.path.basename(d), 'margin': r['margin_me'], 'side': 'me' if s == me else 'op', 'day': day, 'xy': (x, y), 'animal': c['animal'],
                                           'placed': c.get('placed_day'), 'feeds_today': feeds, 'bag_wheat': bag_w, 'shed_wheat': shed_w, 'units': 1 + len(fm['hands'])})
            g.step(acts[0][t], acts[1][t])
        kagsim.set_shop_schedule([])
print('局数', games, '出逃事件', len(ev))
c = collections.Counter((e['side'], e['animal']) for e in ev); print('按方/畜:', dict(c))
me = [e for e in ev if e['side'] == 'me']
print('我方出逃 按天:', sorted(collections.Counter(e['day'] for e in me).items()))
print('我方出逃 刀锋负局占:', sum(1 for e in me if -3000 <= e['margin'] < 0), '/', len(me))
for e in me[:25]:
    print('  %s 钱差 %+6.0f d%-2d %-6s 格%s 放置 d%s | 当天我方 FEED %d 次 | 背包麦 %d 仓麦 %d | 单位 %d' % (e['dir'][-10:], e['margin'], e['day'], e['animal'], e['xy'], e['placed'], e['feeds_today'], e['bag_wheat'], e['shed_wheat'], e['units']))
