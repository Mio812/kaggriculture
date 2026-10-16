# 零输入基线: 双方全程 PASS、不卖不买 => 市场库存的变化【就是纯排水】, 零推导。
# 用它给出引擎的真实物理常数, 取代我三个死掉的推导版本。
#
# USER 指定要查的三件事:
#   ① 消耗节拍: 库存到底在哪些 step/hour 递减? 有没有被我漏掉的 warm-up?
#   ② 店实例数: 草莓 35% 的偏差强烈暗示吃草莓的店实例数 > 理论期望 1 个。逐日记录 unlocked_shops。
#   ③ I0 初始化: d0 任何人动手之前的确切起始库存。
import os, sys, json, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/infra')
import runlib as RL
RL.pin_blas(1)
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/feat')
import numpy as np
import kagsim
import engine_feat as EF

ITEMS = list(EF.ENG_ITEMS)
PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
SEEDS = [2500001, 2500002, 2500003, 2500005, 2500008, 2500013, 2500021, 2500034]
SHOPS = {
    'BAKERY': ['EGG', 'WHEAT'], 'PIZZA_SHOP': ['MILK', 'TOMATO', 'WHEAT'],
    'BRUNCH_SPOT': ['EGG', 'WHEAT', 'STRAWBERRY'], 'YARN_STORE': ['WOOL'],
    'ICE_CREAM_SHOP': ['STRAWBERRY', 'MILK', 'WHEAT'], 'PET_CAFE': ['CARROT'],
    'SMOOTHIE_SHOP': ['STRAWBERRY', 'MILK'],
    'FARMERS_MARKET': ['WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY'],
}

season = collections.defaultdict(list)
shop_hist = []
tick_hours = collections.Counter()
first_unlock = []
inst_count = collections.defaultdict(list)

for si, sd in enumerate(SEEDS):
    g = kagsim.Game(sd)
    prev = None
    day_shop = {}
    o = g.observe(0)
    if si == 0:
        print('=== ③ I0 初始化(d0 h0, 任何人动手之前) ===')
        print('   ', {k: o['market']['inventory'][k] for k in ITEMS})
        print('    engine_feat 假设的 I0 = %d  %s'
              % (EF._I0, 'OK' if all(o['market']['inventory'][k] == EF._I0 for k in ITEMS) else '⛔ 不符'))
        print('    d0 已开店:', o['town']['unlocked_shops'])
    for step in range(719):
        o = g.observe(0)
        inv = dict(o['market']['inventory'])
        if prev is not None:
            for it in ITEMS:
                d = prev[it] - inv[it]
                if d:
                    tick_hours[(o['hour'], it)] += d
        prev = inv
        if o['hour'] == 23:
            day_shop[o['day']] = list(o['town']['unlocked_shops'])
        g.step(PASS, PASS)
    fin = g.observe(0)['market']['inventory']
    for it in ITEMS:
        season[it].append(EF._I0 - fin[it])
    shop_hist.append(day_shop)
    for d, sl in day_shop.items():
        inst_count[d].append(len(sl))
    fu = min([d for d, sl in day_shop.items() if sl], default=None)
    first_unlock.append(fu)

print()
print('=== ① 消耗节拍(哪些 hour 发生递减, 8 局合计) ===')
hh = collections.Counter()
for (h, it), n in tick_hours.items():
    hh[h] += n
print('   按小时: %s' % dict(sorted(hh.items())))
print('   => 应为 每 4 步一次(h0/4/8/12/16/20)+ 城中心 h0;实测 hour 集合 = %s' % sorted(hh))

print()
print('=== ② 店实例数与构成 ===')
print('   首次开店日: %s' % first_unlock)
print('   %-6s %10s   %s' % ('day', '实例数(均)', '示例(seed0)'))
for d in (0, 3, 6, 12, 18, 24, 29):
    if d in inst_count:
        print('   %-6d %10.1f   %s' % (d, np.mean(inst_count[d]), shop_hist[0].get(d, [])))
# 吃草莓的实例数
straw_inst = []
for dh in shop_hist:
    sl = dh.get(29, [])
    straw_inst.append(sum(1 for s in sl if 'STRAWBERRY' in SHOPS.get(s, [])))
print('   d29 吃草莓的店实例数: %s  (均 %.2f;理论期望 = 8 x 4/8 = 4.0)'
      % (straw_inst, np.mean(straw_inst)))

print()
print('=== ⭐ 全季纯排水(零输入实测 vs 我的推导) ===')
THEORY = {'WHEAT': 525, 'CARROT': 327, 'TOMATO': 228, 'STRAWBERRY': 426, 'MELON': 30,
          'EGG': 228, 'MILK': 327, 'WOOL': 228, 'FERTILIZER': 0}
print('%-12s %10s %8s %10s %8s' % ('产品', '实测均', '跨局SD', '我的推导', '偏差'))
for it in ITEMS:
    v = np.array(season[it], dtype=float)
    t = THEORY[it]
    print('%-12s %10.1f %8.1f %10d %7.0f%%'
          % (it, v.mean(), v.std(), t, 100 * (t - v.mean()) / max(1e-9, v.mean())))
json.dump({k: [float(x) for x in v] for k, v in season.items()},
          open('/mnt/d/kaggle/data/intent/drain_truth.json', 'w'))
print('-> /mnt/d/kaggle/data/intent/drain_truth.json')
