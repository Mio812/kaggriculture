# -*- coding: utf-8 -*-
# vR2_A20 打包提交版:market_model + planc + dev_vR2 内联;基因组烤入;纯标准库, 无外部路径。

# ==== market_model.py ====
# -*- coding: utf-8 -*-
# 市场精确模型(sim.hpp:63-119 逐字复刻):价格 = f(库存), 库存与开店列表都在观测里(market.inventory / town.unlocked_shops)。
# 用途:① 卖单按「库存-地板」定量而不是按 d0 参考价;② 需求信号:哪种品被城镇拉出赤字(价超线性上涨)。
import math
# base, I0, T, below_f, below_t, above_f, above_t
MARKET = {
    'WHEAT':      (25, 10000, 400, 'SQRT',   0.80, 'LOG',    0.20),
    'CARROT':     (35, 10000, 450, 'HINGE',  1.00, 'SQRT',   0.70),
    'TOMATO':     (60, 10000, 200, 'HINGE',  0.40, 'SQRT',   0.60),
    'STRAWBERRY': (120, 10000, 100, 'SQRT',  0.70, 'LINEAR', 1.60),
    'MELON':      (250, 10000, 300, 'LOG',   0.20, 'SQ',     3.60),
    'EGG':        (50, 10000, 332, 'HINGE',  0.40, 'LOG',    0.20),
    'MILK':       (160, 10000, 122, 'SQRT',  0.60, 'LINEAR', 1.60),
    'WOOL':       (200, 10000, 105, 'LOG',   0.20, 'SQ',     3.20),
    'FERTILIZER': (100, 10000, 200, 'LINEAR', 0.40, 'LINEAR', 0.40),
}
# 店 → (拉动的品, 倍数);每 4 步拉一次 = 每天 6 次;城镇中心每 24 步对除肥外每品拉 1
SHOPS = {
    'BAKERY': (('EGG', 'WHEAT'), 1), 'BRUNCH_SPOT': (('EGG', 'WHEAT', 'STRAWBERRY'), 1),
    'FARMERS_MARKET': (('WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY'), 1), 'ICE_CREAM_SHOP': (('STRAWBERRY', 'MILK', 'WHEAT'), 1),
    'PET_CAFE': (('CARROT',), 2), 'PIZZA_SHOP': (('MILK', 'TOMATO', 'WHEAT'), 1), 'SMOOTHIE_SHOP': (('STRAWBERRY', 'MILK'), 1),
    'YARN_STORE': (('WOOL',), 2),
}


def shape(f, x, T=0.0):
    if x < 0.0: x = 0.0
    if f == 'LINEAR': return x
    if f == 'SQ': return x * x
    if f == 'SQRT': return math.sqrt(x)
    if f == 'LOG': return math.log(1.0 + x)
    if f == 'LOG10': return math.log10(1.0 + x)
    if f == 'HINGE':
        if T <= 0: return x
        u = x / T; e = max(0.0, u - 1.0)
        return u + 8.0 * e * e
    return x


def _amps(item):
    base, I0, T, bf, bt, af, at = MARKET[item]
    return bt * base / shape(bf, T, T), at * base / shape(af, T, T)


def price(item, inv):
    base, I0, T, bf, bt, af, at = MARKET[item]
    lo, hi = _amps(item)
    if inv < I0: p = base + lo * shape(bf, float(I0 - inv), T)
    else:        p = base - hi * shape(af, float(inv - I0), T)
    v = int(round(p))                 # nearbyint = 四舍六入五成双;round() 同
    return v if v >= 1 else 1


def drain_per_day(item, shops):
    """城镇每天从市场拉走多少件(开店 6 次/天 × 倍数 + 中心 1)。"""
    d = 0 if item == 'FERTILIZER' else 1
    for s in shops:
        prods, mult = SHOPS.get(s, ((), 1))
        if item in prods: d += 6 * mult
    return d


def surplus_cap(item, floor_px):
    """价格 ≥ floor_px 时允许的最大盈余(库存 − I0);盈余超过它就跌破地板。"""
    base, I0 = MARKET[item][0], MARKET[item][1]
    lo, hi = 0, 4000
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if price(item, I0 + mid) >= floor_px: lo = mid
        else: hi = mid - 1
    return lo


def sell_allow(item, inv, floor_px):
    """现在还能卖几件而不跌破地板(库存已在观测里)。"""
    I0 = MARKET[item][1]
    return max(0, I0 + surplus_cap(item, floor_px) - inv)


# 导入别名(dev_vR2 用 from market_model import MARKET as MKT, price as mkt_price)
MKT = MARKET
mkt_price = price


# ==== planc.py ====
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



# ==== dev_vR2.py ====
# -*- coding: utf-8 -*-
# vR2 —— M2:编译式路线型执行器(L1 蓝图 + L2 阶段配额 → 每日例程 → 719 步动作流)
#
# 设计:PLAN_REPR.md。地基:intent/planc.py(M1,引擎预测 10/10 精确)。
# 原则:每天 h0 编译一份【当日例程】(任务表 + 市场单),之后逐小时机械展开;
#       除 L3 市场壳的三个传感器外不看盘、不估值 —— 这是它比 vN22c 快 15 倍的全部原因。
#
# 引擎事实(sim.hpp,全部本机直证):
#   每晚:n_units=1 · 农夫回 (4,4) · hires_today=0 · 手持自动入仓(drop_inventories,受 100 上限)
#   HIRE 在最空的仓门格出生;价 fib(hires_today);MAX_UNITS 上限
#   BUY_SEED → f.seeds(农场级);BUY_PRODUCT/BUY_ANIMAL → 仓(受 100 上限)
#   FERTILIZE/FEED 从【单位手持】扣 ⇒ 先站仓门格 PICKUP
#   PLANT: consecutive_dry=1 ⇒ 当天必浇;非 ongoing 初始 yield 1;硬寿命 (day+myd+1)*24
#   动物:2 天不喂逃跑(结构留下);产出日 yield += 1 + (fed ? care_bonus : 0);每天 1 肥可 COLLECT
#   作用格 = 所站格;向 LOCKED 格移动合法
import os, sys, json, collections

PASS = ['PASS']
ANIMAL_DEF = {'GOOSE': ('COOP', 300, 'EGG'), 'COW': ('PASTURE', 400, 'MILK'),
              'SHEEP': ('PASTURE', 500, 'WOOL')}
ANIMAL_CYCLE = {'GOOSE': (4, 1), 'COW': (8, 2), 'SHEEP': (6, 3)}     # (首产日, 间隔) sim.hpp:57-59
PRODUCTS = ('WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER')
STEP_BUDGET = 22          # 每单位每天可用的小时(留 2 小时回仓)

# ---------------------------------------------------------------- 状态(整局)
S = {}


def _reset(g):
    S.clear()
    S.update(dict(
        g=g, plots={}, animals={}, structs={}, ref_px=None,
        queues={}, bought_land=set(), buy_animal_log=collections.Counter(),
        today=-1, orders_pending=[], seeds_planned={}, planted_today=collections.Counter(),
    ))


def _crop_for_ring(g, r):
    if r <= 2: return g.crop_inner
    if r == 3: return g.crop_mid
    return g.crop_outer


def _target_tiles(g, obs=None, day=0):
    t = {'WHEAT': g.wheat_tiles, 'MELON': g.melon_tiles, 'STRAWBERRY': g.straw_tiles if day >= g.straw_start_day else 0, 'CARROT': 0, 'TOMATO': 0}
    if obs is not None and (g.adapt_mode & 1):
        # 需求跟随(市场模型):PET_CAFE 每天拉 12 根胡萝卜、FARMERS_MARKET 6;没人供给时价按 HINGE 超线性涨
        # (赤字 450→$70, 600→$113, 700→$176;tt_pub 活体 93 根 @ $171 = $15.9k)。胡萝卜 3 天一茬 3-4 根 ≈ 0.75-1 根/格·日
        shops = (obs.get('town') or {}).get('unlocked_shops') or []
        dc = drain_per_day('CARROT', shops) - 1
        if dc > 0:
            t['CARROT'] = min(g.carrot_cap, int(round(1.2 * dc)))
        dt = drain_per_day('TOMATO', shops) - 1
        if dt > 0:
            t['TOMATO'] = min(g.tomato_cap, int(round(1.0 * dt)))
    return t


