# vN1 底座: 定役分区执行器(照 tetsuya 轨迹解剖的蓝图原生重建)
# 架构: 饲养员(每人~4只动物,贴仓) + 分区浇水员(承包固定区域) + 无搬运役(收获揣兜夜里自动入库)
# 经济: 参照时刻表(d0全押/莓滴灌d7大浪/工6-8-12/CARE全员/莓瓜施肥) + 价格阀出货
import math

SHED = {(4, 4), (5, 4), (4, 5), (5, 5)}
_PRODUCTS = ('WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON', 'EGG', 'MILK', 'WOOL', 'FERTILIZER')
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
# 畜群总数时刻表(参照累计: 种类由流量平衡+市场选, 不再写死牛羊鹅配比)
_HERD_TOT = {0: 5, 3: 6, 4: 8, 7: 9, 9: 10, 10: 12, 11: 14, 12: 15}
# 共享价格日历史(模块态, d0 h0 重置; 竞技场每局新鲜加载模块, 天梯每局独立进程)
_PX = {'hist': {}}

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
    mkpx = (obs.get('market') or {}).get('prices') or {}
    if day == 0 and hour == 0: _PX['hist'] = {}
    for it, pp in mkpx.items():
        h_ = _PX['hist'].setdefault(it, [])
        if not h_ or h_[-1][0] != day: h_.append((day, float(pp)))
    # 对手畜群(L3: 对手农场在 obs 里可见)
    opp_cnt = {'COW': 0, 'SHEEP': 0, 'GOOSE': 0}
    if len(obs['farms']) > 1:
        for row in obs['farms'][1 - p]['tiles']:
            for t in row:
                if isinstance(t, dict) and t.get('animal') in opp_cnt: opp_cnt[t['animal']] += 1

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

    # ---- 市场: 预算式资本分配 ----
    # 引擎: 单步只结算前10条; 同步内按下标顺序结算(前面 SELL 到账后面 BUY 可用); 买单逐件成交钱尽即止 [引擎L551-680]
    # 顺序: 卖单(到账) → 饲料缺口 → 逐个雇工(fib 成本, 无人为地板) → 牲畜(参照表) → 地 → 种子(剩余预算)
    sells, buys = [], []
    def sell_valve(item, have, floor, cap=99):
        if have <= 0: return 0, 0.0
        inv0 = mkinv.get(item, 10000)
        q = 0; rev = 0.0
        while q < min(have, cap) and _price(item, inv0 + q) >= floor:
            rev += _price(item, inv0 + q); q += 1
        return q, rev
    est = [0.0]
    def sell(item, have, floor, cap=99):
        q, rev = sell_valve(item, have, floor, cap)
        if q:
            sells.append(['SELL', item, q]); est[0] += rev
    if day >= 29 and hour >= 20:
        for it in ('MILK', 'WOOL', 'EGG', 'MELON', 'WHEAT', 'FERTILIZER', 'STRAWBERRY'):
            if shed.get(it, 0) > 0: sells.append(['SELL', it, shed[it]])
    else:
        # 阀门 = 地板 × 仓容压力因子 × 收官因子. 绝对地板在对手压价下永不成交:
        # 镜像局实测 奶囤 40+/肥囤 50+, d19-28 仓满 100/100, 夜里入仓的莓被丢 ~340 件 [shed_occupancy vN9a×vN9a 1510000]
        # 仓容 100, 手上物夜里入仓, 溢出丢弃 [引擎 _drop_inventories_to_shed]; 最后一次调用 d29 h22 ⇒ 收官前地板须归零
        load = sum(shed.values()) + sum(sum(iv.values()) for iv in invs)
        press = load / 100.0
        pf = 0.0 if press >= 0.85 else (0.5 if press >= 0.6 else 1.0)
        tf = min(1.0, max(0.0, (28 - day) / 4.0))
        fac = min(pf, tf)
        def fl(item): return max(1.0, _FLOOR[item] * fac)
        def cp(item, base):
            have = shed.get(item, 0)
            return have if fac < 1.0 else max(base, have // 2)
        open_all = fac < 1.0
        # 莓/奶挪出 h0: h0 的 10 条额度留给雇工
        if open_all or hour in (3, 11, 19): sell('STRAWBERRY', shed.get('STRAWBERRY', 0), fl('STRAWBERRY'), cp('STRAWBERRY', 8))
        if open_all or hour in (3, 15): sell('MILK', shed.get('MILK', 0), fl('MILK'), cp('MILK', 8))
        if open_all or hour in (1, 13): sell('WOOL', shed.get('WOOL', 0), fl('WOOL'), cp('WOOL', 6))
        if open_all or hour in (2, 14): sell('EGG', shed.get('EGG', 0), fl('EGG'), cp('EGG', 8))
        sell('MELON', shed.get('MELON', 0), fl('MELON'), cp('MELON', 6))
        # 肥料留仓 = 当前待施目标数 + 4(明日到期的), 只卖超出部分; 收官 d27+ 全卖
        fk = (len(crops_fert) + 4) if 8 <= day <= 26 else 0
        sell('FERTILIZER', shed.get('FERTILIZER', 0) - fk, fl('FERTILIZER'), cp('FERTILIZER', 99))
    # 拥有的动物(场上+仓内+背上)
    own = {'COW': n_cow + shed.get('COW', 0), 'SHEEP': n_sheep + shed.get('SHEEP', 0), 'GOOSE': n_goose + shed.get('GOOSE', 0)}
    for iv in invs:
        for sp in own: own[sp] += iv.get(sp, 0)
    n_owned = own['COW'] + own['SHEEP'] + own['GOOSE']
    if day == 0 and hour == 0:
        buys += [['BUY_ANIMAL', 'COW', 2], ['BUY_ANIMAL', 'SHEEP', 3], ['BUY_SEED', 'WHEAT', 10], ['BUY_SEED', 'STRAWBERRY', 3]]
        n_owned += 5
    # 1. 饲料: 只买缺口 = (今日未喂 + 待放置) − 仓内麦 − 背上麦; h>=18 备明日口粮(背上麦夜里入仓)
    wheat_have = shed.get('WHEAT', 0) + sum(iv.get('WHEAT', 0) for iv in invs)
    # 未放置(当日新买)的动物当日不吃(新动物 consecutive_unfed=0, 参照 d0 FEED=0), 只算明日口粮
    unfed_now = 0 if day == 0 else sum(1 for a in animals if not a[3])   # d0 不喂(见饲养员注)
    # 两段: 今日缺口(排雇工之前) + 明日整份口粮(排雇工/牲畜之后、种子之前) = 有界 1-2 天缓冲
    # 零缓冲版实测饿逃(傍晚口粮被种子单吃掉→次晨无麦→饲养员空跑 [attic/vN9a_feedstarve]);
    # 整份并在雇工前实测 d1 雇工被饲料单吃光(U=4) ⇒ 拆两段
    feed_today = max(0, unfed_now - wheat_have)
    feed_tmrw = max(0, unfed_now + n_owned - wheat_have) - feed_today
    feed_need = feed_today + feed_tmrw
    wheat_px = _price('WHEAT', mkinv.get('WHEAT', 10000) - 1) + 1
    if feed_today > 0: buys.append(['BUY_PRODUCT', 'WHEAT', feed_today])
    # 2. 圈存: 今日剩余雇工费(逐个 fib [引擎 _hire_cost]) + 傍晚起明日首6工 $20 + 零头 $30
    want = 6 if day < 4 else (8 if day < 10 else 12)
    hired = me.get('hires_today', 0)
    fib = [1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89, 144, 233]
    hire_cost = sum(fib[k] for k in range(hired, want))
    reserve = hire_cost + (20 if hour >= 18 else 0) + 30
    cash = money + est[0] - max(0, feed_need) * wheat_px - reserve
    if day == 0 and hour == 0: cash -= 2 * 400 + 3 * 500 + 10 * 10 + 3 * 100
    hires = [['HIRE'] for _ in range(max(0, want - hired))]
    # 3. 畜群 = 流量平衡模型(单变量 vN9f): 每品每日城镇消费(已开店实数 + 未开店按类型概率半权) − 对手可见产量 = 我方可持续产量 → 按每只日产折成上限
    #    旧法按「期望店数」定牛数: seed 1400000 全程 0 家奶店(d24 才开 1 家), 双方各 6 牛 18 奶/天 → 奶价 $1, 6 牛纯亏;
    #    同城 YARN d3 就开、蛋店 4 家(24 蛋/天)而我们鹅上限 2 [market_autopsy + 店表核对 0902]; 单店 YARN/PET 每次买 2 件 = 12/天 [FOUNDATION]
    _shops_seen = list((obs.get('town', {}) or {}).get('unlocked_shops', []) or [])
    _exp_rest = max(0, 8 - len(_shops_seen))
    _cons = {
        'MILK': 1 + 6 * sum(1 for s in _shops_seen if s in ('PIZZA_SHOP', 'ICE_CREAM_SHOP', 'SMOOTHIE_SHOP')) + _exp_rest * (3.0 / 8) * 6 * 0.5,
        'WOOL': 1 + 12 * sum(1 for s in _shops_seen if s == 'YARN_STORE') + _exp_rest * (1.0 / 8) * 12 * 0.5,
        'EGG': 1 + 6 * sum(1 for s in _shops_seen if s in ('BAKERY', 'BRUNCH_SPOT')) + _exp_rest * (2.0 / 8) * 6 * 0.5,
    }
    _yield = {'COW': 1.5, 'SHEEP': 4.0 / 3, 'GOOSE': 2.0}     # 日产(含照料奖励) [引擎 ANIMALS]
    _prod_of = {'COW': 'MILK', 'SHEEP': 'WOOL', 'GOOSE': 'EGG'}
    cap = {}
    for sp in ('COW', 'SHEEP', 'GOOSE'):
        room = _cons[_prod_of[sp]] - _yield[sp] * opp_cnt[sp]
        cap[sp] = int(max(0, min(10, room // _yield[sp])))
    _tot_target = _HERD_TOT[max(k for k in _HERD_TOT if k <= day)]
    ref = (cap['COW'], cap['SHEEP'], cap['GOOSE'])
    herd_o = []
    if 1 <= day <= 16 and 5 <= hour <= 21 and n_owned < _tot_target:
        # 选种: 上限内、现价/基价 ≥0.7 且 3 天内没塌 ≥25%, 取 (价比 + 趋势惩罚 + 剩余容量) 最高者
        cands = []
        for sp, cost, base in (('COW', 400, 160), ('SHEEP', 500, 200), ('GOOSE', 300, 50)):
            prod = _prod_of[sp]
            if own[sp] >= cap[sp] or cash < cost: continue
            p_now = float(mkpx.get(prod, base)); ratio = p_now / base
            hist = _PX['hist'].get(prod, [])
            p_old = next((pp for d_, pp in reversed(hist) if d_ <= day - 3), None)
            slope = (p_now - p_old) / max(1.0, p_old) if p_old else 0.0
            if ratio < 0.7 or slope < -0.25: continue
            cands.append((ratio + 2.0 * min(0.0, slope) + 0.02 * (cap[sp] - own[sp]), sp, cost))
        if cands:
            _, sp, cost = max(cands)
            herd_o.append(['BUY_ANIMAL', sp, 1]); cash -= cost
    tmrw_o = [['BUY_PRODUCT', 'WHEAT', feed_tmrw]] if feed_tmrw > 0 else []
    # 4. 地 d7/d9 [引擎 LAND_PRICES 1000/2000]
    if day >= 7 and 'NE' not in uq and cash >= 1000:
        buys.append(['BUY_LAND']); cash -= 1000
    elif day >= 9 and 'NE' in uq and 'SW' not in uq and cash >= 2000:
        buys.append(['BUY_LAND']); cash -= 2000
    # 5. 种子(剩余预算; 种价固定 莓100/瓜80/麦10 [引擎CROPS]; 不买超过「空地 − 棚位预留 − 手中种子」)
    #    vN9g: 田地 d14 起 21→63 空格闲置、PLNT≈0, 而 v48 全程种瓜(66 件 $200+)与麦(215 件, d29 一天 $5.9k) [crop_trace/market_autopsy 0902]
    #    瓜 d3-17 持续补种到 20 株(种下 ≤d17 才能在 d27-29 收; 瓜市最深 $200+ 全程); 莓浪 d7-13 不变; d14-24 麦填满剩余空地(4 天一收 6 件)
    _n_struct = len(animals) + len(pastures_empty) + len(coops_empty)
    room = len([c for c in frees if c not in SHED]) - sum(seeds.values()) - max(0, max(_HERD_TOT.values()) - _n_struct)
    # 劳力上限(同浇水员分支): 浇水员数 ≈ 单位数 − 饲养员数(3 只/人); 每人 ~5.5 格; 手中种子已占名额
    _n_w_est = max(1, (1 + len(me['hands'])) - (-(-n_owned // 3)))
    room = min(room, max(0, int(5.5 * _n_w_est) - (n_straw + n_melon + n_wheat) - sum(seeds.values())))
    straw_have = n_straw + seeds.get('STRAWBERRY', 0)
    melon_have = n_melon + seeds.get('MELON', 0)
    if straw_have < 40 and cash >= 100 and room > 0:
        if 4 <= day <= 6 and hour == 9:
            buys.append(['BUY_SEED', 'STRAWBERRY', 1]); cash -= 100; room -= 1
        elif 7 <= day <= 13:
            k = min(40 - straw_have, int(cash // 100), room)
            if k > 0: buys.append(['BUY_SEED', 'STRAWBERRY', k]); cash -= 100 * k; room -= k
    if 3 <= day <= 17 and melon_have < 20 and cash >= 80 and room > 0:
        k = min(20 - melon_have, int(cash // 80), room)
        if k > 0: buys.append(['BUY_SEED', 'MELON', k]); cash -= 80 * k; room -= k
    wheat_have = n_wheat + seeds.get('WHEAT', 0)
    wheat_tgt = 6 if day < 14 else (6 + room if day <= 24 else 0)
    if 1 <= day <= 24 and wheat_have < wheat_tgt and cash >= 60 and room > 0:
        k = min(wheat_tgt - wheat_have, room, int(cash // 10))
        if k > 0: buys.append(['BUY_SEED', 'WHEAT', k]); cash -= 10 * k
    # 6. 余麦出售(超过明日口粮的部分; 无饲料缺口时)
    # 卖出线 = 买入目标 + 2 (滞回; 无滞回版实测 d0 整天买4卖4震荡, 现金被压在 $6 [feed_trace])
    sw = shed.get('WHEAT', 0) - (unfed_now + n_owned + 2)
    if sw > 0 and feed_need <= 0: sell('WHEAT', sw, _FLOOR['WHEAT'])
    # 装配: 卖单 → 饲料 → 雇工 → 其余; 截 10 条(超出引擎静默丢弃, 未雇满下一小时自动补)
    feed_o = [b for b in buys if b[0] == 'BUY_PRODUCT']
    rest_o = [b for b in buys if b[0] != 'BUY_PRODUCT']
    if day == 0 and hour == 0:
        market = (rest_o + hires)[:10]   # 开局 4 买 + 6 雇 = 恰 10 条; 饲料从 h1 起按缺口买
    else:
        market = (sells + feed_o + hires + herd_o + tmrw_o + rest_o)[:10]

    # ---- 单位: 定役分区 ----
    units = [tuple(me['farmer'])] + [tuple(h) for h in me['hands']]
    n_units = len(units)
    # 饲养员数按「拥有」的动物算(含仓内/背上), 破自举死锁
    n_owned_anim = n_anim + shed.get('COW', 0) + shed.get('SHEEP', 0) + shed.get('GOOSE', 0) + \
        sum(iv.get('COW', 0) + iv.get('SHEEP', 0) + iv.get('GOOSE', 0) for iv in invs)
    # 3 只/人: 4 只/人时 日课 4喂+4照料+4收肥+收产+当日 DROP 入仓 + 走路 > 24h, 每天漏喂 1 只 → 逃跑 [audit vN9c d21-24 畜 12→11]
    kd_div = 3
    n_keep = min(max(1 if n_owned_anim else 0, (n_owned_anim + kd_div - 1) // kd_div), max(1, n_units // 2))
    animals_sorted = sorted(animals, key=lambda a: (a[1], a[0]))
    # A刀: 连片承包(隔行切片让每个饲养员横穿全畜区, 参照=连片盒6-9格)
    clusters = []
    if n_keep:
        sz = -(-len(animals_sorted) // n_keep)
        clusters = [animals_sorted[i * sz:(i + 1) * sz] for i in range(n_keep)]
    # 浇水区: 作物格按 (x主序) 均分给其余单位
    worker_ids = list(range(n_units))
    keeper_ids = worker_ids[:n_keep]
    water_ids = worker_ids[n_keep:]
    service = sorted(set(critical + crops_unwatered + crops_fert + crops_harvest + weeds), key=lambda c: (c[0], c[1]))
    zone_of = {}
    if water_ids and service:
        # B刀: 静态条带分区 —— 按「全部作物格」的静态几何切竖条, 全天稳定;
        # 旧法按未服务清单切片, 服务推进使区界整日漂移, 单位画折线(4-5步/浇 的税源)
        all_plots = sorted({(x, y) for y in range(10) for x in range(10)
                            if isinstance(tiles[y][x], dict) and tiles[y][x].get('kind') in ('PLANT', 'WEED')},
                           key=lambda c: (c[0], c[1]))
        if all_plots:
            chunk = max(1, -(-len(all_plots) // len(water_ids)))
            static_zone = {}
            for zi, wid in enumerate(water_ids):
                for c in all_plots[zi * chunk:(zi + 1) * chunk]:
                    static_zone[c] = wid
            for c in service:
                zone_of[c] = static_zone.get(c, water_ids[0])

    claimed = set()
    # 放置编排(原来四套机制叠加无人负责: 通用①②/饲养员在仓乱领/末尾 PASS 建棚每小时换人走不到 ⇒ 3 只动物在仓里坐一整天 [feed_trace d1]):
    # 待建 = 待安置动物 − 空棚; 目标格 = 离仓 access (4,4) 最近的空格(含 access 格本身: 顶级布局, 饲养员原地 DROP);
    # 建棚人 = 离目标最近的浇水员(饲养员不征用), 每小时确定性重算 ⇒ 天然粘性; 建棚免费即时 [引擎L499]
    build_plan = {}
    _wait_p = shed.get('COW', 0) + shed.get('SHEEP', 0) + sum(iv.get('COW', 0) + iv.get('SHEEP', 0) for iv in invs)
    _wait_c = shed.get('GOOSE', 0) + sum(iv.get('GOOSE', 0) for iv in invs)
    need_p = max(0, _wait_p - len(pastures_empty)); need_c = max(0, _wait_c - len(coops_empty))
    if need_p + need_c:
        cand = sorted(frees, key=lambda c: (abs(c[0] - 4) + abs(c[1] - 4), c[1], c[0]))
        targets = [(c, 'BUILD_PASTURE') for c in cand[:need_p]] + [(c, 'BUILD_COOP') for c in cand[need_p:need_p + need_c]]
        avail = list(water_ids) if water_ids else list(range(n_units))
        for t, kd in targets:
            if not avail: break
            u = min(avail, key=lambda ui: abs(units[ui][0] - t[0]) + abs(units[ui][1] - t[1]))
            avail.remove(u); build_plan[u] = (t, kd); claimed.add(t)
    ops = []
    idle_w = []   # 本小时无区内活的浇水员 → 循环后统一派种植/照料
    # 肥跑腿: 离仓最近的 2 个浇水员(每小时重算; 领了肥的人在 has_fert 分支里就近施完自然归位)
    fert_runners = set(sorted(water_ids, key=lambda ui: abs(units[ui][0] - 4) + abs(units[ui][1] - 4))[:2])
    # 可种格与种子预算(循环前算一次, 浇水员分支与循环后闲人共用): 棚位预留 R 格, 作物占其次近的格
    _n_struct2 = len(animals) + len(pastures_empty) + len(coops_empty)
    _R = max(0, max(_HERD_TOT.values()) - _n_struct2)
    _near = sorted([c for c in frees if c not in SHED], key=lambda c: (abs(c[0] - 4) + abs(c[1] - 4), c[1], c[0]))
    crop_free = _near[_R:]
    budget = {crop: (seeds.get(crop, 0) if ok else 0)
              for crop, ok in (('STRAWBERRY', day <= 13), ('MELON', day <= 17), ('WHEAT', day <= 24))}
    # 劳力上限: 每个浇水员 ~5.5 格(实测 8 人 46 格无死株, 50+ 格新瓜浇不到→连死成草 [crop_trace vN9g]); 超出不种
    plant_slots = [max(0, int(5.5 * len(water_ids)) - (n_straw + n_melon + n_wheat))]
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
        if op is None and ui in build_plan:
            t, kd = build_plan[ui]
            op = go(t, [kd])
        # 收官日: 最后一次调用 d29 h22, 手上物夜里入仓 = 永远卖不掉(实测 d29 h23 手上 40 件) ⇒ h>=15 全员背着产品的去 DROP
        if op is None and day >= 29 and hour >= 15 and sum(inv.get(k, 0) for k in _PRODUCTS) > 0:
            if (fx, fy) in SHED: op = ['DROP']
            else:
                t = min(SHED, key=lambda c: abs(c[0]-fx)+abs(c[1]-fy))
                op = [_mv(fx, fy, t[0], t[1])]
        if op: ops.append(op); continue
        if ui in keeper_ids and clusters:
            cl = clusters[keeper_ids.index(ui)]
            # 需要麦先领
            # d0 不喂: 首产前照料奖励封顶 max_held(牛8天/羊6天 ≥ 需要的5), d0 那份多余; 省下的钱是 d1 雇工费 [引擎 _daily_refresh_animals]
            need_w = 0 if day == 0 else sum(1 for a in cl if not a[3])
            if need_w and inv.get('WHEAT', 0) == 0 and shed.get('WHEAT', 0) > 0:
                t = min(SHED, key=lambda c: abs(c[0]-fx)+abs(c[1]-fy))
                m = _mv(fx, fy, t[0], t[1])
                if m: op = [m]
                else:
                    # 只领本群未喂数(旧法一次领6把仓掏空, 第二个饲养员白跑), 并扣本步仓账
                    k = min(need_w, shed.get('WHEAT', 0))
                    shed['WHEAT'] = shed.get('WHEAT', 0) - k
                    op = ['PICKUP', 'WHEAT', k]
            else:
                for cx, cy, sp, fed, cared, fert, yld in cl:
                    if day > 0 and not fed and inv.get('WHEAT', 0) > 0: op = go((cx, cy), ['FEED']); break
                    if not cared and day < 8: op = go((cx, cy), ['CARE']); break
                    if fert: op = go((cx, cy), ['COLLECT_FERTILIZER']); break
                    if yld > 0: op = go((cx, cy), ['HARVEST']); break
                    if not cared: op = go((cx, cy), ['CARE']); break
                # 当日入仓: 背包里的肥/奶/毛/蛋 走到 access 格 DROP(整包入仓 [引擎 DROP]), 当天即可卖;
                # 旧法夜里才自动入仓 ⇒ 一切收入晚一天(参照 d1 起每天卖 5 肥, 我们 d2 起)
                if op is None and sum(inv.get(k, 0) for k in ('FERTILIZER', 'MILK', 'WOOL', 'EGG')) > 0:
                    if (fx, fy) in SHED: op = ['DROP']
                    else:
                        t = min(SHED, key=lambda c: abs(c[0]-fx)+abs(c[1]-fy))
                        op = [_mv(fx, fy, t[0], t[1])]
                if op is None and (pastshed[0] > 0 or goose_shed[0] > 0) and (fx, fy) not in SHED:
                    # 仓有滞留动物 -> 去取
                    t = min(SHED, key=lambda c: abs(c[0]-fx)+abs(c[1]-fy))
                    op = [_mv(fx, fy, t[0], t[1]) or 'PASS']
                elif op is None and (fx, fy) in SHED:
                    if pastshed[0] > 0 and pastures_empty:
                        sp = 'COW' if shed.get('COW', 0) > 0 else 'SHEEP'
                        pastshed[0] -= 1
                        op = ['PICKUP', sp, 1]
                    elif goose_shed[0] > 0:
                        goose_shed[0] -= 1
                        op = ['PICKUP', 'GOOSE', 1]
        elif ui in water_ids:
            mine = [c for c in service if zone_of.get(c) == ui and c not in claimed]
            # C刀 位置优先: 最近的有活之格, 干该格的头等活(参照=扫到哪干到哪; 旧法类型级联+取列表首元素=双重走路税)
            pick = None; act = None
            crit_set = set(critical); unw_set = set(crops_unwatered)
            harv_set = set(crops_harvest); fert_set = set(crops_fert); weed_set = set(weeds)
            crit_mine = [c for c in mine if c in crit_set]
            if crit_mine:
                pick = min(crit_mine, key=lambda c: abs(c[0]-fx)+abs(c[1]-fy)); act = ['WATER']
            # 施肥 = 莓每次产出 +2 而非 +1 [引擎 _daily_refresh_plants]: v48 每株卖 8 件 vs 我们 4.4 件(同局 30 株, 差 113 件 ≈ $17k)
            # 旧法把施肥排在「区内所有浇水+收获之后」且每人各自跑仓 ⇒ 浇水员到 h17 才闲下来, 仓里 16 肥/13 株到期整天没人动 [fert_trace d16]
            # 新法: 背包有肥 → 全场就近施(优先级仅次于救命水); 领肥只由离仓最近的 2 个「肥跑腿」做, 一次领够全场到期数
            # 顺序: 救命水 → 本区浇水 → 有种子就种 → 施肥 → 收获/除草(收获可等几小时, 种晚一天少长一天)
            # 旧法种植只给「完全闲下来」的人: 种子握到 d28(莓 8/瓜 6/麦 10 颗)、地上 18-57 空格 [crop_trace vN9g]
            if not pick:
                unw_mine = [c for c in mine if c in unw_set]
                if unw_mine:
                    pick = min(unw_mine, key=lambda c: abs(c[0]-fx)+abs(c[1]-fy)); act = ['WATER']
            if not pick and hour <= 20 and plant_slots[0] > 0:
                crop = next((cr for cr in ('STRAWBERRY', 'MELON', 'WHEAT') if budget.get(cr, 0) > 0), None)
                cf = [c for c in crop_free if c not in claimed]
                if crop and cf:
                    pick = min(cf, key=lambda c: abs(c[0]-fx)+abs(c[1]-fy)); act = ['PLANT', crop]
                    budget[crop] -= 1; plant_slots[0] -= 1
            if not pick and inv.get('FERTILIZER', 0) > 0:
                due_any = [c for c in crops_fert if c not in claimed]
                if due_any:
                    pick = min(due_any, key=lambda c: abs(c[0]-fx)+abs(c[1]-fy)); act = ['FERTILIZE']
            if not pick:
                actionable = [c for c in mine if c in harv_set or c in weed_set]
                if actionable:
                    pick = min(actionable, key=lambda c: abs(c[0]-fx)+abs(c[1]-fy))
                    if pick in unw_set: act = ['WATER']
                    elif pick in harv_set: act = ['HARVEST']
                    else: act = ['DIG']
                else:
                    due_any = [c for c in crops_fert if c not in claimed]
                    if due_any and shed.get('FERTILIZER', 0) > 0 and ui in fert_runners:
                        t = min(SHED, key=lambda c: abs(c[0]-fx)+abs(c[1]-fy))
                        m = _mv(fx, fy, t[0], t[1])
                        if m:
                            ops.append([m]); continue
                        take_n = min(len(due_any), shed.get('FERTILIZER', 0), 8)
                        shed['FERTILIZER'] = shed.get('FERTILIZER', 0) - take_n
                        ops.append(['PICKUP', 'FERTILIZER', take_n]); continue
            # 全场当日新种未浇格(区外也管): 种下当天没浇夜里即死 [引擎 consecutive_unwatered>=2, 种植日记 1]
            if not pick:
                crit_any = [c for c in critical if c not in claimed]
                if crit_any:
                    pick = min(crit_any, key=lambda c: abs(c[0]-fx)+abs(c[1]-fy)); act = ['WATER']
            if not pick:
                for c in mine:
                    if c in weeds: pick, act = c, ['DIG']; break
            if pick:
                claimed.add(pick)
                op = go(pick, act)
        if op is None and ui in water_ids:
            idle_w.append(ui); ops.append(None); continue
        if op is None:
            # 闲役: 就近照料未照料动物(区外也行)
            uncared = [(a[0], a[1]) for a in animals if not a[4] and (a[0], a[1]) not in claimed]
            if uncared:
                t = min(uncared, key=lambda c: abs(c[0]-fx)+abs(c[1]-fy)); claimed.add(t)
                op = go(t, ['CARE'])
            else:
                op = ['PASS']
        ops.append(op)

    # 种植编排(循环后, 只用闲置浇水员): 目标格序固定(离仓最远优先, 棚从仓往外长两者中间相遇) + 每格派最近的闲人 ⇒ 粘性;
    # 旧法每人各选「最远格」每小时换目标, 单位在两远角间来回走不到: 手握 29 颗种/地上 49 空格/日种 0-1 [crop_trace];
    # h<=20 才种(要留 ≥3 小时给当日浇水); 每作物本小时种数 ≤ 手中种子(超量则整批作废 [引擎 atomic PLANT])
    def _go_u(ui, t, act):
        m = _mv(units[ui][0], units[ui][1], t[0], t[1])
        return [m] if m else act
    if idle_w and hour <= 20:
        # 场地几何: 一切围着仓长(单位每晨在仓出生, 参照走路 1.4 步/活): 棚占离仓最近格, 作物占其次近格, 为棚预留 R 格;
        # 「作物种最远角 + 按目标找最近的人」实测浇水员沿第0行横穿全图 8 小时 [unit_trace d9]
        # 按「终局畜群上限」预留(不是当日参照): 只按当日预留时, 后买的 4 只被挤到莓田外围 ⇒ 饲养员横穿田地 [feed_trace vN9c d10]
        # crop_free/budget 在循环前算好并与浇水员分支共用(同一小时同作物 PLANT 总数 ≤ 手中种子, 否则整批作废 [引擎 atomic PLANT])
        crop_free = [c for c in crop_free if c not in claimed]
        assigned = []
        for u in sorted(idle_w, key=lambda ui: abs(units[ui][0] - 4) + abs(units[ui][1] - 4)):
            crop = next((cr for cr in ('STRAWBERRY', 'MELON', 'WHEAT') if budget[cr] > 0), None)
            if crop is None or not crop_free or plant_slots[0] <= 0: break
            t = min(crop_free, key=lambda c: abs(c[0] - units[u][0]) + abs(c[1] - units[u][1]))
            crop_free.remove(t); claimed.add(t); budget[crop] -= 1; plant_slots[0] -= 1; assigned.append(u)
            ops[u] = _go_u(u, t, ['PLANT', crop])
        idle_w = [u for u in idle_w if u not in assigned]
    for ui in idle_w:
        fx, fy = units[ui]
        uncared = [(a[0], a[1]) for a in animals if not a[4] and (a[0], a[1]) not in claimed]
        if uncared:
            t = min(uncared, key=lambda c: abs(c[0]-fx)+abs(c[1]-fy)); claimed.add(t)
            ops[ui] = _go_u(ui, t, ['CARE'])
        else:
            ops[ui] = ['PASS']

    return {'farmer': ops[0], 'hands': ops[1:], 'market': market}
