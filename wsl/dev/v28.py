# v2bp 蓝图机: d0全押瓜桥 -> NE牧场牛群+化肥火车 -> 计量出货
# 探针铁律: 喂食吃单位手中麦/夜清库存(晨间领麦巡喂)/断喂2天跑牛/买->取->放链
SHED = [(4, 4), (5, 4), (4, 5), (5, 5)]
import math
_MKT = {
    'WHEAT': (25, 400, 'sqrt', 0.80, 'log', 0.20),
    'CARROT': (35, 450, 'hinge', 1.00, 'sqrt', 0.70),
    'TOMATO': (60, 200, 'hinge', 0.40, 'sqrt', 0.60),
    'STRAWBERRY': (120, 100, 'sqrt', 0.70, 'linear', 1.60),
    'MELON': (250, 300, 'log', 0.20, 'sq', 3.60),
    'EGG': (50, 332, 'hinge', 0.40, 'log', 0.20),
    'MILK': (160, 122, 'sqrt', 0.60, 'linear', 1.60),
    'WOOL': (200, 105, 'log', 0.20, 'sq', 3.20),
    'FERTILIZER': (100, 200, 'linear', 0.40, 'linear', 0.40),
}
def _shape(func, x, T=None):
    x = max(0.0, x)
    if func == 'linear': return x
    if func == 'sq': return x * x
    if func == 'sqrt': return math.sqrt(x)
    if func == 'log': return math.log(1.0 + x)
    if func == 'hinge':
        if not T or T <= 0: return x
        u = x / T
        return u + 8.0 * max(0.0, u - 1.0) ** 2
    return x
def _price(item, inv):
    base, T, bf, bt, af, at = _MKT[item]
    I0 = 10000
    if inv >= I0:
        amp = at * base / _shape(af, T, T)
        v = base - amp * _shape(af, inv - I0, T)
    else:
        amp = bt * base / _shape(bf, T, T)
        v = base + amp * _shape(bf, I0 - inv, T)
    return max(1.0, v)
_FLOOR = {'MELON': 100, 'MILK': 110, 'WOOL': 120, 'EGG': 30, 'WHEAT': 15, 'FERTILIZER': 45, 'STRAWBERRY': 60, 'CARROT': 18, 'TOMATO': 30}
MELON_N = 13
COW_CAP = 10
FEED_RESERVE = 12

def _mv(fx, fy, tx, ty):
    if fx < tx: return 'EAST'
    if fx > tx: return 'WEST'
    if fy < ty: return 'SOUTH'
    if fy > ty: return 'NORTH'
    return None

def _near(fx, fy, cells):
    return min(cells, key=lambda c: abs(c[0]-fx)+abs(c[1]-fy)) if cells else None

