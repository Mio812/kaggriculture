# vN1 底座: 定役分区执行器(照 tetsuya 轨迹解剖的蓝图原生重建)
# 架构: 饲养员(每人~4只动物,贴仓) + 分区浇水员(承包固定区域) + 无搬运役(收获揣兜夜里自动入库)
# 经济: 参照时刻表(d0全押/莓滴灌d7大浪/工6-8-12/CARE全员/莓瓜施肥) + 价格阀出货
import math

SHED = {(4, 4), (5, 4), (4, 5), (5, 5)}
_MKT = {
    'WHEAT': (25, 400, 'sqrt', 0.80, 'log', 0.20), 'CARROT': (35, 450, 'hinge', 1.00, 'sqrt', 0.70),
    'TOMATO': (60, 200, 'hinge', 0.40, 'sqrt', 0.60), 'STRAWBERRY': (120, 100, 'sqrt', 0.70, 'linear', 1.60),
    'MELON': (250, 300, 'log', 0.20, 'sq', 3.60), 'EGG': (50, 332, 'hinge', 0.40, 'log', 0.20),
    'MILK': (160, 122, 'sqrt', 0.60, 'linear', 1.60), 'WOOL': (200, 105, 'log', 0.20, 'sq', 3.20),
    'FERTILIZER': (100, 200, 'linear', 0.40, 'linear', 0.40),
}
_FLOOR = {'MELON': 100, 'MILK': 100, 'WOOL': 110, 'EGG': 28, 'WHEAT': 14, 'FERTILIZER': 42, 'STRAWBERRY': 55, 'CARROT': 18, 'TOMATO': 30}
# 参照畜群累计目标 {day: (牛,羊,鹅)}
_HERD = {0: (2, 3, 0), 3: (3, 3, 0), 4: (5, 3, 0), 7: (6, 3, 0), 9: (6, 4, 0), 10: (6, 6, 0), 11: (6, 6, 2), 12: (7, 6, 2)}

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
    if inv >= 10000:
        v = base - at * base / _shape(af, T, T) * _shape(af, inv - 10000, T)
    else:
        v = base + bt * base / _shape(bf, T, T) * _shape(bf, 10000 - inv, T)
    return max(1.0, v)

def _mv(fx, fy, tx, ty):
    if fx < tx: return 'EAST'
    if fx > tx: return 'WEST'
    if fy < ty: return 'SOUTH'
    if fy > ty: return 'NORTH'
    return None


import os as _os
import numpy as _np
_POL = {'w': None, 'path': None}
_EP = {'key': None, 'knobs': None, 'day': -1}

def _load_policy():
    p = _os.environ.get('KAGGRI_POLICY', '')
    if p and p != _POL['path'] and _os.path.exists(p):
        z = _np.load(p)
        _POL['w'] = {k: z[k] for k in z.files}
        _POL['path'] = p
    return _POL['w']

def _features(obs, me, opp, priv):
    day = obs['day']
    shops = list((obs.get('town', {}) or {}).get('unlocked_shops', []) or [])
    def cnt_shop(names): return sum(1 for s in shops if s in names)
    def farm_counts(f):
        c = {'COW': 0, 'SHEEP': 0, 'GOOSE': 0, 'STRAW': 0, 'MELON': 0, 'WHEAT': 0}
        for row in f['tiles']:
            for t in row:
                if isinstance(t, dict):
                    a = t.get('animal')
                    if a in c: c[a] += 1
                    elif t.get('kind') == 'PLANT':
                        cr = t.get('crop')
                        if cr == 'STRAWBERRY': c['STRAW'] += 1
                        elif cr == 'MELON': c['MELON'] += 1
                        elif cr == 'WHEAT': c['WHEAT'] += 1
        return c
    mine = farm_counts(me); theirs = farm_counts(opp)
    mk = (obs.get('market') or {}).get('inventory') or {}
    return _np.array([
        day / 30.0, min(1.5, _np.log1p(max(0, me['money'])) / 12.0),
        mine['COW'] / 10.0, mine['SHEEP'] / 6.0, mine['GOOSE'] / 4.0,
        mine['STRAW'] / 40.0, mine['MELON'] / 13.0, mine['WHEAT'] / 12.0,
        cnt_shop(('PIZZA_SHOP', 'ICE_CREAM_SHOP', 'SMOOTHIE_SHOP')) / 4.0,
        cnt_shop(('YARN_STORE',)) / 3.0, cnt_shop(('BAKERY', 'BRUNCH_SPOT')) / 3.0,
        cnt_shop(('BRUNCH_SPOT', 'ICE_CREAM_SHOP', 'SMOOTHIE_SHOP', 'FARMERS_MARKET')) / 4.0,
        theirs['COW'] / 10.0, theirs['STRAW'] / 40.0,
        (mk.get('MILK', 10000) - 10000) / 300.0, (mk.get('STRAWBERRY', 10000) - 10000) / 300.0,
    ], dtype=_np.float64)

