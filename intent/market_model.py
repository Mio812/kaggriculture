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


if __name__ == '__main__':
    # 验收:对 PASS 局 + 我方随机卖单, 观测价 == 模型价(9 品 × 全局每小时)
    import sys, random
    sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
    import kagsim
    g = kagsim.Game(1000003); rng = random.Random(1)
    P = {'farmer': ['PASS'], 'hands': [], 'market': []}
    bad = 0; n = 0
    for i in range(719):
        o = g.observe(0); m = o['market']
        for it in MARKET:
            n += 1
            if price(it, m['inventory'][it]) != m['prices'][it]:
                bad += 1
                if bad < 6: print('mismatch', i, it, m['inventory'][it], m['prices'][it], price(it, m['inventory'][it]))
        A = dict(P)
        if i % 7 == 0:
            A = {'farmer': ['PASS'], 'hands': [], 'market': [['BUY_PRODUCT', 'WHEAT', 3]]}      # 扰动库存
        g.step(A, P)
    print('价格模型验收: %d/%d 不一致' % (bad, n))
    o = g.observe(0)
    print('终局开店', o['town']['unlocked_shops'])
    for it in MARKET:
        print('%-11s 每日排水 %2d  盈余上限(地板 0.5×base) %4d  (地板 0.7×) %4d  当前价 %d' % (
            it, drain_per_day(it, o['town']['unlocked_shops']), surplus_cap(it, 0.5 * MARKET[it][0]),
            surplus_cap(it, 0.7 * MARKET[it][0]), o['market']['prices'][it]))
    print('胡萝卜赤字→价:', [(d, price('CARROT', 10000 - d)) for d in (0, 100, 300, 450, 600, 700, 900)])
    print('番茄赤字→价:', [(d, price('TOMATO', 10000 - d)) for d in (0, 100, 200, 300, 400)])
