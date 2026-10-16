# FarmSim v0: 快速前向模型(搜索的世界模型)
# 精确件: 市场定价(引擎级,已验24/24)/城镇抽库存(实测表)/作物动物状态机(底册行号)
# 抽象件: 劳动力=行动预算(单位数x24x效率λ),不做逐格寻路 —— λ 用引擎对照校准
import math

HINGE_GAIN = 8.0
MARKET_PARAMS = {
    'WHEAT':      {'base':  25, 'T': 400, 'bf': 'sqrt',   'bt': 0.80, 'af': 'log',    'at': 0.20},
    'CARROT':     {'base':  35, 'T': 450, 'bf': 'hinge',  'bt': 1.00, 'af': 'sqrt',   'at': 0.70},
    'TOMATO':     {'base':  60, 'T': 200, 'bf': 'hinge',  'bt': 0.40, 'af': 'sqrt',   'at': 0.60},
    'STRAWBERRY': {'base': 120, 'T': 100, 'bf': 'sqrt',   'bt': 0.70, 'af': 'linear', 'at': 1.60},
    'MELON':      {'base': 250, 'T': 300, 'bf': 'log',    'bt': 0.20, 'af': 'sq',     'at': 3.60},
    'EGG':        {'base':  50, 'T': 332, 'bf': 'hinge',  'bt': 0.40, 'af': 'log',    'at': 0.20},
    'MILK':       {'base': 160, 'T': 122, 'bf': 'sqrt',   'bt': 0.60, 'af': 'linear', 'at': 1.60},
    'WOOL':       {'base': 200, 'T': 105, 'bf': 'log',    'bt': 0.20, 'af': 'sq',     'at': 3.20},
    'FERTILIZER': {'base': 100, 'T': 200, 'bf': 'linear', 'bt': 0.40, 'af': 'linear', 'at': 0.40},
}
I0 = 10000
CROPS = {
    'WHEAT':      {'seed': 10, 'fy': 2,  'my': 4,  'iv': 0, 'maxy': 6, 'ongoing': False},
    'CARROT':     {'seed': 20, 'fy': 2,  'my': 3,  'iv': 0, 'maxy': 4, 'ongoing': False},
    'TOMATO':     {'seed': 50, 'fy': 8,  'my': 8,  'iv': 1, 'maxy': 4, 'ongoing': True},
    'STRAWBERRY': {'seed': 100,'fy': 10, 'my': 10, 'iv': 2, 'maxy': 4, 'ongoing': True},
    'MELON':      {'seed': 80, 'fy': 10, 'my': 12, 'iv': 0, 'maxy': 6, 'ongoing': False},
}
ANIMALS = {
    'GOOSE': {'cost': 300, 'fy': 4, 'iv': 1, 'product': 'EGG',  'held': 4},
    'COW':   {'cost': 400, 'fy': 8, 'iv': 2, 'product': 'MILK', 'held': 6},
    'SHEEP': {'cost': 500, 'fy': 6, 'iv': 3, 'product': 'WOOL', 'held': 6},
}
# 商店 -> 每天抽量(每实例: 每品6/天,单品店12/天;确认级实测)
SHOP_DRAIN = {
    'BAKERY':          {'EGG': 6, 'WHEAT': 6},
    'PIZZA_SHOP':      {'MILK': 6, 'TOMATO': 6, 'WHEAT': 6},
    'BRUNCH_SPOT':     {'EGG': 6, 'WHEAT': 6, 'STRAWBERRY': 6},
    'YARN_STORE':      {'WOOL': 12},
    'ICE_CREAM_SHOP':  {'STRAWBERRY': 6, 'MILK': 6, 'WHEAT': 6},
    'PET_CAFE':        {'CARROT': 12},
    'SMOOTHIE_SHOP':   {'STRAWBERRY': 6, 'MILK': 6},
    'FARMERS_MARKET':  {'WHEAT': 6, 'CARROT': 6, 'TOMATO': 6, 'STRAWBERRY': 6},
}
PRODUCTS = list(MARKET_PARAMS)

def _shape(f, x, T=None):
    x = max(0.0, x)
    if f == 'linear': return x
    if f == 'sq': return x * x
    if f == 'sqrt': return math.sqrt(x)
    if f == 'log': return math.log(1.0 + x)
    if f == 'hinge':
        if not T or T <= 0: return x
        u = x / T
        return u + HINGE_GAIN * max(0.0, u - 1.0) ** 2
    return x

def price(item, inv):
    p = MARKET_PARAMS[item]
    if inv >= I0:
        amp = p['at'] * p['base'] / _shape(p['af'], p['T'], p['T'])
        v = p['base'] - amp * _shape(p['af'], inv - I0, p['T'])
    else:
        amp = p['bt'] * p['base'] / _shape(p['bf'], p['T'], p['T'])
        v = p['base'] + amp * _shape(p['bf'], I0 - inv, p['T'])
    return max(1.0, v)