def agent(obs):
    p = obs['player']
    me = obs['farms'][p]
    priv = obs['private']
    day, hour = obs['day'], obs['hour']
    tiles = me['tiles']
    money = me['money']
    uq = me.get('unlocked_quadrants', ['NW'])
    shed = priv['shed']
    seeds = priv['seeds']
    invs = priv.get('inventories', [{}])

    zones = [(0, 0)]
    if 'NE' in uq: zones.append((5, 0))

    # ---- 盘面扫描 ----
    plant_free, unwatered, harvest_crop, weeds = [], [], [], []
    pastures_empty, animals_unfed, animals_fert, animals_yield = [], [], [], []
    animals_care = []
    critical_water = []
    melon_fert = []
    straw_tiles = [0]
    coops_empty = []
    melon_tiles = 0
    for zx, zy in zones:
        for dy in range(5):
            for dx in range(5):
                x, y = zx + dx, zy + dy
                t = tiles[y][x]
                if t is None:
                    plant_free.append((x, y))
                    continue
                if not isinstance(t, dict):
                    continue
                k = t.get('kind')
                if k == 'PLANT':
                    crop = t.get('crop', '')
                    age = day - t.get('planted_day', day)
                    if crop == 'MELON':
                        melon_tiles += 1
                        if age >= 10:
                            harvest_crop.append((x, y))
                        elif not t.get('watered_today', False):
                            (critical_water if age <= 0 else unwatered).append((x, y))
                        if 5 <= age <= 9 and t.get('fertilized_until_day', -1) < day and t.get('yield_units', 0) < 6:
                            melon_fert.append((x, y))
                    elif crop == 'STRAWBERRY':
                        straw_tiles[0] += 1
                        if t.get('yield_units', 0) > 0:
                            harvest_crop.append((x, y))
                        if not t.get('watered_today', False):
                            (critical_water if age <= 0 else unwatered).append((x, y))
                    else:
                        if age >= 4:
                            harvest_crop.append((x, y))
                        elif not t.get('watered_today', False):
                            (critical_water if age <= 0 else unwatered).append((x, y))
                elif k == 'WEED':
                    weeds.append((x, y))
                elif k in ('PASTURE', 'COOP'):
                    if t.get('animal'):
                        if t.get('fed_today', False) and not t.get('cared_today', False):
                            animals_care.append((x, y))
                        if not t.get('fed_today', False):
                            animals_unfed.append((x, y))
                        if t.get('yield_units', 0) > 0:
                            animals_yield.append((x, y))
                        if t.get('fertilizer_available', False):
                            animals_fert.append((x, y))
                    elif k == 'PASTURE':
                        pastures_empty.append((x, y))
                    else:
                        coops_empty.append((x, y))

    n_placed = sum(1 for row in tiles for t in row
                   if isinstance(t, dict) and t.get('kind') == 'PASTURE' and t.get('animal'))
    n_carried = sum(i.get('COW', 0) for i in invs)
    n_animals = n_placed
    n_owned = n_placed + n_carried + shed.get('COW', 0)

    # ---- 市场 ----
    market = []
    _mkinv = (obs.get('market') or {}).get('inventory') or {}
    def _sell_qty(item, have, floor):
        if have <= 0: return 0
        inv0 = _mkinv.get(item, 10000)
        q = 0
        while q < have and _price(item, inv0 + q) >= floor:
            q += 1
        return q
    STRAW_TGT = 0
    if 5 <= day <= 13 and (straw_tiles[0] + seeds.get('STRAWBERRY', 0)) < STRAW_TGT and money >= 400:
        market.append(['BUY_SEED', 'STRAWBERRY', min(6, max(1, int((money - 300) // 105)))])
    # d0 全押: 瓜7 + 麦种6
    if day == 0 and hour == 0:
        market.append(['BUY_SEED', 'MELON', MELON_N])
        market.append(['BUY_SEED', 'WHEAT', 10])
        market.append(['BUY_ANIMAL', 'COW', 2])
        market.append(['BUY_PRODUCT', 'WHEAT', 8])
    # 桥后扩张: 买NE -> 牛(化肥火车)
    if day >= 11 and 'NE' not in uq and money >= 1400:
        market.append(['BUY_LAND'])
    _shops_seen = list((obs.get('town', {}) or {}).get('unlocked_shops', []) or [])
    _n_seen = len(_shops_seen)
    _exp_rest = max(0, 8 - _n_seen)
    _milk_shops = sum(1 for s in _shops_seen if s in ('PIZZA_SHOP', 'ICE_CREAM_SHOP', 'SMOOTHIE_SHOP')) + _exp_rest * 3.0 / 8
    _yarn_shops = sum(1 for s in _shops_seen if s == 'YARN_STORE') + _exp_rest * 1.0 / 8
    _egg_shops = sum(1 for s in _shops_seen if s in ('BAKERY', 'BRUNCH_SPOT')) + _exp_rest * 2.0 / 8
    _tgt_cow = min(10, max(2, int(round((1 + 6 * _milk_shops) * 0.45))))
    _tgt_sheep = min(5, int(round((1 + 6 * _yarn_shops) * 0.5)))
    _tgt_goose_adaptive = min(4, int(round((1 + 6 * _egg_shops) * 0.25)))
    if _tgt_cow + _tgt_sheep + _tgt_goose_adaptive > 14:
        _tgt_sheep = max(0, min(_tgt_sheep, 14 - _tgt_cow))
        _tgt_goose_adaptive = max(0, min(_tgt_goose_adaptive, 14 - _tgt_cow - _tgt_sheep))
    n_sheep_owned = sum(1 for row in tiles for t in row if isinstance(t, dict) and t.get('animal') == 'SHEEP') + shed.get('SHEEP', 0) + sum(i.get('SHEEP', 0) for i in invs)
    if money >= 900 and ('NE' in uq or day >= 11):
        if n_owned < _tgt_cow:
            buy_n = min(int((money - 400) // 450), _tgt_cow - n_owned)
            if buy_n > 0:
                market.append(['BUY_ANIMAL', 'COW', buy_n])
        elif n_sheep_owned < _tgt_sheep and money >= 1100:
            buy_n = min(int((money - 500) // 550), _tgt_sheep - n_sheep_owned)
            if buy_n > 0:
                market.append(['BUY_ANIMAL', 'SHEEP', buy_n])
    n_goose = sum(1 for row in tiles for t in row if isinstance(t, dict) and t.get('animal') == 'GOOSE') + shed.get('GOOSE', 0) + sum(i.get('GOOSE', 0) for i in invs)
    if day >= 11 and n_goose < _tgt_goose_adaptive and money >= 1400:
        market.append(['BUY_ANIMAL', 'GOOSE', min(2, _tgt_goose_adaptive - n_goose)])
    # 饲料: shed麦低于储备且有动物(或即将有)
    if (n_animals > 0 or shed.get('COW', 0) > 0) and shed.get('WHEAT', 0) < FEED_RESERVE and money > 500:
        market.append(['BUY_PRODUCT', 'WHEAT', FEED_RESERVE - shed.get('WHEAT', 0)])
    # 计量出货
    _q = _sell_qty('MELON', shed.get('MELON', 0), _FLOOR['MELON'])
    if _q > 0:
        market.append(['SELL', 'MELON', min(_q, 6)])
    _q = _sell_qty('FERTILIZER', shed.get('FERTILIZER', 0), _FLOOR['FERTILIZER'])
    if _q > 0:
        market.append(['SELL', 'FERTILIZER', _q])
    _shops = (obs.get('town', {}) or {}).get('unlocked_shops', []) or []
    _ns = sum(1 for s in _shops if s in ('BRUNCH_SPOT', 'ICE_CREAM_SHOP', 'SMOOTHIE_SHOP', 'FARMERS_MARKET'))
    if shed.get('STRAWBERRY', 0) > 0 and hour in (0, 8, 16):
        market.append(['SELL', 'STRAWBERRY', min(shed['STRAWBERRY'], max(2, (2 + 6 * _ns) // 3))])
    _q = _sell_qty('EGG', shed.get('EGG', 0), _FLOOR['EGG'])
    if _q > 0:
        market.append(['SELL', 'EGG', _q])
    _q = _sell_qty('WOOL', shed.get('WOOL', 0), _FLOOR['WOOL'])
    if _q > 0 and hour in (1, 13):
        market.append(['SELL', 'WOOL', _q])
    milk_cap = 10
    if shed.get('MILK', 0) > 0 and hour in (0, 12):
        _q = _sell_qty('MILK', shed['MILK'], _FLOOR['MILK'])
        if _q > 0:
            market.append(['SELL', 'MILK', min(_q, milk_cap)])
    if day >= 27:
        for it in ('MILK', 'WOOL', 'EGG', 'MELON', 'WHEAT', 'FERTILIZER', 'STRAWBERRY', 'CARROT', 'TOMATO'):
            n_it = shed.get(it, 0)
            if n_it <= 0: continue
            if day >= 29 and hour >= 18:
                market.append(['SELL', it, n_it])
            else:
                _q = _sell_qty(it, n_it, _FLOOR.get(it, 10) * 0.5)
                if _q > 0:
                    market.append(['SELL', it, _q])
    if sum(shed.values()) > 88 and shed.get('MILK', 0) > 0:
        market.append(['SELL', 'MILK', min(shed['MILK'], 10)])
    surplus_wheat = shed.get('WHEAT', 0) - (FEED_RESERVE if n_animals > 0 else 0)
    if surplus_wheat > 4:
        market.append(['SELL', 'WHEAT', surplus_wheat])
    # 雇工: 有动物后3个,否则2个
    want_hands = 10 if n_animals >= 4 else 4
    if me.get('hires_today', 0) < want_hands and money > 100:
        market.append(['HIRE'])

    # ---- 单位调度 ----
    claimed = set()
    seeds_left = {'MELON': [seeds.get('MELON', 0)], 'WHEAT': [seeds.get('WHEAT', 0)], 'STRAWBERRY': [seeds.get('STRAWBERRY', 0)]}
    cow_in_shed = [shed.get('COW', 0)]
    goose_in_shed = [shed.get('GOOSE', 0)]
    sheep_in_shed = [shed.get('SHEEP', 0)]

    def plan(pos, inv):
        fx, fy = pos
        inv = inv or {}
        carrying_products = sum(v for k2, v in inv.items() if k2 not in ('WHEAT', 'COW', 'SHEEP', 'GOOSE'))
        def take(cells):
            avail = [c for c in cells if c not in claimed]
            if not avail: return None
            t = min(avail, key=lambda c: abs(c[0]-fx)+abs(c[1]-fy))
            claimed.add(t)
            return t
        def goto(t, act):
            m2 = _mv(fx, fy, t[0], t[1])
            return [m2] if m2 else act
        # A. 放牧: shed有牛/羊且有空牧场 -> 取去放
        for _sp2 in ('COW', 'SHEEP'):
            if inv.get(_sp2, 0) > 0:
                t = take(pastures_empty)
                if t: return goto(t, ['PLACE', _sp2])
        if inv.get('GOOSE', 0) > 0:
            t = take(coops_empty)
            if t: return goto(t, ['PLACE', 'GOOSE'])
        if cow_in_shed[0] > 0 and pastures_empty and (fx, fy) in SHED:
            cow_in_shed[0] -= 1
            return ['PICKUP', 'COW', 1]
        if sheep_in_shed[0] > 0 and pastures_empty and (fx, fy) in SHED:
            sheep_in_shed[0] -= 1
            return ['PICKUP', 'SHEEP', 1]
        if goose_in_shed[0] > 0 and coops_empty and (fx, fy) in SHED:
            goose_in_shed[0] -= 1
            return ['PICKUP', 'GOOSE', 1]
        # B0. 当日新苗抢救(不浇今晚变草)
        t = take(critical_water)
        if t: return goto(t, ['WATER'])
        # B. 喂食圈: 有未喂动物
        if animals_unfed:
            if inv.get('WHEAT', 0) > 0:
                t = take(animals_unfed)
                if t: return goto(t, ['FEED'])
            elif shed.get('WHEAT', 0) > 0:
                t = _near(fx, fy, SHED)
                m2 = _mv(fx, fy, t[0], t[1])
                if m2: return [m2]
                if sum(v for k3, v in inv.items() if k3 not in ('WHEAT', 'COW', 'GOOSE', 'SHEEP')) > 0:
                    return ['DROP']
                return ['PICKUP', 'WHEAT', min(6, shed.get('WHEAT', 0))]
        # C. 建牧场: NW限3座即刻可建;NE解锁后不限
        n_past_all = sum(1 for row in tiles for tt in row
                         if isinstance(tt, dict) and tt.get('kind') == 'PASTURE')
        n_past_nw = sum(1 for yy in range(5) for xx in range(5)
                        if isinstance(tiles[yy][xx], dict) and tiles[yy][xx].get('kind') == 'PASTURE')
        if n_past_all < _tgt_cow + _tgt_sheep:
            if 'NE' in uq:
                frees = [c for c in plant_free if c[0] >= 5 and c not in claimed]
                t = take(frees) if frees else None
                if t: return goto(t, ['BUILD_PASTURE'])
            if n_past_nw < 3:
                frees = [c for c in plant_free if c[0] < 5 and c not in claimed]
                t = take(frees) if frees else None
                if t: return goto(t, ['BUILD_PASTURE'])
        n_coop = sum(1 for row in tiles for tt in row if isinstance(tt, dict) and tt.get('kind') == 'COOP')
        if (goose_in_shed[0] > 0 or inv.get('GOOSE', 0) > 0) and not coops_empty and n_coop < 4:
            frees = [c for c in plant_free if c not in claimed]
            t = take(frees) if frees else None
            if t: return goto(t, ['BUILD_COOP'])
        # D. 收获(奶/作物)
        if carrying_products >= 6:
            t = _near(fx, fy, SHED)
            m2 = _mv(fx, fy, t[0], t[1])
            return [m2] if m2 else ['DROP']
        t = take(animals_yield)
        if t: return goto(t, ['HARVEST'])
        t = take(harvest_crop)
        if t: return goto(t, ['HARVEST'])
        # E. 化肥巡收(先行,当日过期资产)
        t = take(animals_fert)
        if t: return goto(t, ['COLLECT_FERTILIZER'])
        # E2. 瓜田施肥: 窗口内浇水+2/次, 3浇攒满(引擎L443)
        if inv.get('FERTILIZER', 0) > 0:
            t = take(melon_fert)
            if t: return goto(t, ['FERTILIZE'])
        if (fx, fy) in SHED and sum(v for k3, v in inv.items() if k3 not in ('COW', 'GOOSE', 'SHEEP')) >= 2:
            return ['DROP']
        # F. 浇水
        t = take(unwatered)
        if t: return goto(t, ['WATER'])
        # F2. 照料(喂过的动物, 当晚攒产量加成; 引擎L829)
        t = take(animals_care)
        if t: return goto(t, ['CARE'])
        # G0. 草莓补种(莓海配额)
        if seeds_left.get('STRAWBERRY', [0])[0] > 0 and day <= 14:
            frees = [c for c in plant_free if c not in claimed]
            t = take(frees) if frees else None
            if t:
                seeds_left['STRAWBERRY'][0] -= 1
                return goto(t, ['PLANT', 'STRAWBERRY'])
        # G. 种植: 瓜优先(NW), 然后麦
        if seeds_left['MELON'][0] > 0:
            frees = [c for c in plant_free if c[0] < 5]
            t = take(frees) if frees else None
            if t:
                seeds_left['MELON'][0] -= 1
                return goto(t, ['PLANT', 'MELON'])
        if seeds_left['WHEAT'][0] > 0 and day < 20:
            t = take([c for c in plant_free if c[0] < 5])
            if t:
                seeds_left['WHEAT'][0] -= 1
                return goto(t, ['PLANT', 'WHEAT'])
        # H. 除草/卸货
        t = take(weeds)
        if t: return goto(t, ['DIG'])
        if carrying_products > 0 or inv.get('WHEAT', 0) > 0:
            t = _near(fx, fy, SHED)
            m2 = _mv(fx, fy, t[0], t[1])
            return [m2] if m2 else ['DROP']
        return ['PASS']

    units = [tuple(me['farmer'])] + [tuple(h) for h in me['hands']]
    ops = []
    for i, pos in enumerate(units):
        ops.append(plan(pos, invs[i] if i < len(invs) else {}))
    return {'farmer': ops[0], 'hands': ops[1:], 'market': market}
