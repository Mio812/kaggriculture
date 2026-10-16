# -*- coding: utf-8 -*-
# 意识②(0914)数据集:从 10,576 条精英录带(动作)在 kagsim 里对 PASS 重放(强制原局店序), 每 3 天取一次快照:
#   特征 = 天数, 店序前缀(独热计数), 农场作物格数/畜数/单位数/钱/仓存, 到此为止累计卖出(按品);目标 = 之后每 3 天窗口的卖出(按品)。
#   用于训练「看到对手农场 → 它后面的供给流」的预测器(替代单条库录带做 rollout 的对手模型)。输出 index/supply_dataset_0914.json(列表)。
import os, sys, json, glob, time, collections
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); import kagsim
ITEMS = ['WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER']
SHOPS = ['BAKERY', 'BRUNCH_SPOT', 'FARMERS_MARKET', 'ICE_CREAM_SHOP', 'PET_CAFE', 'PIZZA_SHOP', 'SMOOTHIE_SHOP', 'YARN_STORE']
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
N = int(os.environ.get('N', '100000')); SNAP = list(range(144, 720, 72))   # d6, d9, ..., d27


def farm_feats(o, s):
    f = o['farms'][s]; c = collections.Counter(); a = collections.Counter(); empty = 0
    for row in f['tiles']:
        for x in row:
            if x is None: empty += 1
            elif isinstance(x, dict):
                if x.get('crop'): c[x['crop']] += 1
                elif x.get('animal'): a[x['animal']] += 1
    return {'crop_' + k: c.get(k, 0) for k in ITEMS[:5]} | {'anim_' + k: a.get(k, 0) for k in ('GOOSE', 'COW', 'SHEEP')} | {'empty': empty, 'quads': len(f.get('unlocked_quadrants') or []), 'units': 1 + len(f.get('hands') or []), 'money': f['money']}


rows = []; t0 = time.time(); n = 0
for fn in sorted(glob.glob('/mnt/d/kaggle/data/analysis/tapes_all/*.json'))[:N]:
    try: P = json.load(open(fn))
    except Exception: continue
    T = P.get('tape') or []
    if len(T) < 719: continue
    shops = [(x[1] if isinstance(x, (list, tuple)) else x) for x in (P.get('shops') or [])]
    if len(shops) < 8: continue
    kagsim.set_shop_schedule(shops); g = kagsim.Game(int(P['seed']))
    snaps = {}
    for t in range(719):
        if t in SNAP:
            o = g.observe(0); tel = g.telemetry(0); sold = dict(tel['sold_by_item'])
            snaps[t] = (farm_feats(o, 0), sold, dict(o['private']['shed']), tel['total_spend'], tel['sell_revenue'])
        g.step(T[t], PASS)
    tel = g.telemetry(0); final = dict(tel['sold_by_item']); bank = g.observe(0)['farms'][0]['money']; spend_end = tel['total_spend']; rev_end = tel['sell_revenue']
    for t in SNAP:
        ff, sold, shed, sp0, rv0 = snaps[t]; day = t // 24
        fut = {}
        for t2 in SNAP:
            if t2 > t: fut['w%d' % (t2 // 24)] = {it: snaps[t2][1].get(it, 0) - sold.get(it, 0) for it in ITEMS}
        fut['end'] = {it: final.get(it, 0) - sold.get(it, 0) for it in ITEMS}
        rows.append({'key': os.path.basename(fn)[:-5], 'score': P.get('min_score'), 'day': day, 'shops': shops[:max(1, day // 3)], 'feat': ff, 'sold_sofar': {it: sold.get(it, 0) for it in ITEMS}, 'shed': {it: shed.get(it, 0) for it in ITEMS}, 'future': fut, 'bank': bank, 'spend_sofar': sp0, 'rev_sofar': rv0, 'spend_future': spend_end - sp0, 'rev_future': rev_end - rv0})
    n += 1
    if n % 500 == 0: print(n, '%.0fs' % (time.time() - t0), flush=True)
kagsim.set_shop_schedule([])
json.dump(rows, open('/mnt/d/kaggle/data/index/supply_dataset_0914.json', 'w'))
print('tapes %d rows %d [%.0fs]' % (n, len(rows), time.time() - t0))