def _day_knobs(obs, me, opp, priv):
    epk = _os.environ.get('KAGGRI_EP', '')
    day = obs['day']
    if _EP['key'] == epk and _EP['day'] == day and _EP['knobs'] is not None:
        return _EP['knobs']
    w = _load_policy()
    x = _features(obs, me, opp, priv)
    if w is None:
        act = _np.zeros(8)
    else:
        h = _np.tanh(x @ w['w1'] + w['b1'])
        mean = _np.tanh(h @ w['w2'] + w['b2'])
        sig = _np.exp(_np.clip(w['logstd'], -3.0, 0.0)) if 'logstd' in w else 0.0
        if _os.environ.get('KAGGRI_EXPLORE', '') == '1':
            rng = _np.random.default_rng(abs(hash((epk, day))) % (2**32))
            act = _np.clip(mean + sig * rng.standard_normal(8), -1.0, 1.0)
        else:
            act = mean
    _EP.update(key=epk, day=day, knobs=act)
    lp = _os.environ.get('KAGGRI_LOG', '')
    if lp:
        try:
            with open(lp, 'a') as f:
                f.write(__import__('json').dumps({'day': day, 'money': me['money'],
                    'obs': [round(float(v), 5) for v in x], 'act': [round(float(v), 5) for v in act]}) + '\n')
        except Exception:
            pass
    return act

