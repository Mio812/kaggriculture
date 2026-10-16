# EconoSim v2: 经济层精确仿真器(枚举评估器的地基)
# 原则: 价格/产量/城镇/工资全用引擎精确规则; 物流层用「服务容量」近似(从 op_audit 实测校准)
# 保真闸: 对已知对局(霸权带 vs pass / vs 自身)终局钱误差 <10% 才可用于枚举
import math, json

I0 = 10000
MKT = {
    'WHEAT': (25, 400, 'sqrt', 0.80, 'log', 0.20), 'CARROT': (35, 450, 'hinge', 1.00, 'sqrt', 0.70),
    'TOMATO': (60, 200, 'hinge', 0.40, 'sqrt', 0.60), 'STRAWBERRY': (120, 100, 'sqrt', 0.70, 'linear', 1.60),
    'MELON': (250, 300, 'log', 0.20, 'sq', 3.60), 'EGG': (50, 332, 'hinge', 0.40, 'log', 0.20),
    'MILK': (160, 122, 'sqrt', 0.60, 'linear', 1.60), 'WOOL': (200, 105, 'log', 0.20, 'sq', 3.20),
    'FERTILIZER': (100, 200, 'linear', 0.40, 'linear', 0.40),
}
SHOPS = {
    'BAKERY': ['EGG', 'WHEAT'], 'PIZZA_SHOP': ['MILK', 'TOMATO', 'WHEAT'],
    'BRUNCH_SPOT': ['EGG', 'WHEAT', 'STRAWBERRY'], 'YARN_STORE': ['WOOL'],
    'ICE_CREAM_SHOP': ['STRAWBERRY', 'MILK', 'WHEAT'], 'PET_CAFE': ['CARROT'],
    'SMOOTHIE_SHOP': ['STRAWBERRY', 'MILK'], 'FARMERS_MARKET': ['WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY'],
}
ANIMALS = {'GOOSE': (300, 4, 1, 4, 'EGG'), 'COW': (400, 8, 2, 6, 'MILK'), 'SHEEP': (500, 6, 3, 6, 'WOOL')}
CROPS = {'WHEAT': (10, 2, 4, 0, 6, False), 'STRAWBERRY': (100, 10, 10, 2, 4, True), 'MELON': (80, 10, 12, 0, 6, False)}
FIB = [1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89, 144]

def shape(f, x, T=None):
    x = max(0.0, x)
    if f == 'linear': return x
    if f == 'sq': return x * x
    if f == 'sqrt': return math.sqrt(x)
    if f == 'log': return math.log(1.0 + x)
    if f == 'hinge':
        if not T or T <= 0: return x
        u = x / T
        return u + 8.0 * max(0.0, u - 1.0) ** 2
    return x

def price(item, inv):
    b, T, bf, bt, af, at = MKT[item]
    if inv >= I0:
        v = b - at * b / shape(af, T, T) * shape(af, inv - I0, T)
    else:
        v = b + bt * b / shape(bf, T, T) * shape(bf, I0 - inv, T)
    return max(1.0, v)

class Econo:
    """小时粒度经济仿真: market 共享(含对手订单流), 城镇/商店按引擎节拍消耗."""
    def __init__(self, shop_schedule=None):
        self.mkt = {k: float(I0) for k in MKT}
        self.shops = []                      # 已开店列表
        self.shop_schedule = shop_schedule   # {day: shop_name} 或 None=期望流(每3天随机->用期望消耗)
        self.town_step = 0

    def sell(self, item, n):
        rev = 0.0
        for _ in range(int(n)):
            p = price(item, self.mkt[item])
            rev += p
            if p > 1.0: self.mkt[item] += 1
        return rev

    def buy_product(self, item, n):
        # 引擎语义[实测V3消歧]: 先扣库存再计价(价格先对买方不利移动), 交易总额取整
        cost = 0.0
        for _ in range(int(n)):
            self.mkt[item] = max(0, self.mkt[item] - 1)
            cost += price(item, self.mkt[item])
        return round(cost)

    def tick_hour(self, step):
        # 城镇: 每4步每店吃1(单品店对每品), 中心每天每品1
        if step % 4 == 0:
            for s in self.shops:
                for it in SHOPS[s]:
                    self.mkt[it] = max(0, self.mkt[it] - 1)
        if step % 24 == 0:
            for it in MKT:
                if it != 'FERTILIZER':
                    self.mkt[it] = max(0, self.mkt[it] - 1)
            d = step // 24
            if d > 0 and d % 3 == 0 and len(self.shops) < 8 and self.shop_schedule:
                s = self.shop_schedule.get(d)
                if s: self.shops.append(s)
