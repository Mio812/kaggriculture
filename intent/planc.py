# -*- coding: utf-8 -*-
# M1:计划编译器骨架 —— 三个核心机制
#   ① Chebyshev 环带寻址(以正中 2×2 仓核为原点)
#   ② 动态象限掩码(按 L1 基因组的买地日开放 NE / SW)
#   ③ 确定性浇水窗口投影(编译期把未来的 WATER/FERTILIZE/HARVEST 记进那几天的工时预算)
#
# 全部依据本机直证的引擎事实(见 PLAN_REPR.md 第〇节),关键几条:
#   sim.hpp:725-735  每晚重置:n_units=1 · 农夫回 (4,4) · hires_today=0 · 清空手持
#   sim.hpp:281-291  仓 = 正中 2×2 (4,4)(5,4)(4,5)(5,5)
#   sim.hpp:272-279  quadrant_of=(y<5?0:2)+(x<5?0:1);LAND_ORDER 固定 NE→SW→SE;价 1000/2000/4000
#   sim.hpp:46-52    CropDef{seed, first_yield_day, max_yield_day, interval, max_yield, ongoing}
#   sim.hpp:469-481  非 ongoing:WATER 只在 age∈[w0, max_yield_day] 加产量,w0=(max_yield_day+1)//2
#                    加量 = 施肥 ? 2 : 1
#   sim.hpp:755-772  ongoing:产量来自日程(since%interval==0),WATER 不直接加产;
#                    但连续 2 天不浇 ⇒ 变杂草;产出前夜「浇了 且 有肥」才 +2
#   sim.hpp:500-506  FERTILIZE:耗 1 肥,fertilized_until_day = day+2,判定是 >= day ⇒ 覆盖 3 天
#   sim.hpp:521-524  FEED:耗 1 【小麦】
#   sim.hpp:455-467  作用格 = 单位所站格 ⇒ 浇一格 = 走 + 浇 两步
import sys, json, collections
from dataclasses import dataclass, field, asdict

BS = 10
HALF = BS // 2
CORE = [(HALF - 1, HALF - 1), (HALF, HALF - 1), (HALF - 1, HALF), (HALF, HALF)]   # (4,4)(5,4)(4,5)(5,5)
CROP_NAMES = ('WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON')
# seed, first_yield_day, max_yield_day, interval, max_yield, ongoing
CROPS = {
    'WHEAT':      dict(seed=10, fyd=2,  myd=4,  interval=0, max_yield=6, ongoing=False),
    'CARROT':     dict(seed=20, fyd=2,  myd=3,  interval=0, max_yield=4, ongoing=False),
    'TOMATO':     dict(seed=50, fyd=8,  myd=8,  interval=1, max_yield=4, ongoing=True),
    'STRAWBERRY': dict(seed=100, fyd=10, myd=10, interval=2, max_yield=4, ongoing=True),
    'MELON':      dict(seed=80, fyd=10, myd=12, interval=0, max_yield=6, ongoing=False),
}
QUAD_NAMES = ('NW', 'NE', 'SW', 'SE')
LAND_PRICES = (1000, 2000, 4000)     # NE, SW, SE —— 顺序固定, BUY_LAND 不带参数


def quadrant_of(x, y):
    return (0 if y < HALF else 2) + (0 if x < HALF else 1)


def cheb_ring(x, y):
    """到仓核矩形 [4,5]×[4,5] 的 Chebyshev 距离。核内=0。"""
    dx = max(HALF - 1 - x, x - HALF, 0)
    dy = max(HALF - 1 - y, y - HALF, 0)
    return max(dx, dy)


# ---------------------------------------------------------------- ① 环带寻址
def build_rings():
    """rank(tile) = (环号, 环内顺时针序)。环号小 = 离仓近 = DROP 通勤税低。"""
    rings = collections.defaultdict(list)
    for y in range(BS):
        for x in range(BS):
            rings[cheb_ring(x, y)].append((x, y))
    out = {}
    for r, tiles in rings.items():
        if r == 0:
            out[r] = list(CORE)
            continue
        # 顺时针序:以仓核中心 (4.5,4.5) 为原点按角度排,保证同环内相邻 rank 也物理相邻
        import math
        tiles.sort(key=lambda t: math.atan2(t[1] - (HALF - 0.5), t[0] - (HALF - 0.5)))
        out[r] = tiles
    return out


RINGS = build_rings()


def rank_order():
    """全盘 rank 序:先环号后环内序。分配瓷砖时一律按这个序取。"""
    seq = []
    for r in sorted(RINGS):
        if r == 0:
            continue                       # 仓核不种东西, 是 DROP/PLACE 的落点
        seq.extend((x, y, r) for (x, y) in RINGS[r])
    return seq