def _step_toward(pos, dst):
    (x, y), (tx, ty) = pos, dst
    if x < tx: return ['EAST'], (x + 1, y)
    if x > tx: return ['WEST'], (x - 1, y)
    if y < ty: return ['SOUTH'], (x, y + 1)
    if y > ty: return ['NORTH'], (x, y - 1)
    return None, pos


def _dist(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def _nearest_shed(pos):
    return min(CORE, key=lambda c: _dist(pos, c))


def _is_shed(pos):
    return pos[0] in (HALF - 1, HALF) and pos[1] in (HALF - 1, HALF)


def _snake_rank():
    """A-10:蛇形路由序。r5 日轨迹(0909 day_trace):一个雇工一天浇 7-10 格, 走的是同一行/列的蛇形, 相邻格 1 步;
    我们按 Chebyshev 环序分段 ⇒ 同一环的格分布在农场四边, u6 一天走 20 步只浇 3 格。
    每象限:离仓最近的行先, 行内交替方向, 起点在靠仓一侧;象限顺序 NW, NE, SW, SE。"""
    order = []
    B = 2 * HALF
    core = set(CORE)
    for (x0, x1), (y0, y1) in (((0, HALF), (0, HALF)), ((HALF, B), (0, HALF)), ((0, HALF), (HALF, B)), ((HALF, B), (HALF, B))):
        ys = list(range(y0, y1))
        if y0 == 0:
            ys = ys[::-1]
        for r, y in enumerate(ys):
            xs = list(range(x0, x1))
            if x0 == 0:
                xs = xs[::-1]
            if r % 2 == 1:
                xs = xs[::-1]
            for x in xs:
                if (x, y) not in core:
                    order.append((x, y))
    return {t: k for k, t in enumerate(order)}


SNAKE = _snake_rank()



def _season_len(c):
    """A-16:一株作物从种下到最后一次产出要几天(ongoing = fyd + (max_yield-1)×interval:莓 16 / 番茄 11;其余 = myd)。
    旧判据 day + max(fyd, myd) ≤ 29 让莓一直种到 d19 —— d13 之后种的莓凑不满 4 次产出(生命周期账本:我方莓 2.9 收/株 vs r5 4.0)。"""
    cd = CROPS[c]
    if cd['ongoing']:
        return cd['fyd'] + (cd['max_yield'] - 1) * max(1, cd['interval'])
    return cd['myd']


def _ring(tile):
    dx = max(HALF - 1 - tile[0], tile[0] - HALF, 0)
    dy = max(HALF - 1 - tile[1], tile[1] - HALF, 0)
    return max(dx, dy)


# ---------------------------------------------------------------- 每日编译
def _sync_from_obs(farm, day):
    """用真实盘面校正内部账(杂草/意外死亡/对手无关);盘面是唯一真相。"""
    tiles = farm['tiles']
    plots, animals, structs = S['plots'], S['animals'], S['structs']
    for (x, y) in list(plots):
        t = tiles[y][x]
        if not (isinstance(t, dict) and t.get('kind') == 'PLANT'):
            del plots[(x, y)]
    # ⭐ 从盘面登记新地块:obs 的 PLANT 格自带 crop / planted_day, 日程可精确编译
    #    (第一版漏了这一步 => 没有任何浇水任务, 14 格 d2 全旱死)
    for y, row in enumerate(tiles):
        for x, t in enumerate(row):
            if isinstance(t, dict) and t.get('kind') == 'PLANT' and (x, y) not in plots:
                c = t.get('crop'); pd = int(t.get('planted_day', day))
                if c in CROPS:
                    sched, ytot, dead = crop_schedule(c, pd, S.get('fert_policy', {}).get(c, True))
                    plots[(x, y)] = dict(crop=c, plant_day=pd, sched=sched, dead=dead)
    for (x, y) in list(animals):
        t = tiles[y][x]
        if not (isinstance(t, dict) and t.get('animal')):
            del animals[(x, y)]
    for y, row in enumerate(tiles):
        for x, t in enumerate(row):
            if isinstance(t, dict):
                k = t.get('kind')
                if k in ('COOP', 'PASTURE'):
                    structs[(x, y)] = k
                    if t.get('animal') and (x, y) not in animals:
                        animals[(x, y)] = dict(kind=t['animal'], placed=day)
                elif (x, y) in structs:
                    del structs[(x, y)]
            elif (x, y) in structs:
                del structs[(x, y)]


def _compile_day(obs, g, day):
    """每天 h0 编译当日例程:市场单 + 各单位任务队列。

    0911 第一版四个结构漏洞(单机 $3.5k,对手 $125k):
      ① d0 把 $2,640 花在 4 只动物 + 7 雇工上 => 全局死亡谷   -> 先种子后动物, 动物按现金与栏位买
      ② 动物只买不建栏 => 牛堆在仓里                                -> 栏免费, 先建后买, 买数 <= 空栏
      ③ 农夫一人伺候全部动物 => 后期喂不过来, 2 天不喂逃跑          -> 动物日课并入全员任务池
      ④ 早期 $100 一份买肥 => 现金被抽干                            -> 肥只在现金充裕时买
    """
    p = obs['player']
    farm = obs['farms'][p]
    priv = obs.get('private') or {}
    shed = priv.get('shed') or {}
    seeds = priv.get('seeds') or {}
    money = farm['money']
    # 施肥价值(引擎):莓 产出前夜 +1 件;瓜 施肥后龄 8 收(不施龄 10), 1 份肥省 2 格·日;麦 +2 件;萝卜 +1 件;番茄 +1 件/次
    # 肥料分配探针 0909:我们给麦施了 73 次(+2 麦 = $50 < 肥价 $60-100)、莓 71 次产出前夜只施了 41 次 ⇒ 按价值定谁施
    _pxn = (obs.get('market') or {}).get('prices') or {}
    _fp = float(_pxn.get('FERTILIZER', 100) or 100)
    S['fert_policy'] = {'STRAWBERRY': True, 'MELON': False, 'TOMATO': float(_pxn.get('TOMATO', 60) or 60) > _fp,   # 瓜:不施肥龄 10 也到 6, 而 fyd=10 ⇒ 施肥纯浪费(0909 产量探针:施肥+龄 8 收 = 0 件)
                        'WHEAT': 2.0 * float(_pxn.get('WHEAT', 25) or 25) > _fp, 'CARROT': float(_pxn.get('CARROT', 35) or 35) > _fp}
    _sync_from_obs(farm, day)
    plots, animals, structs = S['plots'], S['animals'], S['structs']
    n_hands = g.hands_on(day) if day < 29 else max(2, g.hands_p4)
    n_units = 1 + n_hands
    orders = []
    rank_of = {(x, y): i for i, (x, y, r) in enumerate(RANK)}
    avail = available_tiles(g, day)
    # 栏舍预留 = 【按畜群目标数】预留离仓最近的格, 不是整环(队列探针 0909:animal_ring=2 把 NW 最近 8 格全留给
    # 早期只有 3-4 头的畜群, 16 格麦被推到环 3-4, 每单位一天 24 步里 12-16 步在通勤)
    # 预留数 = 现有畜(盘面+仓里)+ 3 天前瞻 − 现有栏;含已种的格(收完不补种, 腾给栏舍)=> 畜群随时间向仓核迁移,
    # 早期只留 3 格, 麦子进环 1-2(队列探针 0909:按赛季目标预留 9 格与 animal_ring=2 一样把麦推到环 3-4)
    n_anim_now = len(animals) + sum(int(shed.get(k, 0)) for k in ANIMAL_DEF)
    want_total = g.cows + g.sheep + g.geese
    # + 现金能买的头数(放畜探针 0909:d0 买 5 头只留 3 格, 之后 5 天栏舍要建在麦地上 => BUILD/PLACE 天天失败, 2 头躺仓)
    n_reserve = max(0, min(want_total, n_anim_now + 3 + int(max(0, money - 800) // 450)) - len(structs))
    reserved = set()
    for (x, y, r) in avail:
        if len(reserved) >= n_reserve:
            break
        if (x, y) in structs or farm['tiles'][y][x] == 'LOCKED':
            continue
        reserved.add((x, y))
    S['reserved'] = reserved
    reserve = g.cash_reserve
    wheat_px = ((obs.get('market') or {}).get('prices') or {}).get('WHEAT', 30) or 30
    cash = money

    # ---- 0) 口粮最先(并排账 0911:牲畜先行的计划把现金花光, 5 头牛 d5 全部饿逃 = $2,000 蒸发) ----
    # 引擎:动物 consecutive_unfed >= 2 逃跑 ⇒ unfed==1 的今天【必须】喂;unfed==0 的现金紧时可跳过一天
    tiles_now = farm['tiles']
    must_feed, may_feed, yield_eve = [], [], set()
    for (x, y) in animals:
        t = tiles_now[y][x]
        if isinstance(t, dict) and t.get('animal'):
            (must_feed if int(t.get('consecutive_unfed', 0)) >= 1 else may_feed).append((x, y))
            fyd, itv = ANIMAL_CYCLE.get(t['animal'], (8, 2))
            since = (day + 1) - int(t.get('placed_day', day)) - fyd     # 引擎 daily_refresh 用 next_day 判产出
            if since >= 0 and since % itv == 0:
                yield_eve.add((x, y))                                   # 今晚结算产出:今天喂+照料才有奖励
    # 喂食策略 = 现金条件化(C 测量 0909:缺口是产能不是砸价 ⇒ 要的是畜群规模;规模卡在早期现金;
    #   r5 d11 前把畜群拉到 17 头时现金只有 $150-1,300, 靠的是缺钱时隔天喂)。
    #   全喂 = 每头每天 1 麦 + CARE(奶 3/周期);精喂 = 必喂 ∪ 产出前夜(奶 2/周期, 口粮与工时省一半, 零逃跑)。
    #   规则:当天口粮全额 + 明日雇工费 ≤ 现金 ⇒ 全喂;否则精喂。pivot 位 2 = 强制精喂(A/B 用)。
    # 引擎(sim.hpp daily_refresh_animals):喂+照料的每一天 pending_care_bonus+1, 产出日若喂了全额兑现
    #   (一头牛首产可到 6 件 ≈ $900);不喂的一天省 $28 却丢 ~1 件产出($160-230)⇒ 只有【买不起】才少喂;
    #   少喂时 必喂 > 产出前夜 > 其余, 按买得起的份数截断(旧「现金紧就只喂必喂+产出前夜」= 每头每天白丢 $150,
    #   肥链探针 0909:d2 现金 $162 够喂 5 头却一头不买, d3 两头饿逃)。pivot 位 2 = 强制精喂(A/B 开关)。
    lean = bool(g.pivot_mode & 4)
    S['lean_today'] = lean
    if lean:
        may_feed = [t for t in may_feed if t in yield_eve]
    else:
        may_feed = sorted(may_feed, key=lambda t: 0 if t in yield_eve else 1)
    n_shed_anim = sum(int(shed.get(k, 0)) for k in ANIMAL_DEF)
    n_anim_total = len(animals) + n_shed_anim
    shed_wheat = int(shed.get('WHEAT', 0))
    # 喂养是维持支出, 不受采购储备(cash_reserve)约束:饿逃一头牛亏 $400-500, 永远比动用储备贵
    # 仓里待放的畜也算口粮(农夫放完当场喂;否则它取麦会抢走"必喂"牛的那几份 => 探针 0911 实锤)
    feed_units = len(must_feed) + n_shed_anim + len(may_feed)
    feed_bought = 0
    short = feed_units - shed_wheat
    if short > 0:
        need_cash = short * wheat_px
        if cash < need_cash:
            # 保命阀:口粮买不起就先卖库存(除麦)。市场按槽序结算, 卖单在前, 现金当步到账, 买单在后能成交。
            px_all = (obs.get('market') or {}).get('prices') or {}
            for it in ('FERTILIZER', 'STRAWBERRY', 'MELON', 'MILK', 'WOOL', 'EGG', 'CARROT', 'TOMATO'):
                have = int(shed.get(it, 0))
                if have <= 0 or cash >= need_cash:
                    continue
                p = max(1, int(px_all.get(it, 1)))
                n = min(have, int((need_cash - cash) // p) + 1)
                orders.append(['SELL', it, int(n)]); cash += n * p
        # 仓位:买入需要 shed_total < 100(sim.hpp:626);先把最大的非麦库存按市价卖掉腾位, 卖单在买单前结算
        shed_room = SHED_CAP - sum(int(v) for v in shed.values())
        if shed_room < short + 2:
            px_all = (obs.get('market') or {}).get('prices') or {}
            for it, have in sorted(((k_, int(v)) for k_, v in shed.items() if k_ in PRODUCTS and k_ != 'WHEAT' and int(v) > 0),
                                   key=lambda kv: -kv[1]):
                if shed_room >= short + 2:
                    break
                n = min(have, short + 2 - shed_room)
                orders.append(['SELL', it, int(n)]); cash += n * max(1, int(px_all.get(it, 1))); shed_room += n
        k = min(int(short), max(0, int(cash // max(1, wheat_px))))
        if k > 0:
            orders.append(['BUY_PRODUCT', 'WHEAT', k]); cash -= k * wheat_px; feed_bought = k
    n_may = max(0, shed_wheat + feed_bought - len(must_feed) - n_shed_anim)      # 买到多少喂多少
    feed_set = set(must_feed) | set(may_feed[:n_may])
    feed_units = len(must_feed) + n_shed_anim + min(n_may, len(may_feed))
    if os.environ.get('VR2_DEBUG'):
        print('[compile d%d] money %.0f 畜 %d 仓畜 %d must %d may %d 麦价 %s 仓麦 %d feed_units %d 买 %d'
              % (day, money, len(animals), n_anim_total - len(animals), len(must_feed), len(may_feed),
                 wheat_px, shed_wheat, feed_units, feed_bought), flush=True)

    # ---- 1) 雇工 / 买地(现金付不起全额雇工就少雇;按当日工作量封顶) ----
    # 工作量估计:既有地块今日动作 + 畜日课 + 计划新种(用基因组雇工数估上限);每人一天约 18 步有效
    # (队列探针 0909:5 个雇工各分 3 格, 通勤占一天 12-16 步 —— 人多而每人活少是走路税的第一来源)
    est = sum(2 + len(pl['sched'].get(day, [])) for pl in plots.values() if pl['sched'].get(day))
    est += len(animals) * 6 + n_shed_anim * 8
    est += min(4 * (1 + n_hands), 30) * 3 if day <= g.seed_stop_day else 0
    need_hands = max(1, int((est + 17) // 18) - 1)
    n_hands = min(n_hands, need_hands) if day < 29 else n_hands
    while n_hands > 0 and sum(_fib(k) for k in range(n_hands)) > cash:
        n_hands -= 1
    n_units = 1 + n_hands
    cash -= sum(_fib(k) for k in range(n_hands))
    for _ in range(n_hands):
        orders.append(['HIRE'])
    # 偿付规则(doctrine 四·2「次日雇佣金必须圈存」):增长支出(地/种/畜)只能动【储备之外】的钱,
    # 储备 = 基因组储备 + 明日雇工费 + 2 天口粮。否则 d8 现金 $11 买不起口粮, 3 头牛饿逃(探针 0911)。
    tomorrow_hands = g.hands_on(min(29, day + 1))
    hires_tomorrow = sum(_fib(k) for k in range(tomorrow_hands))
    reserve = g.cash_reserve + hires_tomorrow + 2 * wheat_px * (n_anim_total + 1)
    od = quad_open_day(g)
    nq = len(farm.get('unlocked_quadrants') or [])
    # 买地用轻储备(基因组储备 + 明日雇工费):口粮由每天最先买的那道阀 + 4 天麦子留存保护;
    # 用含口粮的重储备时 NE 从 d3 拖到 d12, 瓜/莓晚了 7 天(并排账 0911)
    land_reserve = g.cash_reserve + sum(_fib(k) for k in range(g.hands_on(min(29, day + 1))))
    for q in (1, 2):
        if day >= od[q] and q not in S['bought_land'] and nq <= q:
            price = (1000, 2000)[q - 1]
            if cash - price >= land_reserve:
                orders.append(['BUY_LAND']); S['bought_land'].add(q); cash -= price

    # ---- 2)/3) 种植 与 畜群:花钱顺序由基因组决定(pivot_mode 位 1 = 牲畜先于种子) ----
    # 并排账(0911 vs r5):r5 先牲畜(d2 5 只)、再便宜种子(瓜/麦)、贵种子(莓 $100)d5-d11 逐步上;
    # 我先前写死「地→种子→动物」, crop_inner=STRAWBERRY 时 16 颗莓种先吃掉 $1,600, 动物永远买不起。
    # A-9(加法式):在日程之外, 按盘面状态补上【漏收】与【必浇】(生命周期账本 0909:每局 58 麦/8 瓜/20 莓死于漏收漏浇, r5 只死 2 株)
    pending_harvest = set()
    for _tile, _pl in plots.items():
        _t = tiles_now[_tile[1]][_tile[0]]
        if not (isinstance(_t, dict) and _t.get('kind') == 'PLANT'):
            continue
        _cd = CROPS[_pl['crop']]; _age = day - int(_t.get('planted_day', _pl['plant_day'])); _y = int(_t.get('yield_units', 0))
        if _y > 0 and _age >= _cd['fyd'] and (_cd['ongoing'] or _y >= _cd['max_yield'] or _age >= _cd['myd']):
            pending_harvest.add(_tile)
    plant_plan = []
    build = []
    replant = {}                                          # tile -> crop:今天收完当场种回
    want = {'COW': g.cows, 'SHEEP': g.sheep, 'GOOSE': g.geese}
    have = collections.Counter(a['kind'] for a in animals.values())
    in_shed = {k: int(shed.get(k, 0)) for k in want}
    free_struct = {k: [t for t, s in structs.items() if s == k and t not in animals]
                   for k in ('COOP', 'PASTURE')}
    state = {'cash': cash}

    def do_seeds():
        nonlocal plant_plan
        target = _target_tiles(g, obs, day)
        planted = collections.Counter(pl['crop'] for pl in plots.values())
        pp = []
        if day <= g.seed_stop_day:
            tiles = farm['tiles']
            free = []
            for (x, y, r) in avail:
                if (x, y) in reserved or (x, y) in plots or (x, y) in structs:
                    continue
                t = tiles[y][x]
                if t is None:
                    free.append(((x, y), False))
                elif isinstance(t, dict) and t.get('kind') == 'WEED':
                    free.append(((x, y), True))
            taken = set()
            for c in ((g.crop_inner,) + tuple(x for x in ('CARROT', 'TOMATO') if target.get(x, 0) > 0) + (g.crop_mid, g.crop_outer)):
                if day + _season_len(c) > 29:
                    continue
                n_now = planted[c]
                for t, dg in free:
                    if n_now >= target.get(c, 0):
                        break
                    if t in taken:
                        continue
                    taken.add(t); pp.append((t, c, dg)); n_now += 1
            if (g.pivot_mode & 1) and day + 4 <= 29:
                for t, dg in free:
                    if t not in taken:
                        taken.add(t); pp.append((t, 'WHEAT', dg))
        # 当日补种:今天要收的非 ongoing 地块, 收完立刻在原格种回去(否则空 1 天 = 5 天周期的 20% 地时白扔;
        # r5 PLANT 249 / HARVEST 466 vs 我们 132 / 349 的差, 一半来自这里)
        for tile, pl in plots.items():
            if tile in reserved:
                continue                                  # 预留给栏舍的近格:收完不补种, 腾出来建栏(畜群向仓核迁移)
            if (('HARVEST' in pl['sched'].get(day, [])) or tile in pending_harvest) and not CROPS[pl['crop']]['ongoing']:
                c = pl['crop']
                if day + _season_len(c) > 29:
                    c = 'WHEAT' if day + 4 <= 29 else None
                if c:
                    replant[tile] = c
        pp = [(t, c, False) for t, c in replant.items()] + pp      # 补种最优先(地已在手, 不用走路找)
        pp = pp[:max(0, n_units * 4) + len(replant)]
        pp.sort(key=lambda pc: CROPS[pc[1]]['seed'])          # 现金紧时先便宜的
        kept = []; need_seed = collections.Counter()
        have_seed = collections.Counter({k: int(v) for k, v in seeds.items()})
        for tile, c, dg in pp:
            if have_seed[c] > 0:
                have_seed[c] -= 1; kept.append((tile, c, dg)); continue
            cost = CROPS[c]['seed']
            if state['cash'] - cost >= (reserve if (g.seed_gate and cost > 20) else reserve * 0.3):   # seed_gate=1:贵种子不许动储备(活体探针 0909:莓优先 d0 花到 $96 ⇒ 全场死)
                state['cash'] -= cost; need_seed[c] += 1; kept.append((tile, c, dg))
        plant_plan = kept
        for c, n in need_seed.items():
            orders.append(['BUY_SEED', c, int(n)])

    def do_animals():
        nonlocal build
        need_struct = {'PASTURE': 0, 'COOP': 0}
        for k in want:
            need_struct[ANIMAL_DEF[k][0]] += max(0, want[k] - have[k])
        # 只在【现在就空】(None)或杂草(先 DIG)的预留格上建栏;种着庄稼/LOCKED 的格 BUILD 会被引擎静默拒绝
        # (放畜探针 0909:d1-d6 每天 3-7 次 BUILD 全失败, 农夫抱着羊走到没建成的栏 PLACE 也失败, 2 头羊躺仓 5 天)
        ring_tiles = []
        for (x, y, r) in avail:
            if (x, y) not in reserved or (x, y) in structs:
                continue
            t = farm['tiles'][y][x]
            if t is None:
                ring_tiles.append(((x, y), False))
            elif isinstance(t, dict) and t.get('kind') == 'WEED':
                ring_tiles.append(((x, y), True))
        for st in ('PASTURE', 'COOP'):
            short = need_struct[st] - len(free_struct[st])        # 仓里的畜也要栏(旧版把它们减掉 => 栏永远少建)
            for _ in range(max(0, min(short, 8))):
                if not ring_tiles: break
                tile, dg = ring_tiles.pop(0)
                build.append((tile, st, dg))
        slots = {st: len(free_struct[st]) + sum(1 for _t, s, _d in build if s == st) for st in ('PASTURE', 'COOP')}
        bought = {'PASTURE': 0, 'COOP': 0}                    # 栏位跨畜种共享(旧版每种各数一遍 => 3 栏买 5 头)
        herd_end = g.p2_end + 4
        if day <= herd_end:
            for k in ('COW', 'SHEEP', 'GOOSE'):
                st = ANIMAL_DEF[k][0]
                need = want[k] - have[k] - in_shed[k]
                n_buy = 0
                while need > 0 and slots[st] - in_shed_count(in_shed, st) - bought[st] > 0:
                    cost = ANIMAL_DEF[k][1]
                    # 跑道 = 买后全部畜(含仓里)× runway 天口粮 × 1.2(买麦抬价:d0 报价 $25, 成交 $28-30)+ 明日雇工费
                    # (肥链探针 0909:d0 按 $26 算跑道买 6 头剩 $336, 首笔肥款 d3 才到, d3 夜 2 头饿逃)
                    n_after = n_anim_total + bought['PASTURE'] + bought['COOP'] + 1
                    gate = (g.cash_reserve + (hires_tomorrow if g.anim_hire_reserve else 0)
                            + g.anim_runway * 1.2 * wheat_px * n_after)
                    if state['cash'] - cost < gate:
                        break
                    state['cash'] -= cost; n_buy += 1; need -= 1; bought[st] += 1
                if n_buy:
                    orders.append(['BUY_ANIMAL', k, n_buy])

    if g.pivot_mode & 2:
        do_animals(); do_seeds()
    else:
        do_seeds(); do_animals()
    cash = state['cash']
    n_anim = len(animals) + sum(in_shed.values())
    S['n_anim'] = n_anim
    # 明日口粮跑道(今日必喂已在最前面买):现金充裕时补到 2 天
    runway = n_anim * 2 - shed_wheat - feed_bought
    if runway > 0 and n_anim and cash - runway * wheat_px >= reserve * 2:
        orders.append(['BUY_PRODUCT', 'WHEAT', int(runway)]); cash -= runway * wheat_px
    # 肥:今日要施的格数 − 仓存;只在现金充裕时买(动物每天自产 1 份, 中期起够用)
    fert_today = sum(1 for pl in plots.values() if 'FERTILIZE' in pl['sched'].get(day, []))
    fert_tmrw = sum(1 for pl in plots.values() if 'FERTILIZE' in pl['sched'].get(day + 1, []))
    fert_valuable = sum(1 for pl in plots.values() if 'FERTILIZE' in pl['sched'].get(day, []) and pl['crop'] != 'WHEAT')
    S['fert_today'] = fert_today + fert_tmrw                     # 卖肥时留今明两天的计划量
    fert_px_now = float(((obs.get('market') or {}).get('prices') or {}).get('FERTILIZER', 100) or 100)
    fert_short = fert_valuable - int(shed.get('FERTILIZER', 0))  # 只为莓/瓜/萝卜/番茄买肥(麦的施肥只用自产的余量)
    if fert_short > 0 and cash - fert_short * fert_px_now >= reserve:
        orders.append(['BUY_PRODUCT', 'FERTILIZER', int(fert_short)]); cash -= fert_short * fert_px_now
    fert_bought_today = max(0, min(fert_short, int(cash // max(1.0, fert_px_now)))) if fert_short > 0 else 0

    # ---- 4) 任务池(作物 + 动物日课, 全员分配) ----
    # 优先级(工时不够时后面的先丢):0 动物喂食/收产/收肥 · 1 既有地块的浇水/收获/施肥 · 2 新种 · 3 建栏
    # (第一版按环号排, 工时溢出时保命浇水被新种挤掉 => 杂草 2 → 23, 瓜整批旱死)
    # 放畜(农夫专职, 每只一趟):栏 = 现有空栏 + 今日新建;新建栏若今天就要放畜, 由农夫自己【先建后放】
    # (旧版建栏交给雇工、放畜交给农夫, 谁先到没保证 => PLACE 落在没建成的格上失败, 畜被抱回仓)
    build_map = {t: (st, dg) for t, st, dg in build}
    fs = {st: list(free_struct[st]) + [t for t, s, _d in build if s == st] for st in ('PASTURE', 'COOP')}
    # A-19b:当天 h0 买的畜 h1 就在仓里 —— 当天就放(r5 d0 h3-h8 全部放完;我们此前 d1-d3 才放, 6 头牛白躺 1-2 天 = 每天少 6 份肥 + 照料)
    bought_today = collections.Counter()
    for _o in orders:
        if _o and _o[0] == 'BUY_ANIMAL' and len(_o) > 2:
            bought_today[_o[1]] += int(_o[2])
    if sum(bought_today.values()) > 0:
        orders.append(['BUY_PRODUCT', 'WHEAT', int(sum(bought_today.values()))])     # 当天放的畜当天喂一口(照料奖励从 d0 起记)
    place_jobs = []
    for k in ('COW', 'SHEEP', 'GOOSE'):
        for _ in range(in_shed[k] + bought_today[k]):
            st = ANIMAL_DEF[k][0]
            if fs[st]:
                place_jobs.append((k, fs[st].pop(0)))
    farmer_builds = {t for _k, t in place_jobs if t in build_map}
    tasks = []
    kept_replant = {t: c for t, c, _d in plant_plan if t in replant}     # 现金裁剪后真正保留的补种
    fert_avail = int(shed.get('FERTILIZER', 0)) + fert_bought_today
    fert_rank = {'STRAWBERRY': 0, 'MELON': 1, 'CARROT': 2, 'TOMATO': 2, 'WHEAT': 3}
    for tile, pl in sorted(plots.items(), key=lambda kv: fert_rank.get(kv[1]['crop'], 9)):
        ops = ['WATER' if o == 'WATER_KEEPALIVE' else o for o in pl['sched'].get(day, [])]
        t_p = tiles_now[tile[1]][tile[0]]
        must_water = False
        if isinstance(t_p, dict) and t_p.get('kind') == 'PLANT':
            cd_p = CROPS[pl['crop']]; age_p = day - int(t_p.get('planted_day', pl['plant_day'])); y_p = int(t_p.get('yield_units', 0))
            if t_p.get('watered_today'):
                ops = [o for o in ops if o != 'WATER']
            elif int(t_p.get('consecutive_unwatered', 0)) >= 1 and 'WATER' not in ops:
                ops.insert(0, 'WATER'); must_water = True           # 昨天没浇:今晚 dry=2 就变杂草(sim.hpp daily_refresh_plants)
            if tile in pending_harvest and 'HARVEST' not in ops:
                if (not cd_p['ongoing']) and (cd_p['myd'] + 1) // 2 <= age_p <= cd_p['myd'] and y_p < cd_p['max_yield'] and 'WATER' not in ops and not t_p.get('watered_today'):
                    ops.append('WATER')                              # 窗口日浇水当场加产量(OP_WATER), 收前先浇
                ops.append('HARVEST')                                # 漏收补上(非 ongoing 到硬寿命前, ongoing 有存货就收)
            if 'FERTILIZE' in ops and int(t_p.get('fertilized_until_day', -1)) >= day:
                ops = [o for o in ops if o != 'FERTILIZE']            # 已在肥效期内, 不重复施
        if 'FERTILIZE' in ops:
            if fert_avail > 0:
                fert_avail -= 1
            else:
                ops = [o for o in ops if o != 'FERTILIZE']
        if tile in kept_replant and 'HARVEST' in ops:
            ops = ops + ['PLANT:' + kept_replant[tile], 'WATER']         # 同格连做:收 → 种 → 浇
        if ops:
            # 价值分桶(工时不够时丢的是低价值任务, 不再是远的任务):0 = 收获/莓产出前夜肥/瓜窗口水/保命(存量大);1 = 麦窗口水肥;2 = 其余
            # (丢任务探针 0909:d15-27 每天丢 5-17 个, 其中 22 个是莓产出前夜 W+F(+1 件 $150-200), 而近环麦的 +1 件 $30 全做了)
            raw = pl['sched'].get(day, [])
            crop = pl['crop']; pxc = float(_pxn.get(crop, CROPS[crop].get('base', 30)) or 30)
            if 'HARVEST' in ops:
                val = 400.0
            elif 'FERTILIZE' in ops:
                val = pxc * (2 if crop == 'WHEAT' else 1)
            elif 'WATER_KEEPALIVE' in raw or must_water:
                fut = sum(1 for d2, o2 in pl['sched'].items() if d2 > day and 'HARVEST' in o2)
                val = fut * (2 if crop == 'STRAWBERRY' else 1) * pxc if CROPS[crop]['ongoing'] else pl.get('ytot', 4) * pxc
            else:
                val = pxc                                                    # 窗口内浇水 = +1 件
            bucket = 0 if val >= 150 else 1 if val >= 50 else 2
            tasks.append((1, rank_of.get(tile, 999) + 1000 * bucket, tile, ops, val))
    for tile, c, dg in plant_plan:
        if tile in kept_replant:
            continue                                                     # 已并入收获任务
        tasks.append((2, rank_of.get(tile, 999), tile, (['DIG'] if dg else []) + ['PLANT:' + c, 'WATER'], 100.0))
    for tile, st, dg in build:
        if tile in farmer_builds:
            continue                                                     # 农夫放畜时顺手建
        tasks.append((3, rank_of.get(tile, 999), tile, (['DIG'] if dg else []) + ['BUILD_' + st], 50.0))
    for tile, a in animals.items():
        # A-1(0909 晚):畜只在有产出的日子收。观测里有 yield_units(牛两天一产、羊三天一产, 天天收 = 每头每天白花 ~0.6 步;
        #   活体账本:我方 HARVEST 447 次只换 874 件, r5 466 次换 1,760 件)。肥每晚必有, COLLECT 天天做。
        t_a = tiles_now[tile[1]][tile[0]]
        has_yield = isinstance(t_a, dict) and int(t_a.get('yield_units', 0)) > 0
        harv = ['HARVEST'] if has_yield else []
        if tile in feed_set:
            pr = 0 if tile in must_feed else 1
            tasks.append((pr, rank_of.get(tile, 999), tile, ['FEED', 'CARE', 'COLLECT_FERTILIZER'] + harv, 400.0))
        else:                                             # 今天不喂:收肥(+收产);照料只在喂的日子才有奖励
            ops = ['COLLECT_FERTILIZER'] + harv
            tasks.append((1, rank_of.get(tile, 999), tile, ops, 300.0))
    # ③ 收获先行:同一优先级内, 含 HARVEST 的任务排在前面 ⇒ 收获物早入仓、当天卖、h12 二次编译时现金已到账
    #   (现金周转探针 0909:d4 收 79 麦当天只卖 5, 因为收获散在全天、DROP 落在 ~h20)
    tasks.sort(key=lambda t: (t[0], 0 if 'HARVEST' in t[3] else 1, t[1] // 1000, -t[4], t[1] % 1000))   # A-19a:同桶内价值降序(瓜逐株 0909:第二批瓜窗口水被日满截掉 ⇒ 晚收/旱死)
    S['dropped_today'] = 0

    # ---- 5) 派工:最省负载优先, 全员(含农夫)参与 ----
    # 预算口径(第一版漏了三项 => 队尾任务天天被挤掉, 地块隔天旱死):
    #   雇工 h1 出生(−1) · 取料每种 1 步(在出生的仓门格上, 0 走路) · 收工回仓 = 末格环号 + DROP 1 步
    units = list(range(n_units))
    queues = {i: [] for i in units}
    used = {i: (0 if i == 0 else 1) for i in units}
    cur_pos = {i: CORE[0] for i in units}
    fert_pick = collections.Counter(); feed_pick = collections.Counter()
    carry = collections.Counter()                     # 各单位预计携带的收获件数(触发日内回仓)
    # 农夫 h0 第一步必须空转:h0 下的买单要到 h1 才入仓, h0 就 PICKUP 会取到 0(雇工 h1 才出生所以没这个坑)
    queues[0].append(('PASS', None, None, 0))
    used[0] += 1
    # 当天新放的畜要当天喂(h0 编译时它们还在仓里, 不在 animals 里 ⇒ 第一版从不喂当天放的牛, 次日即成"必喂", 再漏一次就逃)
    # 放畜分摊给 农夫 + 雇工(雇工 h1 在仓门格出生, 畜 h1 已入仓):每单位一趟 取麦 → 取畜 → 走 → (建栏) → 放 → 喂 → 照料
    if place_jobs:
        per_unit = {i: [] for i in units}
        for j, job in enumerate(place_jobs):
            per_unit[units[j % len(units)]].append(job)
        for i in units:
            if not per_unit[i]:
                continue
            seq = [('PICKUP', None, 'WHEAT', len(per_unit[i]))]
            cost = 1
            for k, tile in per_unit[i]:
                pre = []
                if tile in build_map:
                    st, dg = build_map[tile]
                    pre = ([('DIG', tile, None, 0)] if dg else []) + [('BUILD_' + st, tile, None, 0)]
                seq += [('PICKUP', None, k, 1), ('GO', tile, None, 0)] + pre + [('PLACE', tile, k, 1), ('FEED', tile, None, 0), ('CARE', tile, None, 0)]
                cost += 2 * _ring(tile) + 4 + len(pre)
            queues[i] += seq
            used[i] += cost
            cur_pos[i] = per_unit[i][-1][1]
    # 分区派工:任务已按 (优先级, 环序) 排好 = 从仓向外的螺旋;顺序填满一个单位再换下一个,
    # 每个单位拿到的就是螺旋上一段连续的格(= L1 的 zone)。"最省完成时间"会让人在三个象限间来回跑。
    DAY_H = 24
    ui = 0
    # A-10 阶段 1:按价值序选出今天做得完的任务集(每任务 = 动作数 + 1.5 步走路估计);选不上的丢弃(计数)
    cap = sum(DAY_H - used[i] for i in units) - sum(1 for i in units if i != 0)   # 各单位取料 1 步
    chosen = []; acc = 0.0
    for _prio, _rk, tile, ops, _val in tasks:
        cost = len(ops) + 1.5
        if acc + cost <= cap:
            chosen.append((tile, ops, _rk // 1000)); acc += cost              # 记下价值桶
        else:
            S['dropped_today'] += 1; S['dropped_total'] = S.get('dropped_total', 0) + 1
            if os.environ.get('VR2_DEBUG_Q'):
                print('[drop d%d] 环%d %s' % (day, _ring(tile), '+'.join(o[:1] for o in ops)), flush=True)
    # 阶段 2:按蛇形序派工 —— 必喂畜最先(它们在仓边, 蛇形首段), 其余按路由序, 连续填满一个单位再换下一个
    # A-17:阶段 2 分两遍 —— 先把桶 0(收获 / 莓前夜 / 大存量保命)按蛇形序派完, 再用剩余预算派桶 1-2;
    #   (A-10 单遍蛇形序的尾巴 = SW 远角, 装不下就盲丢:逐株追踪 0909 四株莓在 (1-4,8-9) 两天没浇旱死、八株第 4 次产出 d27 没人收)
    chosen.sort(key=lambda tp: (0 if 'FEED' in tp[1] else 1, 0 if tp[2] == 0 else 1, SNAKE.get(tp[0], 999)))
    for tile, ops, _b in chosen:
        best = None; best_fin = None
        tries = 0
        while tries < len(units):
            i = units[(ui + tries) % len(units)]
            picks = (1 if (feed_pick[i] or 'FEED' in ops) else 0) + (1 if (fert_pick[i] or 'FERTILIZE' in ops) else 0)
            fin = used[i] + _dist(cur_pos[i], tile) + len(ops)
            total = fin + picks + _ring(tile) + 1          # + 取料 + 回仓 + DROP
            if total <= DAY_H:
                best, best_fin = i, fin; ui = (ui + tries) % len(units)
                break
            tries += 1
        if best is None:
            S['dropped_today'] += 1                     # 今日无人有余量 => 丢弃(诊断用计数)
            S['dropped_total'] = S.get('dropped_total', 0) + 1
            if os.environ.get('VR2_DEBUG_Q'):
                print('[drop d%d] 环%d %s' % (day, _ring(tile), '+'.join(o[:1] for o in ops)), flush=True)
            continue
        i = best
        if 'FERTILIZE' in ops: fert_pick[i] += 1
        if 'FEED' in ops: feed_pick[i] += 1
        queues[i].append(('GO', tile, None, 0))
        for o in ops:
            queues[i].append((o, tile, None, 0))
        used[i] = best_fin
        cur_pos[i] = tile
        # ③ (a) 日内回仓:按【预计携带量】触发 —— 任务做完(含同格补种)后携带 ≥12 件就回仓 DROP, 往返计入预算
        #   (第一版把 DROP 插在 HARVEST 动作之后, 切断了同格「收→种→浇」且没算预算 => A/B −$26k)
        # A-20:收肥也算携带(1 份 = $85-100, 早期是全部现金流);仓边(环 ≤1)的单位携带 ≥4 件就顺手回仓 —— 肥当天卖出而不是过夜
        #   (现金流探针 0909 A19b:牛 d0 放好, 肥 d1 收到手却 d2 才卖;r5 d1 就卖肥。回仓成本环 1 = 2 步)
        nh = sum(1 for o in ops if o == 'HARVEST'); nk = sum(1 for o in ops if o == 'COLLECT_FERTILIZER')
        if nh or nk:
            carry[i] += 4 * nh + nk
            if carry[i] >= g.carry_drop or (carry[i] >= 4 and _ring(tile) <= 1):
                queues[i].append(('DROP', None, None, 0))
                used[i] += _ring(tile) + 1
                cur_pos[i] = _nearest_shed(tile)
                carry[i] = 0
    # 填满空转(劳动探针 0911:我方 27.8% 步数在 PASS, r5 8%;每单位日生产性 6.6 vs 10.6):
    # 有余量的单位去做今天没排但有价值的活 —— ① 补浇濒危地块(昨天没浇的) ② 给其余地块上保险水 ③ 挖空地上的草
    sched_today = set(t for _p, _r, t, *_rest in tasks)
    fill = []
    for (x, y), pl in plots.items():
        if (x, y) in sched_today:
            continue
        t = tiles_now[y][x]
        if isinstance(t, dict) and t.get('kind') == 'PLANT':
            risk = int(t.get('consecutive_unwatered', 0))
            if risk >= 1:                                       # 只补濒危的;远处"保险水"= 纯走路(劳动探针 0909:空转→走路, 钱不变)
                fill.append((0, rank_of.get((x, y), 999), (x, y), ['WATER']))
    planned = set(t for t, _c, _d in plant_plan)
    for (x, y, r) in avail:
        t = tiles_now[y][x]
        if isinstance(t, dict) and t.get('kind') == 'WEED' and (x, y) not in planned and (x, y) not in reserved:
            fill.append((2, rank_of.get((x, y), 999), (x, y), ['DIG']))
    fill.sort()
    for _p, _r, tile, ops in fill:
        best = None; best_fin = None
        for i in units:
            picks = (1 if feed_pick[i] else 0) + (1 if fert_pick[i] else 0)
            fin = used[i] + _dist(cur_pos[i], tile) + len(ops)
            if fin + picks + _ring(tile) + 1 <= DAY_H and (best_fin is None or fin < best_fin):
                best, best_fin = i, fin
        if best is None:
            continue
        i = best
        queues[i].append(('GO', tile, None, 0))
        for o in ops:
            queues[i].append((o, tile, None, 0))
        used[i] = best_fin; cur_pos[i] = tile
    # ③ 日内周转 (a):收完立刻回仓 —— 最后一个含 HARVEST 的任务后插一次 DROP, 收获物当天入仓当天可卖
    #   (现金周转探针 0909:收获 ~h10、日终 DROP ~h22、次日才卖、再次日 h0 才买种 ⇒ d1-d14 仓内过夜市值占流动资本 40-90%)
    for i in units:
        pre = []
        if feed_pick[i]:
            pre.append(('PICKUP', None, 'WHEAT', feed_pick[i]))
        if fert_pick[i]:
            pre.append(('PICKUP', None, 'FERTILIZER', fert_pick[i]))
        if queues[i]:
            # 农夫的取畜/放畜在最前, 其余单位先取料
            queues[i] = pre + queues[i]
            queues[i] += [('DROP', None, None, 0)]
    # 引擎:DROP 倒空【全部】手持(含为 FEED/FERTILIZE 取的麦/肥)⇒ 日内回仓若发生在最后一次 FEED/FERTILIZE 之前, 后面的喂/施全部空手 no-op
    # (活体 16 种子 0909:回仓阈值 12→8→4 时我方钱 $48k→$40k→$27k, 畜群饿逃)。规则:最后一次 FEED/FERTILIZE 之前的 DROP 一律删掉。
    for i in units:
        q = queues[i]
        last_need = max([k for k, it in enumerate(q) if it[0] in ('FEED', 'FERTILIZE')] or [-1])
        if last_need >= 0:
            queues[i] = [it for k, it in enumerate(q) if not (it[0] == 'DROP' and k < last_need)]
    if os.environ.get('VR2_DEBUG_Q'):
        for i in units:
            print('[queue d%d u%d] %s' % (day, i, ' '.join(
                (it[0][:1] if it[0] not in ('GO',) else '>') for it in queues[i])), flush=True)
    S['queues'] = queues
    S['orders_pending'] = orders
    S['today'] = day
    S['ref_px'] = S['ref_px'] or dict((obs.get('market') or {}).get('prices') or {})


def in_shed_count(in_shed, st):
    return sum(v for k, v in in_shed.items() if ANIMAL_DEF[k][0] == st)


def _fib(n):
    a, b = 1, 1
    for _ in range(n):
        a, b = b, a + b
    return a


# ---------------------------------------------------------------- ③ 日内二次编译 (b)
def _compile_midday(obs, g, day, hour):
    """h12 用【当天已到账】的现金再买一轮种子并当天种下 —— 把「收获→再投资」的滞后从 1-2 天压到 0。
    只做种植(与畜);不动既有队列, 只往余量最多的单位后面追加。新种下的地块次日 h0 由 _sync_from_obs 从盘面登记。"""
    if day > g.seed_stop_day or day + 4 > 29:
        return
    p = obs['player']
    farm = obs['farms'][p]
    priv = obs.get('private') or {}
    shed = priv.get('shed') or {}
    seeds = priv.get('seeds') or {}
    money = farm['money']
    tiles = farm['tiles']
    _sync_from_obs(farm, day)                      # 今早收完变空的格要从 plots 里退出, 才能当天补种
    plots, structs = S['plots'], S['structs']
    queues = S['queues']
    wheat_px = ((obs.get('market') or {}).get('prices') or {}).get('WHEAT', 30) or 30
    n_anim = S.get('n_anim', 0)
    reserve = g.cash_reserve + sum(_fib(k) for k in range(g.hands_on(min(29, day + 1)))) + wheat_px * (n_anim + 1)
    cash = money - reserve
    if cash < 20:
        return
    # 已被队列盯上的格
    targeted = set()
    for q in queues.values():
        for it in q:
            if it[1] is not None:
                targeted.add(it[1])
    avail = available_tiles(g, day)
    reserved = S.get('reserved', set())
    free = []
    for (x, y, r) in avail:
        if (x, y) in reserved or (x, y) in plots or (x, y) in structs or (x, y) in targeted:
            continue
        t = tiles[y][x]
        if t is None:
            free.append(((x, y), False))
        elif isinstance(t, dict) and t.get('kind') == 'WEED':
            free.append(((x, y), True))
    if not free:
        return
    target = _target_tiles(g)
    planted = collections.Counter(pl['crop'] for pl in plots.values())
    for q in queues.values():
        for it in q:
            if it[0].startswith('PLANT:'):
                planted[it[0].split(':', 1)[1]] += 1
    # 余量:每单位剩余小时 − 队列长度 − 回仓;每种一格要 走 + (DIG) + PLANT + WATER
    hours_left = 24 - hour - 1
    units = sorted(queues, key=lambda i: len(queues[i]))
    slack = {i: max(0, hours_left - len(queues[i]) - 2) for i in units}
    plan = []
    taken = set()
    for c in (g.crop_inner, g.crop_mid, g.crop_outer, 'WHEAT'):
        if day + _season_len(c) > 29:
            continue
        n_now = planted[c]
        for t, dg in free:
            if c != 'WHEAT' and n_now >= target.get(c, 0):
                break
            if t in taken:
                continue
            taken.add(t); plan.append((t, c, dg)); n_now += 1
    if not plan:
        return
    plan.sort(key=lambda pc: CROPS[pc[1]]['seed'])
    have_seed = collections.Counter({k: int(v) for k, v in seeds.items()})
    need_seed = collections.Counter(); kept = []
    for t, c, dg in plan:
        if have_seed[c] > 0:
            have_seed[c] -= 1; kept.append((t, c, dg)); continue
        cost = CROPS[c]['seed']
        if cash - cost < 0:
            continue
        cash -= cost; need_seed[c] += 1; kept.append((t, c, dg))
    # 派给有余量的单位(同样的口径:走路 + 动作 + 回仓环号)
    pos = {0: tuple(farm['farmer'])}
    for k, hp in enumerate(farm.get('hands') or []):
        pos[k + 1] = tuple(hp)
    added = collections.Counter()
    n_added = 0
    for t, c, dg in kept:
        best = None; best_cost = None
        for i in units:
            if i not in pos:
                continue
            ops = (['DIG'] if dg else []) + ['PLANT:' + c, 'WATER']
            cost = _dist(pos[i], t) + len(ops) + _ring(t) + 1
            if cost <= slack[i] and (best_cost is None or cost < best_cost):
                best, best_cost = i, cost
        if best is None:
            continue
        ops = (['DIG'] if dg else []) + ['PLANT:' + c, 'WATER']
        # 追加到该单位队尾的 DROP 之前(队尾若是 DROP 则插在它前面)
        q = queues[best]
        ins = len(q) - 1 if (q and q[-1][0] == 'DROP') else len(q)
        q[ins:ins] = [('GO', t, None, 0)] + [(o, t, None, 0) for o in ops]
        slack[best] -= best_cost; pos[best] = t
        added[c] += 1; n_added += 1
    # 只买真正派出去的那部分种子
    orders = []
    for c, n in need_seed.items():
        k = min(n, added[c])
        if k > 0:
            orders.append(['BUY_SEED', c, int(k)])
    if orders:
        S['orders_pending'] = orders + S['orders_pending']
    if os.environ.get('VR2_DEBUG') and n_added:
        print('[midday d%d h%d] 现金 %.0f 追加种植 %s' % (day, hour, money, dict(added)), flush=True)


# ---------------------------------------------------------------- L3 市场壳
SHED_CAP = 100      # sim.hpp:152 shed_capacity;满仓时 BUY_PRODUCT 被拒(L626)、DROP 溢出直接丢弃(规则原文)


def _sell_orders(obs, g, day, hour, room):
    priv = obs.get('private') or {}
    shed = priv.get('shed') or {}
    px = (obs.get('market') or {}).get('prices') or {}
    ref = S['ref_px'] or px
    fk = {'MILK': g.floor_k_milk, 'WOOL': g.floor_k_wool, 'STRAWBERRY': g.floor_k_straw,
          'MELON': g.floor_k_melon, 'WHEAT': g.floor_k_wheat, 'EGG': g.floor_k_egg,
          'CARROT': 0.3, 'TOMATO': 0.3, 'FERTILIZER': g.floor_k_fert}
    out = []
    n_anim = S.get('n_anim', len(S['animals']))         # 第一版只数已放置的 => d1 把饲料卖了, 动物饿逃
    # 仓是 100 格缓冲区(肥链探针 0909 种子 17724931:d24 起仓满 => 买麦 22 份一份都进不来, 11 头畜 d27-28 全部饿逃,
    # 同时每天收获的奶/毛 DROP 溢出被丢弃)。仓存 > 60 时地板失效(能卖就卖), > 85 时连麦子的留存也只留 1 天。
    total = sum(int(v) for v in shed.values())
    crowded = total > 60
    packed = total > 85
    inv = (obs.get('market') or {}).get('inventory') or {}
    for it in PRODUCTS:
        have = int(shed.get(it, 0))
        if it == 'WHEAT':
            have -= n_anim * (1 if packed else 4 if not crowded else 2)   # 留 4 天饲料(2 天时 d8 断粮, 3 头牛饿逃)
        if it == 'FERTILIZER':
            # fert_hold>=0: 固定留 N 份(旧 6, 即 d6 才开卖);-1: 只留今日施肥所需 + 2(现金流探针 0909:r5 d1 起卖肥 @ $95-100)
            have -= (S.get('fert_today', 0) + 2) if g.fert_hold < 0 else g.fert_hold
        if have <= 0:
            continue
        endgame = (day >= 28)
        if endgame or packed:
            n = have
        else:
            # 地板 = k × base(d0 报价恰为 base);允许量 = 库存到地板之间的空间(市场模型精确), 仓拥挤时地板减半
            floor_px = fk.get(it, 0.5) * MKT[it][0] * (0.5 if crowded else 1.0)
            if it in inv:
                allow = sell_allow(it, int(inv[it]), floor_px)
            else:
                allow = have if px.get(it, 0) >= floor_px else 0
            drip = g.drip_units * (3 if it == 'WHEAT' else 1)      # 麦是唯一抗过剩的品种(+400 件仍 $20), 滴灌上限对它无意义
            if crowded:
                drip *= 2
            n = min(have, drip, allow)
        if n > 0:
            out.append(['SELL', it, int(n)])
        if len(out) >= room:
            break
    return out


# ---------------------------------------------------------------- 逐小时展开
def _exec_unit(pos, q, seeds_left, hands_out=None):
    """推进一个单位的队列一小时。返回 (动作, 新位置预测)。"""
    while q:
        kind, tile, arg, n = q[0]
        if kind == 'PASS':
            q.pop(0)
            return PASS, pos
        if tile is None:                                  # 目标 = 任意仓门格(4 个核心格都是)
            if not _is_shed(pos):
                mv, npos = _step_toward(pos, _nearest_shed(pos))
                return mv, npos
        else:
            if kind == 'GO':
                mv, npos = _step_toward(pos, tile)
                if mv is None:
                    q.pop(0); continue
                return mv, npos
            if pos != tile:
                mv, npos = _step_toward(pos, tile)
                return mv, npos
        q.pop(0)
        if kind == 'GO':
            continue
        if kind == 'PICKUP':
            return ['PICKUP', arg, int(n)], pos
        if kind == 'PLACE':
            return ['PLACE', arg, 1], pos
        if kind == 'DROP':
            return ['DROP'], pos
        if kind.startswith('PLANT:'):
            c = kind.split(':', 1)[1]
            if seeds_left.get(c, 0) <= 0:
                continue                                  # 没种子就跳过(原子 PLANT 保护)
            seeds_left[c] -= 1
            return ['PLANT', c], pos
        if kind.startswith('BUILD_'):
            return [kind], pos
        return [kind], pos
    return PASS, pos


def agent(obs, config=None):
    try:
        day = obs.get('day', 0); hour = obs.get('hour', 0)
        step = obs.get('step', day * 24 + hour)
        if step == 0 or 'g' not in S:
            _reset(GENOME)
        g = S['g']
        p = obs['player']
        farm = obs['farms'][p]
        if S['today'] != day:
            _compile_day(obs, g, day)
        elif hour == 12 and (g.pivot_mode & 8):            # ③ (b) 日内二次编译(pivot 位 3, 可 A/B)
            try:
                _compile_midday(obs, g, day, hour)
            except Exception:
                pass
        priv = obs.get('private') or {}
        seeds_left = dict(priv.get('seeds') or {})
        # 位置以盘面为准
        fpos = tuple(farm['farmer'])
        hpos = [tuple(h) for h in (farm.get('hands') or [])]
        queues = S['queues']
        act_f, _ = _exec_unit(fpos, queues.get(0, []), seeds_left)
        acts_h = []
        for i, hp in enumerate(hpos):
            a, _ = _exec_unit(hp, queues.get(i + 1, []), seeds_left)
            acts_h.append(a)
        # 市场:h0 发雇工/买地/买畜, 之后每小时把剩余买单 + 卖单发出(≤10 单/回合)
        market = []
        pend = S['orders_pending']
        while pend and len(market) < 10:
            market.append(pend.pop(0))
        room = 10 - len(market)
        if room > 0 and hour >= 1:
            market += _sell_orders(obs, g, day, hour, room)
        # d29 收官:h>=20 全员回仓 DROP(队列强制)
        if day == 29 and hour == 20:
            for i in queues:
                queues[i] = [('GO', CORE[0], None, 0), ('DROP', CORE[0], None, 0)]
        return {'farmer': act_f, 'hands': acts_h, 'market': market}
    except Exception:
        if os.environ.get('VR2_RAISE'):                 # 探针模式:编译错误当场炸出来, 不许变成 $3000 的静默 PASS 局
            raise
        return {'farmer': ['PASS'], 'hands': [['PASS'] for _ in (obs.get('farms', [{}])[obs.get('player', 0)].get('hands') or [])], 'market': []}


GENOME = Genome(**{'pivot_mode': 3, 'cows': 7, 'sheep': 6, 'animal_ring': 2, 'hands_p4': 12})   # 烤入基因组 g_h13_p4.json