class FarmSim:
    '''cohort 化农场推演: state -> plan -> 逐日推进 -> 终局钱数'''
    def __init__(self, day, money, market_inv, shops, crops, animals, hands_eff=0.72):
        # crops: list of dict(crop, planted_day, n)  animals: dict(type -> n)
        self.day = day
        self.money = money
        self.inv = dict(market_inv)
        self.shops = list(shops)
        self.crops = [dict(c) for c in crops]
        self.animals = dict(animals)
        self.hands_eff = hands_eff   # 行程税: 有效行动占比(对照引擎校准)
        self.shed = {}
        self.mirror_opponent = True

    def town_drain_today(self):
        drain = {p2: 1 for p2 in ('WHEAT','CARROT','TOMATO','STRAWBERRY','MELON','EGG','MILK','WOOL')}
        for s in self.shops:
            for it, n in SHOP_DRAIN.get(s, {}).items():
                drain[it] = drain.get(it, 0) + n
        return drain

    def sell(self, item, n):
        got = 0.0
        for _ in range(int(n)):
            pr = price(item, self.inv[item])
            got += pr
            if pr > 1.0:
                self.inv[item] += 1
            if self.mirror_opponent and pr > 1.0:
                self.inv[item] += 1   # 镜像对手同量出货,共担深度
        self.money += got
        return got

    def step_day(self, plan):
        '''plan: dict(hires=n, buy_animals={t:n}, plant={crop:n}, sell_rates={item:n}, care_geese=bool)'''
        d = self.day
        # 雇佣(fib成本)
        hires = plan.get('hires', 0)
        fib = [1, 1]
        while len(fib) < hires + 2: fib.append(fib[-1] + fib[-2])
        self.money -= sum(fib[:hires])
        units = 1 + hires
        budget = units * 24 * self.hands_eff  # 有效行动数

        # 买动物/种植(花钱与行动)
        for t, n in plan.get('buy_animals', {}).items():
            afford = min(n, int(self.money // ANIMALS[t]['cost']))
            self.animals[t] = self.animals.get(t, 0) + afford
            self.money -= afford * ANIMALS[t]['cost']
            budget -= afford * 3   # 建栏+取+放
        for c, n in plan.get('plant', {}).items():
            afford = min(n, int(self.money // CROPS[c]['seed']))
            if afford > 0:
                self.crops.append({'crop': c, 'planted_day': d, 'n': afford})
                self.money -= afford * CROPS[c]['seed']
                budget -= afford * 1.5

        # 动物日常: 喂(买麦)+采肥
        n_anim = sum(self.animals.values())
        fed = 0
        for _ in range(n_anim):
            pr = price('WHEAT', self.inv['WHEAT'])
            if self.money < pr:
                break                     # 破产钳制: 喂不起
            self.money -= pr
            self.inv['WHEAT'] = max(0, self.inv['WHEAT'] - 1)
            fed += 1
        if fed < n_anim:                  # 断粮: 逃逸(简化为立即损失未喂部分)
            lost = n_anim - fed
            for t in sorted(self.animals, key=lambda k: -self.animals[k]):
                take = min(lost, self.animals[t])
                self.animals[t] -= take
                lost -= take
                if lost <= 0: break
        budget -= n_anim * 1.2            # 喂食圈
        fert_collect = min(n_anim, max(0, int(budget * 0.15)))
        self.shed['FERTILIZER'] = self.shed.get('FERTILIZER', 0) + fert_collect
        budget -= fert_collect * 1.2

        # 作物: 浇水(必需) + 到期收
        for c in list(self.crops):
            spec = CROPS[c['crop']]
            budget -= c['n'] * 1.1        # 浇水
            age = d - c['planted_day']
            if not spec['ongoing']:
                if age >= spec['my']:
                    y = min(spec['maxy'], 1 + max(0, age - (spec['my'] + 1) // 2 + 1))
                    if c['crop'] == 'WHEAT': y = 4
                    if c['crop'] == 'CARROT': y = 3
                    if c['crop'] == 'MELON': y = 6
                    self.shed[c['crop']] = self.shed.get(c['crop'], 0) + y * c['n']
                    budget -= c['n'] * 1.5
                    self.crops.remove(c)
            else:
                if age >= spec['fy'] and (age - spec['fy']) % max(spec['iv'], 1) == 0 and age <= spec['fy'] + spec['iv'] * 3:
                    self.shed[c['crop']] = self.shed.get(c['crop'], 0) + 1 * c['n']
                    budget -= c['n'] * 0.8
                if age > spec['fy'] + spec['iv'] * 3:
                    self.crops.remove(c)

        # 动物产出
        for t, n in self.animals.items():
            spec = ANIMALS[t]
            if d >= spec['fy'] and (d - spec['fy']) % spec['iv'] == 0:
                bonus = n if (plan.get('care_geese') and t == 'GOOSE') else 0
                self.shed[spec['product']] = self.shed.get(spec['product'], 0) + n + bonus
                budget -= n * 1.0

        # 卖货(计划费率, d29 清仓)
        rates = plan.get('sell_rates', {})
        for item in PRODUCTS:
            have = self.shed.get(item, 0)
            want = have if d >= 29 else min(have, rates.get(item, have))
            if want > 0:
                self.sell(item, want)
                self.shed[item] = have - want

        # 城镇抽库存(涨价引擎)
        for it, n in self.town_drain_today().items():
            self.inv[it] = max(0, self.inv[it] - n)

        self.day += 1
        return self.money

    def rollout(self, plan_fn, until=30):
        while self.day < until:
            self.step_day(plan_fn(self))
        return self.money
