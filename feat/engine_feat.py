# -*- coding: utf-8 -*-
# 引擎派生全局特征: 替换 vN22a 派生的 49 维。
# 原则: 只读 obs 里【引擎给的原始字段】, 不含任何 vN22a 的估值中间量。
# 字段名全部由实测探针确认(PLANT/PASTURE/COOP/WEED 键的并集), 不靠猜。
import math

ENG_ITEMS = ('WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER')
ENG_CROPS = ('WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON')
ENG_ANIMALS = ('COW', 'SHEEP', 'GOOSE')
ENG_SHOPS = ('BAKERY', 'PIZZA_SHOP', 'BRUNCH_SPOT', 'YARN_STORE',
             'ICE_CREAM_SHOP', 'PET_CAFE', 'SMOOTHIE_SHOP', 'FARMERS_MARKET')
_SHOPD = {'BAKERY': ('EGG', 'WHEAT'), 'PIZZA_SHOP': ('MILK', 'TOMATO', 'WHEAT'),
          'BRUNCH_SPOT': ('EGG', 'WHEAT', 'STRAWBERRY'), 'YARN_STORE': ('WOOL',),
          'ICE_CREAM_SHOP': ('STRAWBERRY', 'MILK', 'WHEAT'), 'PET_CAFE': ('CARROT',),
          'SMOOTHIE_SHOP': ('STRAWBERRY', 'MILK'),
          'FARMERS_MARKET': ('WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY')}
# 引擎 MARKET_PARAMS (kaggriculture.py L42-50)
_MP = {'WHEAT': (25, 400, 'sqrt', .80, 'log', .20), 'CARROT': (35, 450, 'hinge', 1.00, 'sqrt', .70),
       'TOMATO': (60, 200, 'hinge', .40, 'sqrt', .60), 'STRAWBERRY': (120, 100, 'sqrt', .70, 'linear', 1.60),
       'MELON': (250, 300, 'log', .20, 'sq', 3.60), 'EGG': (50, 332, 'hinge', .40, 'log', .20),
       'MILK': (160, 122, 'sqrt', .60, 'linear', 1.60), 'WOOL': (200, 105, 'log', .20, 'sq', 3.20),
       'FERTILIZER': (100, 200, 'linear', .40, 'linear', .40)}
_I0 = 10000
_FIB = (1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89, 144, 233, 377, 610, 987)
AGE_BINS = (0, 2, 4, 6, 8, 10, 13, 99)          # 8 段
NB = 96                                          # 单个农场的盘面向量长度
ENG_NG = 8 + 4 + 2 * NB + 9 * 4 + 9 + 3 + 5 + 8 + 9 + 9     # = 283


def _shape(f, x, T):
    x = max(0.0, x)
    if f == 'linear': return x
    if f == 'sq':     return x * x
    if f == 'sqrt':   return math.sqrt(x)
    if f == 'log':    return math.log(1.0 + x)
    if f == 'hinge':
        u = x / T
        return u + 8.0 * max(0.0, u - 1.0) ** 2
    return x


def _price(it, inv):
    base, T, bf, bt, af, at = _MP[it]
    if inv < _I0:
        p = base + bt * base / _shape(bf, T, T) * _shape(bf, _I0 - inv, T)
    else:
        p = base - at * base / _shape(af, T, T) * _shape(af, inv - _I0, T)
    # ⛔ 引擎 market_price 末尾是 max(PRICE_FLOOR, int(round(price))) —— 取整。
    #    此前这里只有 max(1.0, p), 单件误差 ≤$0.5, 会渗进所有边际计算。
    return float(max(1, int(round(p))))


_FLOOR_CACHE = {}


