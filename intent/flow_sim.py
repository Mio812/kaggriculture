# 逐日库存仿真 —— 流量模型的正确形态(前两版 LP 都是静态近似, 都错)。
#
# 演进错误史(全部记此防复发):
#   v1 存量 LP(labor_lp.py): 沿价格曲线积分我方累计供给 => 假设卖出的货永久压价。
#      解 = 59% 小麦。实盘照做 **亏 19,043**。
#   v2 静态水位(flow_lp.py): 加了排水, 但把「超出水位」当永久超额 => 仍然静态。
#      解 = 573 件, **比我们实际的 918 件还少** —— 红旗。
#   v3 本文件: inventory_{t+1} = inventory_t + 双方销量 − 商店排水 − 双方采购;price_t = f(inventory_t)。
#      压价是【暂时的】, 排水会把它清掉 —— 这才是引擎里真实发生的事。
#
# 引擎精确(kaggriculture.py L728-749, L886-891):
#   商店 每 4 步 / 每实例 / 每产品 吃 (2 if 单品类 else 1) 件;城中心 每 24 步吃 1 件(化肥除外)
#   开店 每 3 天抽 1(有放回, 8 种等概率), 上限 8;d3 起, d24 满
import sys, math, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/feat')
import numpy as np
import engine_feat as EF

SHOPS = {
    'BAKERY': ['EGG', 'WHEAT'], 'PIZZA_SHOP': ['MILK', 'TOMATO', 'WHEAT'],
    'BRUNCH_SPOT': ['EGG', 'WHEAT', 'STRAWBERRY'], 'YARN_STORE': ['WOOL'],
    'ICE_CREAM_SHOP': ['STRAWBERRY', 'MILK', 'WHEAT'], 'PET_CAFE': ['CARROT'],
    'SMOOTHIE_SHOP': ['STRAWBERRY', 'MILK'],
    'FARMERS_MARKET': ['WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY'],
}
ITEMS = list(EF.ENG_ITEMS)
DAYS = 30
CROPS = ('WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON')
# (含移动全周期工时, 每周期件数, 首产日) —— 工时/件数来自 lifecycle_cost.py 实测
RECIPE = {'WHEAT': (14.5, 3.20, 4), 'CARROT': (12.9, 3.00, 3), 'TOMATO': (32.3, 4.57, 8),
          'STRAWBERRY': (45.7, 6.34, 10), 'MELON': (28.5, 4.93, 12)}
# 对手代理(顶尖实测): 供给按首产日之后均匀铺开
OPP_SELL = {'WHEAT': 596, 'CARROT': 25, 'TOMATO': 6, 'STRAWBERRY': 296, 'MELON': 74,
            'EGG': 22, 'MILK': 262, 'WOOL': 224, 'FERTILIZER': 299}
OPP_BUY = {'WHEAT': 488, 'FERTILIZER': 44}
MY_ANIMAL = {'EGG': 71, 'MILK': 164, 'WOOL': 145, 'FERTILIZER': 271}   # 我方畜产(本模型不优化, 照现状)