def agent(obs):
    p = obs['player']
    me = obs['farms'][p]
    priv = obs['private']
    day, hour = obs['day'], obs['hour']
    tiles = me['tiles']
    money = me['money']
    uq = me.get('unlocked_quadrants', ['NW'])
    shed = priv.get('shed') or {}
    seeds = priv.get('seeds') or {}
    invs = priv.get('inventories') or [{}]
    mkinv = (obs.get('market') or {}).get('inventory') or {}

    # ---- 扫描 ----
    animals = []          # (x,y,species,fed,cared,fert,yield)
    crops_unwatered, crops_harvest, crops_fert, weeds, frees = [], [], [], [], []
    critical = []
    n_straw = n_wheat = n_melon = 0
    pastures_empty, coops_empty = [], []
    zones = [(0, 0)]
    if 'NE' in uq: zones.append((5, 0))
    if 'SW' in uq: zones.append((0, 5))
    if 'SE' in uq: zones.append((5, 5))
    for zx, zy in zones:
        for dy in range(5):
            for dx in range(5):
                x, y = zx + dx, zy + dy
                t = tiles[y][x]
                if t is None:
                    frees.append((x, y)); continue
                if not isinstance(t, dict): continue
                k = t.get('kind')
                if k == 'PLANT':
                    crop = t.get('crop', '')
                    age = day - t.get('planted_day', day)
                    fu = t.get('fertilized_until_day', -1)
                    if crop == 'STRAWBERRY':
                        n_straw += 1
                        if t.get('yield_units', 0) > 0: crops_harvest.append((x, y))
                        if not t.get('watered_today', False):
                            (critical if age <= 0 else crops_unwatered).append((x, y))
                        if 8 <= age <= 15 and fu < day: crops_fert.append((x, y))
                    elif crop == 'MELON':
                        n_melon += 1
                        if age >= 10: crops_harvest.append((x, y))
                        elif not t.get('watered_today', False):
                            (critical if age <= 0 else crops_unwatered).append((x, y))
                        if 5 <= age <= 9 and fu < day and t.get('yield_units', 0) < 6: crops_fert.append((x, y))
                    else:
                        if crop == 'WHEAT': n_wheat += 1
                        # 麦早收换现金(参照d3收age3): 前8天age>=3收, 之后age>=4攒满
                        wh_cut = 3 if (crop == 'WHEAT' and day < 8) else 4
                        if age >= wh_cut: crops_harvest.append((x, y))
                        elif not t.get('watered_today', False):
                            (critical if age <= 0 else crops_unwatered).append((x, y))
                elif k == 'WEED':
                    weeds.append((x, y))
                elif k in ('PASTURE', 'COOP'):
                    if t.get('animal'):
                        animals.append((x, y, t['animal'], t.get('fed_today', False),
                                        t.get('cared_today', False), t.get('fertilizer_available', False),
                                        t.get('yield_units', 0)))
                    else:
                        (pastures_empty if k == 'PASTURE' else coops_empty).append((x, y))

    n_cow = sum(1 for a in animals if a[2] == 'COW')
    n_sheep = sum(1 for a in animals if a[2] == 'SHEEP')
    n_goose = sum(1 for a in animals if a[2] == 'GOOSE')
    n_anim = len(animals)

    # ---- 市场 ----
    market = []
    opp = obs['farms'][1 - p]
    _kn = _day_knobs(obs, me, opp, priv)
    KN_MILK = int(round(6 * _kn[0])); KN_BERRY = int(round(6 * _kn[1])); KN_WOOL = int(round(4 * _kn[2]))
    KN_FLOOR = max(0.5, min(1.6, 1.0 + 0.5 * _kn[3]))
    KN_COW = int(round(3 * _kn[4])); KN_SHEEP = int(round(2 * _kn[5]))
    KN_STRAW = int(round(10 * _kn[6])); KN_FEED = int(round(3 * _kn[7]))
    def sell_valve(item, have, floor, cap=99):
        if have <= 0: return 0
        inv0 = mkinv.get(item, 10000)
        q = 0
        while q < min(have, cap) and _price(item, inv0 + q) >= floor:
            q += 1
        return q
    if day == 0 and hour == 0:
        market += [['BUY_ANIMAL', 'COW', 2], ['BUY_ANIMAL', 'SHEEP', 3],
                   ['BUY_SEED', 'WHEAT', 10], ['BUY_SEED', 'STRAWBERRY', 3], ['BUY_PRODUCT', 'WHEAT', 6]]
    # 畜群闭环(参照累计目标, 落后且钱够即补)
    _shops_seen = list((obs.get('town', {}) or {}).get('unlocked_shops', []) or [])
    _exp_rest = max(0, 8 - len(_shops_seen))
    _milk_s = sum(1 for s in _shops_seen if s in ('PIZZA_SHOP', 'ICE_CREAM_SHOP', 'SMOOTHIE_SHOP')) + _exp_rest * 3.0 / 8
    _yarn_s = sum(1 for s in _shops_seen if s == 'YARN_STORE') + _exp_rest * 1.0 / 8
    _egg_s = sum(1 for s in _shops_seen if s in ('BAKERY', 'BRUNCH_SPOT')) + _exp_rest * 2.0 / 8
    _cap_cow = min(10, max(2, int(round((1 + 6 * _milk_s) * 0.45))))
    _cap_sheep = min(6, max(2, int(round((1 + 6 * _yarn_s) * 0.5))))
    _cap_goose = min(4, int(round((1 + 6 * _egg_s) * 0.25)))
    _r0 = _HERD[max(k for k in _HERD if k <= day)]
    ref = (max(1, min(_r0[0], _cap_cow) + KN_COW), max(1, min(_r0[1], _cap_sheep) + KN_SHEEP), min(_r0[2], _cap_goose))
    own = {'COW': n_cow + shed.get('COW', 0), 'SHEEP': n_sheep + shed.get('SHEEP', 0), 'GOOSE': n_goose + shed.get('GOOSE', 0)}
    for iv in invs:
        for sp in own: own[sp] += iv.get(sp, 0)
    if hour in (10, 14, 18) and day <= 16:
        spend = money
        for i, (sp, cost) in enumerate((('COW', 400), ('SHEEP', 500), ('GOOSE', 300))):
            if own[sp] < ref[i] and spend >= cost + 250:
                market.append(['BUY_ANIMAL', sp, 1]); spend -= cost
    # 买地 d7/d9
    if hour == 8 and day >= 7 and 'NE' not in uq and money >= 1100: market.append(['BUY_LAND'])
    elif hour == 8 and day >= 9 and 'NE' in uq and 'SW' not in uq and money >= 2100: market.append(['BUY_LAND'])
    # 莓时间表: d4-6滴灌 d7-13大浪(多时段吃全天流水)
    straw_have = n_straw + seeds.get('STRAWBERRY', 0)
    _stgt40 = max(10, 40 + KN_STRAW)
    if straw_have < _stgt40:
        if hour == 9 and 4 <= day <= 6 and money >= 320: market.append(['BUY_SEED', 'STRAWBERRY', 1])
        elif hour in (9, 13, 17, 21) and 7 <= day <= 13 and money >= 240:
            market.append(['BUY_SEED', 'STRAWBERRY', min(_stgt40 - straw_have, max(1, int((money - 140) // 105)))])
    # 瓜小仓位 + 麦轮作(d3-6 弹性窗口, 现金到位就买)
    if hour in (9, 15, 21) and 3 <= day <= 6 and n_melon + seeds.get('MELON', 0) < 6 and money >= 250:
        market.append(['BUY_SEED', 'MELON', min(6 - n_melon - seeds.get('MELON', 0), max(1, int((money - 160) // 85)))])
    if hour == 9 and 1 <= day <= 22 and (n_wheat + seeds.get('WHEAT', 0)) < 6 and money >= 200:
        market.append(['BUY_SEED', 'WHEAT', 6 - n_wheat - seeds.get('WHEAT', 0)])
    # 饲料: 凌驾现金纪律(仓内低于阈值即补; 实测此处刷单是承重件, 勿加小时门)
    if n_anim > 0 and shed.get('WHEAT', 0) < n_anim + 3:
        market.append(['BUY_PRODUCT', 'WHEAT', n_anim + max(2, 6 + KN_FEED) - shed.get('WHEAT', 0)])
    # 雇工 6-8-12: 圈存纪律(fib 前6个共$20, 劳动力优先级最高; h0 一次配齐)
    want = 6 if day < 4 else (8 if day < 10 else 12)
    hired = me.get('hires_today', 0)
    if hired < want and money >= 25:
        for _ in range(want - hired):
            market.append(['HIRE'])
    # 出货(价格阀)
    if day >= 29 and hour >= 20:
        for it in ('MILK', 'WOOL', 'EGG', 'MELON', 'WHEAT', 'FERTILIZER', 'STRAWBERRY'):
            if shed.get(it, 0) > 0: market.append(['SELL', it, shed[it]])
    else:
        if hour in (0, 8, 16):
            q = sell_valve('STRAWBERRY', shed.get('STRAWBERRY', 0), _FLOOR['STRAWBERRY'] * KN_FLOOR, max(2, 8 + KN_BERRY))
            if q: market.append(['SELL', 'STRAWBERRY', q])
        if hour in (0, 12):
            q = sell_valve('MILK', shed.get('MILK', 0), _FLOOR['MILK'] * KN_FLOOR, max(2, 8 + KN_MILK))
            if q: market.append(['SELL', 'MILK', q])
        if hour in (1, 13):
            q = sell_valve('WOOL', shed.get('WOOL', 0), _FLOOR['WOOL'] * KN_FLOOR, max(1, 6 + KN_WOOL))
            if q: market.append(['SELL', 'WOOL', q])
        if hour in (2, 14):
            q = sell_valve('EGG', shed.get('EGG', 0), _FLOOR['EGG'], 8)
            if q: market.append(['SELL', 'EGG', q])
        q = sell_valve('MELON', shed.get('MELON', 0), _FLOOR['MELON'], 6)
        if q: market.append(['SELL', 'MELON', q])
        fk = 4 if day >= 10 else 0
        q = sell_valve('FERTILIZER', shed.get('FERTILIZER', 0) - fk, _FLOOR['FERTILIZER'])
        if q: market.append(['SELL', 'FERTILIZER', q])
        sw = shed.get('WHEAT', 0) - (n_anim + 4)
        q = sell_valve('WHEAT', sw, _FLOOR['WHEAT'])
        if q: market.append(['SELL', 'WHEAT', q])

    # ---- 单位: 定役分区 ----
    units = [tuple(me['farmer'])] + [tuple(h) for h in me['hands']]
    n_units = len(units)
    # 饲养员数按「拥有」的动物算(含仓内/背上), 破自举死锁
    n_owned_anim = n_anim + shed.get('COW', 0) + shed.get('SHEEP', 0) + shed.get('GOOSE', 0) + \
        sum(iv.get('COW', 0) + iv.get('SHEEP', 0) + iv.get('GOOSE', 0) for iv in invs)
    kd_div = 3 if day < 6 else 4  # 自举期3只/人(肥=最优早期ROI, 服务不能欠)
    n_keep = min(max(1 if n_owned_anim else 0, (n_owned_anim + kd_div - 1) // kd_div), max(1, n_units // 2))
    animals_sorted = sorted(animals, key=lambda a: (a[1], a[0]))
    clusters = [animals_sorted[i::n_keep] for i in range(n_keep)] if n_keep else []
    # 浇水区: 作物格按 (x主序) 均分给其余单位
    worker_ids = list(range(n_units))
    keeper_ids = worker_ids[:n_keep]
    water_ids = worker_ids[n_keep:]
    service = sorted(set(critical + crops_unwatered + crops_fert + crops_harvest + weeds), key=lambda c: (c[0], c[1]))
    zone_of = {}
    if water_ids and service:
        chunk = max(1, -(-len(service) // len(water_ids)))
        for zi, wid in enumerate(water_ids):
            for c in service[zi * chunk:(zi + 1) * chunk]:
                zone_of[c] = wid

    claimed = set()
    ops = []
    goose_shed = [shed.get('GOOSE', 0)]
    pastshed = [shed.get('COW', 0) + shed.get('SHEEP', 0)]
    for ui, pos in enumerate(units):
        fx, fy = pos
        inv = invs[ui] if ui < len(invs) else {}
        def go(t, act):
            m = _mv(fx, fy, t[0], t[1])
            return [m] if m else act
        op = None
        # 通用①: 放置携带的动物
        for sp, kd in (('COW', 'PASTURE'), ('SHEEP', 'PASTURE'), ('GOOSE', 'COOP')):
            if inv.get(sp, 0) > 0:
                targs = [c for c in (pastures_empty if kd == 'PASTURE' else coops_empty) if c not in claimed]
                if targs:
                    t = min(targs, key=lambda c: abs(c[0]-fx)+abs(c[1]-fy)); claimed.add(t)
                    op = go(t, ['PLACE', sp]); break
        # 通用②: 仓有滞留动物且有空棚 -> 去取(不依赖角色, 破自举死锁)
        if op is None and pastshed[0] > 0 and pastures_empty:
            t = min(SHED, key=lambda c: abs(c[0]-fx)+abs(c[1]-fy))
            m = _mv(fx, fy, t[0], t[1])
            if m is None:
                sp = 'COW' if shed.get('COW', 0) > 0 else 'SHEEP'
                pastshed[0] -= 1
                op = ['PICKUP', sp, 1]
            elif ui < 3:
                op = [m]
        if op is None and goose_shed[0] > 0 and coops_empty:
            t = min(SHED, key=lambda c: abs(c[0]-fx)+abs(c[1]-fy))
            m = _mv(fx, fy, t[0], t[1])
            if m is None:
                goose_shed[0] -= 1
                op = ['PICKUP', 'GOOSE', 1]
        if op: ops.append(op); continue
        if ui in keeper_ids and clusters:
            cl = clusters[keeper_ids.index(ui)]
            # 需要麦先领
            if any(not a[3] for a in cl) and inv.get('WHEAT', 0) == 0 and shed.get('WHEAT', 0) > 0:
                t = min(SHED, key=lambda c: abs(c[0]-fx)+abs(c[1]-fy))
                m = _mv(fx, fy, t[0], t[1])
                op = [m] if m else ['PICKUP', 'WHEAT', min(6, shed.get('WHEAT', 0))]
            else:
                for cx, cy, sp, fed, cared, fert, yld in cl:
                    if not fed and inv.get('WHEAT', 0) > 0: op = go((cx, cy), ['FEED']); break
                    if not cared and day < 8: op = go((cx, cy), ['CARE']); break
                    if fert: op = go((cx, cy), ['COLLECT_FERTILIZER']); break
                    if yld > 0: op = go((cx, cy), ['HARVEST']); break
                    if not cared: op = go((cx, cy), ['CARE']); break
                if op is None and (pastshed[0] > 0 or goose_shed[0] > 0) and (fx, fy) not in SHED:
                    # 仓有滞留动物 -> 去取
                    t = min(SHED, key=lambda c: abs(c[0]-fx)+abs(c[1]-fy))
                    op = [_mv(fx, fy, t[0], t[1]) or 'PASS']
                elif op is None and (fx, fy) in SHED:
                    if pastshed[0] > 0 and (pastures_empty or True):
                        sp = 'COW' if shed.get('COW', 0) > 0 else 'SHEEP'
                        pastshed[0] -= 1
                        op = ['PICKUP', sp, 1]
                    elif goose_shed[0] > 0:
                        goose_shed[0] -= 1
                        op = ['PICKUP', 'GOOSE', 1]
        elif ui in water_ids:
            mine = [c for c in service if zone_of.get(c) == ui and c not in claimed]
            # 区内优先级: 抢救新苗 > 浇水 > 施肥(带肥) > 收获 > 种植 > 挖草
            pick = None; act = None
            for c in mine:
                if c in critical: pick, act = c, ['WATER']; break
            if not pick:
                for c in mine:
                    if c in crops_unwatered: pick, act = c, ['WATER']; break
            if not pick:
                my_fert = [c for c in mine if c in crops_fert]
                if my_fert and inv.get('FERTILIZER', 0) > 0:
                    pick, act = my_fert[0], ['FERTILIZE']
                elif len(my_fert) >= 3 and shed.get('FERTILIZER', 0) > 0:
                    # 施肥链交接: 去仓库领肥(修饲养员收肥->仓->被卖的断链)
                    t = min(SHED, key=lambda c: abs(c[0]-fx)+abs(c[1]-fy))
                    m = _mv(fx, fy, t[0], t[1])
                    if m:
                        ops.append([m]); continue
                    take_n = min(4, shed.get('FERTILIZER', 0))
                    shed['FERTILIZER'] = shed.get('FERTILIZER', 0) - take_n
                    ops.append(['PICKUP', 'FERTILIZER', take_n]); continue
            if not pick:
                for c in mine:
                    if c in crops_harvest: pick, act = c, ['HARVEST']; break
            if not pick and seeds.get('STRAWBERRY', 0) > 0 and day <= 13:
                fr = [c for c in frees if c not in claimed and c not in SHED]
                if fr:
                    pick = min(fr, key=lambda c: abs(c[0]-4.5)+abs(c[1]-4.5)); act = ['PLANT', 'STRAWBERRY']
                    seeds['STRAWBERRY'] = seeds.get('STRAWBERRY', 0) - 1
            if not pick and seeds.get('MELON', 0) > 0:
                fr = [c for c in frees if c not in claimed and c[0] < 5]
                if fr:
                    pick = min(fr, key=lambda c: abs(c[0]-fx)+abs(c[1]-fy)); act = ['PLANT', 'MELON']
                    seeds['MELON'] = seeds.get('MELON', 0) - 1
            if not pick and seeds.get('WHEAT', 0) > 0 and day < 24:
                fr = [c for c in frees if c not in claimed]
                if fr:
                    pick = min(fr, key=lambda c: abs(c[0]-fx)+abs(c[1]-fy)); act = ['PLANT', 'WHEAT']
                    seeds['WHEAT'] = seeds.get('WHEAT', 0) - 1
            if not pick:
                for c in mine:
                    if c in weeds: pick, act = c, ['DIG']; break
            if pick:
                claimed.add(pick)
                op = go(pick, act)
        if op is None:
            # 闲役: 就近照料未照料动物(区外也行)
            uncared = [(a[0], a[1]) for a in animals if not a[4] and (a[0], a[1]) not in claimed]
            if uncared:
                t = min(uncared, key=lambda c: abs(c[0]-fx)+abs(c[1]-fy)); claimed.add(t)
                op = go(t, ['CARE'])
            else:
                op = ['PASS']
        ops.append(op)

    # 牧场/鸡舍按需建(有动物等着放)
    waiting_p = shed.get('COW', 0) + shed.get('SHEEP', 0) + sum(iv.get('COW', 0) + iv.get('SHEEP', 0) for iv in invs)
    waiting_c = shed.get('GOOSE', 0) + sum(iv.get('GOOSE', 0) for iv in invs)
    if waiting_p > len(pastures_empty) or waiting_c > len(coops_empty):
        kd = 'BUILD_PASTURE' if waiting_p > len(pastures_empty) else 'BUILD_COOP'
        for ui in range(len(ops)):
            if ops[ui] == ['PASS']:
                fx, fy = units[ui]
                fr = [c for c in frees if c not in claimed]
                if fr:
                    t = min(fr, key=lambda c: abs(c[0]-4.5)+abs(c[1]-4.5)); claimed.add(t)
                    m = _mv(fx, fy, t[0], t[1])
                    ops[ui] = [m] if m else [kd]
                break

    return {'farmer': ops[0], 'hands': ops[1:], 'market': market}