RANK = rank_order()


# ---------------------------------------------------------------- ② 象限掩码
def quad_open_day(g):
    """每个象限的开放日。NW 恒 0;NE/SW 由基因组;SE 永不(4 象限变体已判死 0-10)。"""
    return {0: 0, 1: g.q_ne_day, 2: g.q_sw_day, 3: 99}


def available_tiles(g, day):
    """当日可分配瓷砖, 按 rank 序。未买的象限被跳过(不是打断, 是顺延)。"""
    od = quad_open_day(g)
    return [(x, y, r) for (x, y, r) in RANK if day >= od[quadrant_of(x, y)]]


# ---------------------------------------------------------------- ③ 浇水窗口投影
def crop_schedule(crop, plant_day, fertilized=True):
    """编译期算出这块地从种下到收完每天需要哪些动作 + 总产量 + 死亡日。

    引擎实证(sim.hpp:455-467 / 469-481 / 755-772),四条曾把我的模型算错:
      · OP_PLANT: consecutive_dry = 1      ⇒ 【种下当天必须浇】, 否则次日 dry=2 变杂草
      · OP_PLANT: yield_units = ongoing?0:1 ⇒ 非 ongoing 初始就带 1 个产量
      · OP_PLANT: max_lifespan = (day+myd+1)*24 ⇒ 非 ongoing 有硬寿命, 必须在 myd 当天收完
      · FERTILIZE/FEED 从【单位手持】扣, 不是从仓 ⇒ 用之前必须站仓门格 PICKUP
    保命规则: consecutive_dry >= 2 才死 ⇒ 最多隔一天不浇, 整个生命期都要维持。
    """
    c = CROPS[crop]
    need = collections.defaultdict(list)
    w0 = (c['myd'] + 1) // 2

    def add(d, op):
        if op not in need[d]:
            need[d].append(op)

    def upgrade(d):
        need[d] = ['WATER' if o == 'WATER_KEEPALIVE' else o for o in need[d]]

    if not c['ongoing']:
        last = plant_day + c['myd']                       # 硬寿命: 次日起这块地就没了
        win = list(range(plant_day + w0, last + 1))       # 有效窗口: 浇水才加产量
        d = plant_day
        while d <= last:                                  # 保命: 种植当天必浇, 之后最多隔一天
            add(d, 'WATER_KEEPALIVE')
            d += 2
        for d in win:
            upgrade(d); add(d, 'WATER')
        if fertilized:
            d = plant_day + w0
            while d <= last:                              # 一次施肥覆盖 3 天
                add(d, 'FERTILIZE')
                d += 3
        per = 2 if fertilized else 1
        # 一到上限就收(规则原文:瓜 6-12 窗, 不施肥龄 10 到 6、施肥龄 8 到 6, 11-12 天白等;麦/萝卜不变)
        k = 0
        for d in win:
            k += 1
            if 1 + per * k >= c['max_yield']:
                last = max(d, plant_day + c['fyd'])       # 引擎:龄 < first_yield_day 收不到(瓜 fyd=10 ⇒ 施肥的「龄 8 到顶」白搭)
                break
        for d in list(need):
            if d > last:
                del need[d]
        add(last, 'HARVEST')
        ytot = min(c['max_yield'], 1 + per * len(win))
        return dict(need), ytot, last

    ydays = [plant_day + c['fyd'] + k * c['interval'] for k in range(c['max_yield'])]
    last = ydays[-1]
    d = plant_day
    while d <= last:
        add(d, 'WATER_KEEPALIVE')
        d += 2
    for yd in ydays:
        eve = yd - 1                                      # 引擎在 eve 日终结算, 用 eve 日的 watered/fert
        upgrade(eve); add(eve, 'WATER')
        if fertilized:
            add(eve, 'FERTILIZE')
        add(yd, 'HARVEST')                                # 每次产出后立刻收, 否则被 max_yield 截顶
    per = 2 if fertilized else 1
    ytot = c['max_yield'] * per                           # max_yield 次产出, 每次 1 或 2
    return dict(need), ytot, last + 1