def _to_floor(it, inv):
    """还要再卖几件才把价打到 $1 地板(上限 5000)。库存按 25 件分桶缓存。"""
    key = (it, int(inv) // 25)
    v = _FLOOR_CACHE.get(key)
    if v is not None:
        return v
    lo, hi = 0, 5000
    if _price(it, inv + hi) > 1.0:
        v = 5000.0
    else:
        while lo < hi:
            m = (lo + hi) // 2
            if _price(it, inv + m) > 1.0:
                lo = m + 1
            else:
                hi = m
        v = float(lo)
    _FLOOR_CACHE[key] = v
    return v


def board(farm, day, step):
    """96 维盘面直方图。只读引擎字段, 我方/对手同一套算式。

       0..39  5作物 x 8龄段          40..44 作物 sum(yield_units)  待收现货
       45..49 作物 #yield>0          50..54 作物 sum(剩余寿命/天)  期货
       55..59 作物 #将死(<2天)       60..64 作物 #未浇
       65..69 作物 #施肥有效
       70..72 动物 count             73..75 动物 sum(yield_units)
       76..78 动物 #未喂             79..81 动物 #未照料
       82..84 动物 sum(pending_care_bonus)  照料银行
       85..87 动物 #有肥可收
       88 空PASTURE  89 空COOP  90 空地  91 杂草  92 LOCKED
       93 sum(consecutive_unwatered)  94 sum(consecutive_unfed)  95 已解锁象限
    """
    v = [0.0] * NB
    ci = {c: i for i, c in enumerate(ENG_CROPS)}
    ai = {a: i for i, a in enumerate(ENG_ANIMALS)}
    for row in farm['tiles']:
        for t in row:
            if t is None:
                v[90] += 1.0
                continue
            if not isinstance(t, dict):
                v[92] += 1.0                                  # 'LOCKED'
                continue
            k = t.get('kind')
            if k == 'PLANT':
                j = ci.get(t.get('crop'))
                age = day - t.get('planted_day', day)
                yu = float(t.get('yield_units', 0) or 0)
                rem = (float(t.get('max_lifespan_step', step)) - step) / 24.0
                v[93] += float(t.get('consecutive_unwatered', 0) or 0)
                if j is not None:
                    b = 7
                    for q in range(7):
                        if AGE_BINS[q] <= age < AGE_BINS[q + 1]:
                            b = q
                            break
                    v[j * 8 + b] += 1.0
                    v[40 + j] += yu
                    if yu > 0:
                        v[45 + j] += 1.0
                    v[50 + j] += max(0.0, rem)
                    if rem < 2.0:
                        v[55 + j] += 1.0
                    if not t.get('watered_today', False):
                        v[60 + j] += 1.0
                    if t.get('fertilized_until_day', -1) >= day:
                        v[65 + j] += 1.0
            elif k == 'WEED':
                v[91] += 1.0
            elif k == 'PASTURE' or k == 'COOP':
                a = t.get('animal')
                if a is None:
                    v[88 if k == 'PASTURE' else 89] += 1.0
                    continue
                j = ai.get(a)
                if j is None:
                    continue
                v[70 + j] += 1.0
                v[73 + j] += float(t.get('yield_units', 0) or 0)
                if not t.get('fed_today', False):
                    v[76 + j] += 1.0
                if not t.get('cared_today', False):
                    v[79 + j] += 1.0
                v[82 + j] += float(t.get('pending_care_bonus', 0) or 0)
                if t.get('fertilizer_available', False):
                    v[85 + j] += 1.0
                v[94] += float(t.get('consecutive_unfed', 0) or 0)
    v[95] = float(len(farm.get('unlocked_quadrants') or ('NW',)))
    return v


def eng_global(obs, p, rnd):
    """ENG_NG 维引擎派生全局特征。p = 我方 seat, rnd = 本步内第几个待派单位。"""
    day, hour = obs['day'], obs['hour']
    # 回放里非主席位的 obs 会缺 step; 引擎里 step 恒等于 day*24+hour, 兜底不改推理期行为
    step = obs.get('step')
    if step is None: step = day * 24 + hour
    me, op = obs['farms'][p], obs['farms'][1 - p]
    inv = obs['market']['inventory']
    px = obs['market']['prices']
    pri = obs.get('private') or {}
    shed = pri.get('shed') or {}
    seeds = pri.get('seeds') or {}
    invs = pri.get('inventories') or []
    shops = list((obs.get('town') or {}).get('unlocked_shops') or [])
    ht = int(me.get('hires_today', 0) or 0)
    v = [float(day), float(hour), float(rnd), float(1 + len(me.get('hands') or [])),
         float(29 - day), float(ht), float(_FIB[min(ht, len(_FIB) - 1)]), float(step)]
    v += [float(me['money']), float(op['money']), float(me['money'] - op['money']),
          math.log1p(max(0.0, float(me['money'])))]
    v += board(me, day, step)
    v += board(op, day, step)
    v += [float(inv.get(i, _I0)) for i in ENG_ITEMS]
    v += [_to_floor(i, inv.get(i, _I0)) for i in ENG_ITEMS]
    v += [_price(i, inv.get(i, _I0)) - _price(i, inv.get(i, _I0) + 1) for i in ENG_ITEMS]
    v += [float(px.get(i, 0)) for i in ENG_ITEMS]
    v += [float(shed.get(i, 0)) for i in ENG_ITEMS]
    v += [float(shed.get(a, 0)) for a in ENG_ANIMALS]
    v += [float(seeds.get(c, 0)) for c in ENG_CROPS]
    v += [float(shops.count(s)) for s in ENG_SHOPS]
    for it in ENG_ITEMS:
        n = 0
        for sh in shops:
            pr = _SHOPD.get(sh)
            if pr and it in pr:
                n += 6 * (2 if len(pr) == 1 else 1)
        v.append(float(n + (1 if it != 'FERTILIZER' else 0)))
    carried = {}
    for d in invs:
        for kk, vv in (d or {}).items():
            carried[kk] = carried.get(kk, 0) + vv
    v += [float(carried.get(i, 0)) for i in ENG_ITEMS]
    return v
