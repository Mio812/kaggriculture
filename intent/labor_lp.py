# 劳动约束下的产出分配(第一性, 不参照任何对手):
#   目标: max 收入; 决策: 7,466 单位工时怎么分给各作物/牲畜;
#   约束: ①总工时 ②每种产品的价格随我方累计供给下滑(引擎精确曲线)
# 与旧 LP(economy-ceiling-lp)的区别: 那个只约束数量、不约束劳动, 所以它的 $123-163k 拿不到。
#
# 每工时产出率来自 unit_econ.py 的引擎实测(农夫站定, 不含走路):
#   MELON 保命浇水 9 动作 -> 5 件 | WHEAT 保命+满窗 6 -> 4 | CARROT 5 -> 3
#   STRAWBERRY 每日浇 22 -> 4(一生只产 4 次, 引擎 L801 判死) | TOMATO 17 -> 4
# ⚠️ 这些是【纯生产】工时。实测总账里生产性工时只占 34%(其余是走路 54%/空转 6%),
#    所以下面用【生产性工时预算 2,572 h】(我方实测)与【3,024 h】(顶尖实测)两档分别解。
import sys, math
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/feat')
import engine_feat as EF

# (作物, 每格动作数, 每格件数, 种子成本, 一轮天数)
RECIPE = {
    'MELON':      (9, 5, 80, 13),
    'WHEAT':      (6, 4, 10, 5),
    'CARROT':     (5, 3, 20, 4),
    'STRAWBERRY': (22, 4, 100, 17),
    'TOMATO':     (17, 4, 50, 12),
}
# 起始库存: 用 52 个顶尖席位在 d20 观测到的中位库存(真实市场环境, 不是理想 I0)
INV0 = {'WHEAT': 9723, 'CARROT': 9857, 'TOMATO': 9899, 'STRAWBERRY': 9974, 'MELON': 10113,
        'EGG': 9899, 'MILK': 10052, 'WOOL': 10027, 'FERTILIZER': 10303}


def marginal(crop, q):
    """卖出第 q 件时的价格(引擎精确)。"""
    return EF._price(crop, INV0[crop] + q)


def solve(budget_hours, step=1):
    """贪心: 每次把一格的工时投给【当前边际 $/动作】最高的作物。等价于劳动约束下的 LP 解。"""
    sold = {c: 0 for c in RECIPE}
    hours = 0
    revenue = 0.0
    alloc = {c: 0 for c in RECIPE}          # 各作物投入的工时
    tiles = {c: 0 for c in RECIPE}
    while hours < budget_hours:
        best = None
        for c, (a, u, seed, cyc) in RECIPE.items():
            # 再种一格的净收入 = sum(下 u 件的边际价) − 种子
            rev = sum(marginal(c, sold[c] + k) for k in range(u))
            rate = (rev - seed) / float(a)
            if best is None or rate > best[0]:
                best = (rate, c, a, u, rev - seed)
        rate, c, a, u, net = best
        if rate <= 0 or hours + a > budget_hours:
            break
        sold[c] += u; hours += a; revenue += net; alloc[c] += a; tiles[c] += 1
    return sold, alloc, tiles, revenue, hours


print('=== 劳动约束下的最优产出分配(第一性解, 无对手参照) ===')
for lab, B in (('我方实测生产性工时 2,572 h', 2572), ('顶尖实测 3,024 h', 3024)):
    sold, alloc, tiles, rev, used = solve(B)
    print()
    print('%s -> 用掉 %d h, 收入 $%.0f' % (lab, used, rev))
    print('  %-12s %7s %7s %9s %9s' % ('作物', '格数', '件数', '工时', '$/工时'))
    for c in sorted(alloc, key=lambda x: -alloc[x]):
        if alloc[c] == 0:
            continue
        print('  %-12s %7d %7d %9d %9.1f' % (c, tiles[c], sold[c], alloc[c],
                                             sum(marginal(c, k) for k in range(sold[c])) / max(1, alloc[c])))

print()
print('=== 对照:实际发生了什么 ===')
print('  vN22a  卖(不含肥) 918 件 / 生产性 2,572 h = %.2f 件/h' % (918 / 2572.0))
print('  顶尖   卖(不含肥) 1,504 件 / 生产性 3,024 h = %.2f 件/h' % (1504 / 3024.0))
sold, alloc, tiles, rev, used = solve(2572)
print('  LP 解  卖 %d 件 / %d h = %.2f 件/h' % (sum(sold.values()), used, sum(sold.values()) / float(used)))
print()
print('⚠️ 口径: LP 未含走路、买卖、建棚、畜牧;它是【同样生产性工时下的产出上界】,不是整局收入预测。')
