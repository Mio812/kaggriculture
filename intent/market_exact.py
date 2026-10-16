# -*- coding: utf-8 -*-
# 精确市场模型(sim.hpp 直证, 0914):价格函数 / 排水时刻表 / 逐单位锁步结算(两席同序号同报价, 再按席位序提交)。
#   用途:卖单博弈 DP 的收益函数;__main__ 对 kagsim 逐美元验收。
import math
MARKET = {  # base, I0, T, below_f, below_t, above_f, above_t   (= intent/market_model.py, sim.hpp:69-99)
    'WHEAT': (25, 10000, 400, 'SQRT', 0.80, 'LOG', 0.20), 'CARROT': (35, 10000, 450, 'HINGE', 1.00, 'SQRT', 0.70),
    'TOMATO': (60, 10000, 200, 'HINGE', 0.40, 'SQRT', 0.60), 'STRAWBERRY': (120, 10000, 100, 'SQRT', 0.70, 'LINEAR', 1.60),
    'MELON': (250, 10000, 300, 'LOG', 0.20, 'SQ', 3.60), 'EGG': (50, 10000, 332, 'HINGE', 0.40, 'LOG', 0.20),
    'MILK': (160, 10000, 122, 'SQRT', 0.60, 'LINEAR', 1.60), 'WOOL': (200, 10000, 105, 'LOG', 0.20, 'SQ', 3.20),
    'FERTILIZER': (100, 10000, 200, 'LINEAR', 0.40, 'LINEAR', 0.40)}
PRODUCTS = ('WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER')
SHOP_MASK = {'BAKERY': ('EGG', 'WHEAT'), 'BRUNCH_SPOT': ('EGG', 'WHEAT', 'STRAWBERRY'), 'FARMERS_MARKET': ('WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY'),
             'ICE_CREAM_SHOP': ('STRAWBERRY', 'MILK', 'WHEAT'), 'PET_CAFE': ('CARROT',), 'PIZZA_SHOP': ('MILK', 'TOMATO', 'WHEAT'),
             'SMOOTHIE_SHOP': ('STRAWBERRY', 'MILK'), 'YARN_STORE': ('WOOL',)}
SHOP_MULT = {'PET_CAFE': 2, 'YARN_STORE': 2}
SHOP_SELL_INTERVAL = 4; CENTER_SELL_INTERVAL = 24


def _shape(f, x, T):
    if x < 0: x = 0.0
    if f == 'LINEAR': return x
    if f == 'SQ': return x * x
    if f == 'SQRT': return math.sqrt(x)
    if f == 'LOG': return math.log(1.0 + x)
    if f == 'HINGE':
        if T <= 0: return x
        u = x / T; e = max(0.0, u - 1.0); return u + 8.0 * e * e
    return x


_AMP = {}
for _it, (_b, _I0, _T, _bf, _bt, _af, _at) in MARKET.items():
    _AMP[_it] = (_bt * _b / _shape(_bf, _T, _T), _at * _b / _shape(_af, _T, _T))


def price(item, inv):
    b, I0, T, bf, bt, af, at = MARKET[item]; lo, hi = _AMP[item]
    p = b + lo * _shape(bf, float(I0 - inv), T) if inv < I0 else b - hi * _shape(af, float(inv - I0), T)
    v = int(round(p)); return v if v >= 1 else 1


def drain_at(item, step, shops):
    """town_consume(step) 在该步市场结算【之后】拉走的件数(step%4==0 店拉, step%24==0 中心拉 1, 肥无中心拉)。"""
    d = 0
    if step % SHOP_SELL_INTERVAL == 0:
        for s in shops:
            if item in SHOP_MASK.get(s, ()): d += SHOP_MULT.get(s, 1)
    if step % CENTER_SELL_INTERVAL == 0 and item != 'FERTILIZER': d += 1
    return d


def sell_revenue(item, inv, q_me, q_opp=0, opp_first=False):
    """同一步同序号的锁步结算:每轮两席各报 price(inv) 再依次提交(价>1 才加库存)。返回 (我方收入, 对手收入, 结算后库存)。
       opp_first=True 表示对手单序号更靠前(整单先于我方成交)。"""
    rm = ro = 0; me, op = q_me, q_opp
    if opp_first:
        while op > 0:
            p = price(item, inv); ro += p; op -= 1
            if p > 1: inv += 1
    while me > 0 or op > 0:
        p = price(item, inv)
        if me > 0: rm += p; me -= 1; inv += (p > 1)
        if op > 0: ro += p; op -= 1; inv += (p > 1)
    return rm, ro, inv