# ---------------------------------------------------------------- 基因组
@dataclass
class Genome:
    # L1 空间(7)
    # 默认值 = 手调的「启动资金优先」计划(0911):$3000 起步, 小麦 5 天 15 倍回本是唯一引擎;
    # 动物 $400-500 一只且首产要 6-8 天, 必须等小麦回款后再上(第一版 d0 花 $2,640 买动物 => 死亡谷)。
    # 默认值 = r5 的形态(0911 同局并排账:d2 畜 5 · d11 畜 17/作物 53 · 卖 奶 330/毛 262/肥 357/莓 354);
    # 它是 CEM 的起点, 不是结论 —— 手调六轮已证明我猜的方向会反(先前把畜群推迟正是反的)。
    # 起点必须【能活】:r5 形态(9 牛 8 羊 + 莓内环)在我们的执行器下 d5 饿逃 ⇒ 这里放一组偿付得起的值,
    # 规模交给 CEM 往上推。r5 早期作物是麦+瓜(便宜, 麦 d4 起可当饲料), 莓 d5 后才上。
    q_ne_day: int = 3
    q_sw_day: int = 9
    animal_ring: int = 2          # 环 1-2 留栏舍:每象限 8 格, 三象限 24 格
    crop_inner: str = 'WHEAT'
    crop_mid: str = 'MELON'
    crop_outer: str = 'STRAWBERRY'
    zone_tiles: int = 18
    # L2 阶段(12)
    p1_end: int = 4
    p2_end: int = 12
    p3_end: int = 23
    hands_p1: int = 5
    hands_p2: int = 10
    hands_p3: int = 12
    hands_p4: int = 8
    cows: int = 5
    sheep: int = 4
    geese: int = 0
    wheat_tiles: int = 20
    melon_tiles: int = 12
    straw_tiles: int = 20
    seed_stop_day: int = 26
    # L3 市场壳(9)
    floor_k_milk: float = 0.5
    floor_k_wool: float = 0.5
    floor_k_straw: float = 0.5
    floor_k_melon: float = 0.5
    floor_k_wheat: float = 0.3
    floor_k_egg: float = 0.3
    drip_units: int = 6
    cash_reserve: int = 250       # 采购储备(不约束喂养);600 时把羊的采购和口粮都卡死过
    pivot_mode: int = 3           # 位 0: 空地用小麦填满;位 1: 牲畜先于种子花钱
    # L3 现金引擎开关(0909 现金流探针后加;默认 = 旧行为, A/B 用 JSON 逐个翻转, 一次一个变量)
    fert_hold: int = -1           # 肥料留存:-1 = 只留今日施肥所需 + 2(引擎:肥无城镇排水, 价只跌不涨, 买卖同价 ⇒ 即到即卖);>=0 固定留 N 份(旧 6)
    floor_k_fert: float = 0.4     # 肥料卖出地板系数(旧 0.4)
    anim_runway: int = 1          # 买畜门:买后全群 N 天口粮 ×1.2 + 明日雇工费。新门公式下 24 种子:N=1 $99.0k(逃跑 0, d10 畜 7)> N=3 $88.0k(旧门无雇工费/无 1.2 时 N=3 最好)
    anim_hire_reserve: int = 1    # 买畜门:1 = 用含明日雇工费的 reserve(旧);0 = 只用 cash_reserve
    # 适应层(0909 晚):按观测到的开店/库存改计划。位 0 = 胡萝卜/番茄跟店;位 1 = 畜群跟店(未实现)
    adapt_mode: int = 0
    carry_drop: int = 12          # 日内回仓阈值(手持收获件数 ≥ 此值就回仓 DROP+当天卖;活体里早卖 = 先手价)
    seed_gate: int = 0            # 种子闸:0 = 所有种子可动储备 7 成(旧);1 = 贵种子(> $20)不许动储备
    straw_start_day: int = 0      # 莓从第几天起种(引擎:莓 $100 首产 d10;麦 $10 4 天 10 倍回本 ⇒ d0 全押莓 = 死亡谷, 活体探针 0909:d2 现金 $0, 雇不起 $1 的工, 全场死)
    carrot_cap: int = 16
    tomato_cap: int = 10

    def phase_of(self, day):
        if day <= self.p1_end: return 0
        if day <= self.p2_end: return 1
        if day <= self.p3_end: return 2
        return 3

    def hands_on(self, day):
        return (self.hands_p1, self.hands_p2, self.hands_p3, self.hands_p4)[self.phase_of(day)]


