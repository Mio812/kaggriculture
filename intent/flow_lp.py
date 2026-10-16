# 流量 LP: 把 _town_consume 的排水速率写进边际积分。旧的存量 LP(labor_lp.py)作废。
#
# 旧 LP 的缺陷: 沿价格曲线积分【我方累计供给】, 等于假设卖出去的货永久堆在库存里压价。
#   但引擎 _town_consume 每 4 步就把货从库存里搬走 => 真实市场是【流量平衡】不是【存量积分】。
#   后果: 旧 LP 严重高估「多卖高价作物会砸价」, 把草莓砍到 11 格 —— 实盘照做亏 19,043。
#
# 引擎精确排水(kaggriculture.py L728-749):
#   商店: 每 townShopSellInterval=4 步, 每个店实例对其每种产品吃 (2 if 单品类 else 1) 件 => 6 次/天
#   城中心: 每 townCenterSellInterval=24 步吃 1 件, 品类 = PRODUCTS 去掉 FERTILIZER
#   开店: 每 townShopUnlockInterval=3 天抽 1 个(有放回, 8 种等概率), 上限 MAX_SHOP_INSTANCES=8
#     => d3 起每 3 天 +1, d24 满 8 个。期望每种店 = 实例数/8。
import sys, math, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/feat')
import engine_feat as EF

SHOPS = {
    'BAKERY': ['EGG', 'WHEAT'], 'PIZZA_SHOP': ['MILK', 'TOMATO', 'WHEAT'],
    'BRUNCH_SPOT': ['EGG', 'WHEAT', 'STRAWBERRY'], 'YARN_STORE': ['WOOL'],
    'ICE_CREAM_SHOP': ['STRAWBERRY', 'MILK', 'WHEAT'], 'PET_CAFE': ['CARROT'],
    'SMOOTHIE_SHOP': ['STRAWBERRY', 'MILK'],
    'FARMERS_MARKET': ['WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY'],
}
ITEMS = EF.ENG_ITEMS
DAYS = 30


def drain_per_day(n_shop_instances):
    """期望排水/天。店有放回抽 => 每种店的期望实例数 = n/8。"""
    d = collections.Counter()
    for name, prods in SHOPS.items():
        mult = 2 if len(prods) == 1 else 1
        inst = n_shop_instances / 8.0
        for it in prods:
            d[it] += inst * mult * 6.0            # 6 次/天
    for it in ITEMS:
        if it != 'FERTILIZER':
            d[it] += 1.0                          # 城中心 1 次/天
    return d


# 全季排水: d3 起每 3 天 +1 店, d24 满 8
season = collections.Counter()
for day in range(DAYS):
    n = min(8, max(0, day // 3))
    for it, v in drain_per_day(n).items():
        season[it] += v

print('=== 全季排水(引擎精确, 含开店爬坡 d3 起每 3 天 +1、d24 满 8) ===')
print('%-12s %10s %10s   %s' % ('产品', '满编/天', '全季', '对照: 顶尖实卖 / 我方实卖'))
TOP = {'WHEAT': 596, 'CARROT': 25, 'TOMATO': 6, 'STRAWBERRY': 296, 'MELON': 74,
       'EGG': 22, 'MILK': 262, 'WOOL': 224, 'FERTILIZER': 299}
MINE = {'WHEAT': 189, 'CARROT': 0, 'TOMATO': 38, 'STRAWBERRY': 224, 'MELON': 82,
        'EGG': 71, 'MILK': 164, 'WOOL': 145, 'FERTILIZER': 271}
full = drain_per_day(8)
for it in ITEMS:
    print('%-12s %10.1f %10.0f   顶尖 %4d / 我方 %4d %s'
          % (it, full[it], season[it], TOP[it], MINE[it],
             '  <= 顶尖顶着水位卖' if abs(TOP[it] - season[it]) / max(1, season[it]) < 0.25 else
             ('  ⚠️超水位 %.1fx' % (TOP[it] / max(1, season[it])) if TOP[it] > season[it] * 1.25 else '')))

# ---- 流量 LP ----
# 我方卖 q 件某产品: 前 min(q, 安全水位) 件按基准价附近成交; 超出部分才推高库存压价。
# 安全水位 = 全季排水 − 对手同期供给。对手供给用顶尖实卖作代理(保守: 对手和我们一样强)。
RECIPE = {   # (含移动全周期工时, 每周期件数)  —— 来自 lifecycle_cost.py 实测
    'MELON':      (28.5, 4.93),
    'WHEAT':      (14.5, 3.20),
    'STRAWBERRY': (45.7, 6.34),
    'TOMATO':     (32.3, 4.57),
    'CARROT':     (12.9, 3.00),
}
OPP = dict(TOP)                       # 对手供给代理


# ⛔ 第二个吸收项: 玩家自己买(BUY_PRODUCT 从市场库存扣件, 引擎只允许 WHEAT / FERTILIZER)。
#    顶尖买麦 488 件当饲料 => 双方合计卖 ~1,200 − 排水 525 − 买 ~976 = −301, 正好对上
#    实测库存 d12 −230 → d28 −319 的下降。**小麦价格稳, 是因为玩家自己就是它最大的需求方。**
OPP_BUY = {'WHEAT': 488, 'FERTILIZER': 44}


def headroom(item):
    """我方安全水位 = (商店排水 + 对手采购) − 对手供给。"""
    return max(0.0, season[item] + OPP_BUY.get(item, 0) - OPP.get(item, 0))


def marginal_price(item, q_mine):
    """卖第 q 件的价格: 只有【超出安全水位】的部分才推高库存。"""
    excess = max(0.0, q_mine - headroom(item))
    return EF._price(item, EF._I0 + excess)


def solve(budget_h):
    sold = {c: 0 for c in RECIPE}
    hours = 0.0
    rev = 0.0
    cyc = {c: 0 for c in RECIPE}
    while hours < budget_h:
        best = None
        for c, (h, u) in RECIPE.items():
            n = int(round(u))
            gain = sum(marginal_price(c, sold[c] + k) for k in range(n))
            rate = gain / h
            if best is None or rate > best[0]:
                best = (rate, c, h, n, gain)
        rate, c, h, n, gain = best
        if hours + h > budget_h or rate <= 0:
            break
        sold[c] += n; hours += h; rev += gain; cyc[c] += 1
    return sold, cyc, hours, rev


print()
print('=== 流量 LP(含排水;作物劳动预算 = 实测 3,702 h) ===')
sold, cyc, h, rev = solve(3702)
print('%-12s %8s %8s %9s %10s %10s' % ('作物', '周期', '件数', '工时', '安全水位', '我方现状'))
for c in sorted(cyc, key=lambda x: -cyc[x]):
    head = headroom(c)
    print('%-12s %8d %8d %9.0f %10.0f %10d' % (c, cyc[c], sold[c], cyc[c] * RECIPE[c][0], head, MINE.get(c, 0)))
print('  合计 %d 件 / %.0f 工时, 作物收入 $%.0f' % (sum(sold.values()), h, rev))
print()
print('⚠️ 对手供给/采购用顶尖实测值作代理(保守: 假设对手和顶尖一样强)。')
print('   对我们真实的录带对手, 水位会更宽 —— 这个解是【下界】。')
print()
print('对照 旧存量 LP: WHEAT 1,004 / CARROT 210 / TOMATO 96 / STRAWBERRY 44 / MELON 35(实盘照做亏 19,043)')