def buy_cost(item, inv, q):
    """BUY_PRODUCT 逐单位:报价 price(inv-1), 成交后 inv-=1。返回 (成本, 库存)。"""
    c = 0
    for _ in range(q):
        c += price(item, inv - 1); inv -= 1
    return c, inv


if __name__ == '__main__':
    import sys; sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim'); import kagsim
    PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}
    g = kagsim.Game(1000003); ok = True
    def mk(m): return {'farmer': ['PASS'], 'hands': [], 'market': m}
    o = g.observe(0); inv = o['market']['inventory']['WHEAT']; m0 = [o['farms'][0]['money'], o['farms'][1]['money']]
    # step0: 两席各买 20 麦(同序号锁步:每轮各报 price(inv-1) 再各扣 1)
    c0 = c1 = 0; I = inv
    for _ in range(30):
        p = price('WHEAT', I - 1); c0 += p; I -= 1; p = price('WHEAT', I - 1); c1 += p; I -= 1
    g.step(mk([['BUY_PRODUCT', 'WHEAT', 30]]), mk([['BUY_PRODUCT', 'WHEAT', 30]]))
    o = g.observe(0); f = o['farms']
    I_after = I - drain_at('WHEAT', 0, [])
    print('买 30+30: 模型成本 %d/%d 实际 %d/%d;库存 模型 %d 实际 %d' % (c0, c1, m0[0] - f[0]['money'], m0[1] - f[1]['money'], I_after, o['market']['inventory']['WHEAT']))
    ok &= (c0 == m0[0] - f[0]['money'] and c1 == m0[1] - f[1]['money'] and I_after == o['market']['inventory']['WHEAT'])
    # step1: 席0 卖 10(序号 0), 席1 不卖
    m0 = [f[0]['money'], f[1]['money']]; I = o['market']['inventory']['WHEAT']
    rm, ro, I2 = sell_revenue('WHEAT', I, 10, 0)
    g.step(mk([['SELL', 'WHEAT', 10]]), PASS); o = g.observe(0); f = o['farms']
    print('席0 独卖 10: 模型 %d 实际 %d;库存 模型 %d 实际 %d' % (rm, f[0]['money'] - m0[0], I2 - drain_at('WHEAT', 1, []), o['market']['inventory']['WHEAT']))
    ok &= (rm == f[0]['money'] - m0[0])
    # step2: 两席同步同序号各卖 10(交错)
    m0 = [f[0]['money'], f[1]['money']]; I = o['market']['inventory']['WHEAT']
    rm, ro, I2 = sell_revenue('WHEAT', I, 10, 10)
    g.step(mk([['SELL', 'WHEAT', 10]]), mk([['SELL', 'WHEAT', 10]])); o = g.observe(0); f = o['farms']
    print('同步同序号各卖 10: 模型 %d/%d 实际 %d/%d' % (rm, ro, f[0]['money'] - m0[0], f[1]['money'] - m0[1]))
    ok &= (rm == f[0]['money'] - m0[0] and ro == f[1]['money'] - m0[1])
    # step3: 席1 序号 0 卖 5(先), 席0 序号 1 卖 5(后, 序号 0 放一个 BUY_SEED 占位)
    m0 = [f[0]['money'], f[1]['money']]; I = o['market']['inventory']['WHEAT']
    rm, ro, I2 = sell_revenue('WHEAT', I, 5, 5, opp_first=True)
    g.step(mk([['BUY_SEED', 'WHEAT', 1], ['SELL', 'WHEAT', 5]]), mk([['SELL', 'WHEAT', 5]])); o = g.observe(0); f = o['farms']
    print('对手序号靠前先卖 5, 我后卖 5: 模型 我 %d 对手 %d 实际 我 %d(含种子 -10) 对手 %d' % (rm, ro, f[0]['money'] - m0[0] + 10, f[1]['money'] - m0[1]))
    ok &= (rm == f[0]['money'] - m0[0] + 10 and ro == f[1]['money'] - m0[1])
    # 排水:走到 step 4 后店无, 中心不拉(4%24!=0) ⇒ 库存不变;到 step 24 中心拉 1
    I = o['market']['inventory']['WHEAT']
    for s in range(4, 25): g.step(PASS, PASS)
    o = g.observe(0); Im = I - sum(drain_at('WHEAT', s, []) for s in range(4, 25))
    print('step25 库存: 模型 %d 实际 %d' % (Im, o['market']['inventory']['WHEAT'])); ok &= (Im == o['market']['inventory']['WHEAT'])
    print('验收', 'PASS' if ok else 'FAIL')
