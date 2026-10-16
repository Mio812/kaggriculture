# -*- coding: utf-8 -*-
# 0926: 我方 BUY_PRODUCT 被拒那一步的完整市场单 + 步前/步后 仓存(总数与麦)+ 当日畜数与当日喂食, 判断是否「买被仓容卡住 → 配对卖单卖掉了自家饲料麦」
import sys, os, json, glob
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/engine/kagsim_tel2'); import kagsim
D = sys.argv[1]; MAXG = int(sys.argv[2]) if len(sys.argv) > 2 else 6
shown = 0; net = {'buy_ok': 0, 'sold_extra': 0, 'events': 0}
for f in sorted(glob.glob(os.path.join(D, 'knife_*.json'))):
    r = json.load(open(f)); A = r['acts']; acts = [A['0'], A['1']] if isinstance(A, dict) else A; me = r['me']
    kagsim.set_shop_schedule(r['shops']); g = kagsim.Game(r['seed']); prev = g.telemetry(me)
    for t in range(719):
        o = g.observe(me); shed0 = dict(o['private']['shed']); tot0 = sum(shed0.values())
        mk = [x for x in (acts[me][t].get('market') or []) if x]
        g.step(acts[0][t], acts[1][t])
        cur = g.telemetry(me)
        if cur['refused_buy_product'] > prev['refused_buy_product']:
            o2 = g.observe(me); shed1 = dict(o2['private']['shed']); tot1 = sum(shed1.values())
            bought = sum(int(x[2]) for x in mk if x[0] == 'BUY_PRODUCT' and x[1] == 'WHEAT'); sold_units = cur['sold_by_item']['WHEAT'] - prev['sold_by_item']['WHEAT']
            ref = cur['refused_buy_product'] - prev['refused_buy_product']
            net['events'] += 1; net['buy_ok'] += bought - ref; net['sold_extra'] += max(0, sold_units - (bought - ref))
            if shown < 14:
                animals = sum(1 for row in o2['farms'][me]['tiles'] for c in row if isinstance(c, dict) and c.get('animal'))
                print('%s d%d h%d | 单: %s | 仓 %d→%d, 麦 %d→%d | 买麦下单 %d 被拒 %d | 本步卖麦成交 %d | 畜 %d' % (
                    os.path.basename(f)[6:14], t // 24, t % 24, mk[:6], tot0, tot1, shed0.get('WHEAT', 0), shed1.get('WHEAT', 0), bought, ref, sold_units, animals))
                shown += 1
        prev = cur
    kagsim.set_shop_schedule([])
    MAXG -= 1
    if MAXG <= 0: break
print('汇总: 被拒事件 %d | 这些步里 实际买到麦 %d 件 | 卖出超过买到的部分(= 卖掉自家存麦)%d 件' % (net['events'], net['buy_ok'], net['sold_extra']))