# ---------------------------------------------------------------- 工时预算投影
def project_labor(g, days=30):
    """把整局的种植计划展开成【逐日工时账】。
    工时单位 = 一个单位一步。作用格 = 所站格 ⇒ 每个田间动作按 (走 + 做) = 2 步计,
    同格连做(如浇完就施肥)只付 1 步移动 ⇒ 用 1 + n_ops 计。
    """
    od = quad_open_day(g)
    avail_by_day = {d: available_tiles(g, d) for d in range(days)}
    # 分配:内环给 crop_inner, 中环 crop_mid, 外环 crop_outer;animal_ring 内的环留给畜栏
    plan = []          # (tile, crop, plant_day)
    quota = {g.crop_inner: 0, g.crop_mid: 0, g.crop_outer: 0}
    target = {'WHEAT': g.wheat_tiles, 'MELON': g.melon_tiles, 'STRAWBERRY': g.straw_tiles,
              'CARROT': 0, 'TOMATO': 0}
    used = set()
    for (x, y, r) in avail_by_day[days - 1]:
        if r <= g.animal_ring:
            continue                       # 留给 COOP/PASTURE
        crop = g.crop_inner if r <= 2 else (g.crop_mid if r == 3 else g.crop_outer)
        if quota.get(crop, 0) >= target.get(crop, 0):
            continue
        quota[crop] = quota.get(crop, 0) + 1
        pd = max(0, od[quadrant_of(x, y)])
        plan.append(((x, y), crop, pd)); used.add((x, y))

    day_ops = collections.defaultdict(collections.Counter)
    total_yield = collections.Counter()
    for tile, crop, pd in plan:
        need, ytot, dead = crop_schedule(crop, pd)
        for d, ops in need.items():
            if d < days:
                day_ops[d].update(ops)
        total_yield[crop] += ytot
    return plan, day_ops, total_yield


if __name__ == '__main__':
    g = Genome()
    print('=' * 78)
    print('① Chebyshev 环带(仓核 = %s)' % CORE)
    print('=' * 78)
    for r in sorted(RINGS):
        qs = collections.Counter(QUAD_NAMES[quadrant_of(x, y)] for x, y in RINGS[r])
        print('  环 %d: %2d 格   象限分布 %s' % (r, len(RINGS[r]), dict(qs)))
    print('  合计 %d 格(应 = 100)' % sum(len(v) for v in RINGS.values()))
    print()
    print('  盘面环号图(0=仓核):')
    for y in range(BS):
        print('   ' + ' '.join(str(cheb_ring(x, y)) for x in range(BS)))
    print()

    print('=' * 78)
    print('② 象限掩码(q_ne_day=%d, q_sw_day=%d, SE 永不买)' % (g.q_ne_day, g.q_sw_day))
    print('=' * 78)
    for d in (0, g.q_ne_day, g.q_sw_day, 29):
        av = available_tiles(g, d)
        qs = collections.Counter(QUAD_NAMES[quadrant_of(x, y)] for x, y, r in av)
        print('  d%-2d 可用 %3d 格  %s' % (d, len(av), dict(qs)))
    print('  ⇒ 掩码只是【跳过】未开象限, rank 序自动顺延, 不打断蓝图')
    print()

    print('=' * 78)
    print('③ 浇水窗口投影(逐作物, 施肥)')
    print('=' * 78)
    print('%-12s %5s %5s %4s %6s %8s   %s' % ('作物', 'w0', 'myd', '产量', '寿命', '动作数', '逐日动作(种于 d0)'))
    for c in CROP_NAMES:
        cd = CROPS[c]
        need, ytot, dead = crop_schedule(c, 0)
        n_ops = sum(len(v) for v in need.values())
        w0 = (cd['myd'] + 1) // 2
        s = ' '.join('d%d:%s' % (d, '+'.join(o[0] for o in need[d])) for d in sorted(need))
        print('%-12s %5d %5d %4d %6d %8d   %s' % (c, w0, cd['myd'], ytot, dead, n_ops, s[:70]))
    print()
    print('  读法:W=WATER(含保命) F=FERTILIZE H=HARVEST')
    print('  ⭐ 番茄/草莓是 ongoing:浇水【不加产量】, 只防死 + 在产出前夜配合施肥把该次 1→2')
    print()

    print('=' * 78)
    print('逐日工时账(默认基因组)')
    print('=' * 78)
    plan, day_ops, ytot = project_labor(g)
    print('  分配了 %d 块地:%s' % (len(plan), dict(collections.Counter(c for _, c, _ in plan))))
    print('  预计产量:%s' % dict(ytot))
    print()
    print('%4s %6s %7s %7s %7s %9s %9s' % ('日', '雇工', '工时', '田间步', 'WATER', 'FERTILIZE', 'HARVEST'))
    print('-' * 60)
    for d in range(30):
        ops = day_ops.get(d, collections.Counter())
        n_field = sum(ops.values())
        steps = 2 * n_field                      # 走 + 做
        hands = g.hands_on(d) + 1                # +1 农夫
        cap = hands * 24
        flag = '  ⚠️ 超预算' if steps > cap else ''
        print('%4d %6d %7d %7d %7d %9d %9d%s'
              % (d, hands, cap, steps,
                 ops.get('WATER', 0) + ops.get('WATER_KEEPALIVE', 0),
                 ops.get('FERTILIZE', 0), ops.get('HARVEST', 0), flag))