def drain_day(day):
    n = min(8, max(0, day // 3))
    d = collections.Counter()
    for name, prods in SHOPS.items():
        mult = 2 if len(prods) == 1 else 1
        for it in prods:
            d[it] += (n / 8.0) * mult * 6.0
    for it in ITEMS:
        if it != 'FERTILIZER':
            d[it] += 1.0
    return d


def simulate(cycles, verbose=False):
    """cycles: {crop: 轮次数}。产出从首产日起均匀铺到 d29。返回 (收入, 逐品类销量, 末日库存)。"""
    inv = {it: float(EF._I0) for it in ITEMS}
    rev = 0.0
    sold = collections.Counter()
    revi = collections.Counter()
    for day in range(DAYS):
        dr = drain_day(day)
        for it in ITEMS:
            # 我方销量
            mine = 0.0
            if it in cycles:
                h, u, fyd = RECIPE[it]
                span = max(1, DAYS - fyd)
                if day >= fyd:
                    mine = cycles[it] * u / float(span)
            elif it in MY_ANIMAL:
                mine = MY_ANIMAL[it] / float(max(1, DAYS - 8))if day >= 8 else 0.0
            # 对手销量/采购: ⛔ 不能从 d0 均匀铺 —— 作物首产日之前谁都卖不出来,
            #   前期只有排水没有供给, 库存本该掉到 I0 以下(实测草莓 d12 = −59)。
            _f = RECIPE[it][2] if it in RECIPE else (8 if it in ('EGG', 'MILK', 'WOOL', 'FERTILIZER') else 0)
            osell = (OPP_SELL.get(it, 0) / float(max(1, DAYS - _f))) if day >= _f else 0.0
            obuy = OPP_BUY.get(it, 0) / float(DAYS)
            p = EF._price(it, inv[it])
            rev += mine * p
            revi[it] += mine * p
            sold[it] += mine
            inv[it] += mine + osell - dr[it] - obuy
        if verbose and day in (5, 12, 20, 29):
            print('   d%02d 库存-I0: %s' % (day, {k: int(inv[k] - EF._I0) for k in ('WHEAT', 'STRAWBERRY', 'MELON', 'FERTILIZER')}))
    return rev, sold, inv, revi


def budget(cycles):
    return sum(RECIPE[c][0] * n for c, n in cycles.items())


print('=== 校准: 用我方【实际】作物配比跑仿真, 看它能否复现实测售价 ===')
cur = {'WHEAT': 59, 'STRAWBERRY': 35, 'MELON': 17, 'TOMATO': 8, 'CARROT': 0}   # ≈ 实测周期数
rev, sold, inv, revi = simulate(cur, verbose=True)
print('  我方现状配比: 作物收入 $%.0f, 卖 %s' % (rev, {k: int(v) for k, v in sold.items() if k in CROPS}))
REAL = {'WHEAT': 39.5, 'STRAWBERRY': 91.4, 'MELON': 184.1, 'TOMATO': 60.0, 'CARROT': 57.4}
print('  %-11s %12s %12s %8s' % ('品类', '仿真实现价', '实测实现价', '偏差'))
ok = True
for it in ('WHEAT', 'STRAWBERRY', 'MELON'):
    sp = revi[it] / max(1e-9, sold[it]); rp = REAL[it]
    d_ = abs(sp - rp) / rp
    ok = ok and d_ < 0.30
    print('  %-11s %12.1f %12.1f %7.0f%%%s' % (it, sp, rp, 100 * d_, '  ⛔超 30%' if d_ >= 0.30 else ''))
print('  校准 %s' % ('通过(全部偏差 <30%) => 可以看最优解' if ok else '**不通过 => 最优解不可信, 只报模型状态**'))

print()
print('=== 坐标搜索: 在 3,702 工时预算内最大化作物收入 ===')
best = dict(cur)
brev = simulate(best)[0]
for _ in range(40):
    improved = False
    for c in CROPS:
        for dn in (+8, +3, -3, -8):
            cand = dict(best)
            cand[c] = max(0, cand.get(c, 0) + dn)
            if budget(cand) > 3702:
                continue
            r = simulate(cand)[0]
            if r > brev + 1:
                best, brev, improved = cand, r, True
    if not improved:
        break
rev, sold, inv, revi = simulate(best)
print('%-12s %8s %9s %9s   %s' % ('作物', '轮次', '件数', '工时', '我方现状轮次'))
for c in CROPS:
    print('%-12s %8d %9.0f %9.0f   %d' % (c, best.get(c, 0), sold[c], RECIPE[c][0] * best.get(c, 0), cur.get(c, 0)))
print('  合计 %.0f 件 / %.0f 工时, 作物收入 $%.0f  (现状配比 $%.0f)'
      % (sum(sold[c] for c in CROPS), budget(best), rev, simulate(cur)[0]))
print()
print('⚠️ 口径: 对手供给/采购用顶尖实测值均匀铺开作代理;畜产照我方现状不优化;')
print('   产出按「首产日起均匀」近似(真实是脉冲式)。这是配比的方向判据, 不是收入预测。')
