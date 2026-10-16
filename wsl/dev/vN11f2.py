# vN11f2 = vN11p 模板 + prior_F1b.json(F1 复刻 b 版, 见 state_trace 对照)
# 由 tools/param_search.py(CEM, 大竞技场同尺配对钱差)搜出的参数, 来源 /mnt/d/kaggle/data/search/cem_0903_best.json; gen=8 train_delta=7798.231707317074 valid=[[1400074, -14820.80081300813, -23454.357723577235], [1400111, -17615.434959349594, -24922.72357723577]]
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
_HERD_TOT = {0: 4, 3: 6, 4: 8, 7: 9, 9: 10, 10: 12, 11: 14, 12: 15}
# 共享价格日历史(模块态, d0 h0 重置; 竞技场每局新鲜加载模块, 天梯每局独立进程)
_PX = {'hist': {}}
# 统一价值派工的估值参数(vN10; 旧 if-链规则全部折成这些数, 单位 $)
_V = {'water': 44.05252368165509, 'feed': 164.41899613465503, 'care_k': 0.8299923159395344, 'collect_min': 28.772386290140844, 'fert_k': 0.617897182848416, 'dig': 8.242579212163555, 'build': 330.2247068833102, 'place': 308.08735725863835, 'fetch': 139.30605247908005, 'wheat_k': 6, 'fert_take': 7, 'drop_k': 0.13607365122153142, 'plant_straw': 142.71397712650733, 'plant_melon': 323.4503822989803, 'plant_wheat': 62.118273051304676, 'walk': 21.542905791746396, 'stick': 28.84722465893215}
_LAST = {}
# 搜索旋钮(L1 层 6 个; 与 _V 一起由 tools/param_search.py 注入)
_P = {'herd_scale': 1.0128921680143237, 'straw_cap': 34, 'melon_cap': 20, 'floor_scale': 0.3, 'fert_res': 3, 'hands_late': 12, 'melon_day_end': 6, 'vol_k': 99.0, 'wheat_cap': 27, 'd0_cows': 2, 'd0_sheep': 2, 'd0_melons': 12, 'd0_wheat': 7, 'd0_straw': 0, 'hands_early': 6, 'hands_mid': 10, 'melon_wave2_day': 7, 'melon_wave2': 8, 'straw_start': 5, 'straw_wave': 7, 'cap_cow': 10, 'cap_sheep': 4, 'cap_goose': 0, 'land_day1': 6, 'land_day2': 11, 'hands_mid_day': 5, 'wheat_cut_early': 3, 'wheat_cut_late': 4, 'herd_end_day': 16, 'herd_ratio_min': 0.0, 'herd_slope_min': -9.0, 'straw_daily': 40, 'hands_late_k': 5, 'press_half': 0.99, 'press_zero': 1.0, 'endgame_day': 24, 'sell_cap_k': 1.0, 'floor_milk': 1.0, 'floor_wool': 1.0, 'floor_straw': 1.0, 'floor_egg': 1.0, 'floor_melon': 1.0, 'floor_fert': 1.0, 'feed_buf_k': 3.0, 'reserve_days': 3, 'plant_labor_k': 3.3, 'late_k': 2.0, 'water_dying_k': 6.0, 'harv_full_k': 0.9, 'harv_part_k': 0.5}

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
                        wh_cut = _P['wheat_cut_early'] if (crop == 'WHEAT' and day < 8) else _P['wheat_cut_late']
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
        pf = 0.0 if press >= _P['press_zero'] else (0.5 if press >= _P['press_half'] else 1.0)
        tf = min(1.0, max(0.0, (_P['endgame_day'] + 4 - day) / 4.0))
        fac = min(pf, tf)
        _FLM = {'MILK': _P['floor_milk'], 'WOOL': _P['floor_wool'], 'STRAWBERRY': _P['floor_straw'], 'EGG': _P['floor_egg'], 'MELON': _P['floor_melon'], 'FERTILIZER': _P['floor_fert']}
        def fl(item): return max(1.0, _FLOOR[item] * _P['floor_scale'] * _FLM.get(item, 1.0) * fac)
        def cp(item, base):
            have = shed.get(item, 0)
            return have if fac < 1.0 else max(base, int(have * _P['sell_cap_k']))
        open_all = fac < 1.0
        # 莓/奶挪出 h0: h0 的 10 条额度留给雇工
        if open_all or hour in (3, 11, 19): sell('STRAWBERRY', shed.get('STRAWBERRY', 0), fl('STRAWBERRY'), cp('STRAWBERRY', 8))
        if open_all or hour in (3, 15): sell('MILK', shed.get('MILK', 0), fl('MILK'), cp('MILK', 8))
        if open_all or hour in (1, 13): sell('WOOL', shed.get('WOOL', 0), fl('WOOL'), cp('WOOL', 6))
        if open_all or hour in (2, 14): sell('EGG', shed.get('EGG', 0), fl('EGG'), cp('EGG', 8))
        sell('MELON', shed.get('MELON', 0), fl('MELON'), cp('MELON', 6))
        # 肥料留仓 = 当前待施目标数 + 4(明日到期的), 只卖超出部分; 收官 d27+ 全卖
        fk = (len(crops_fert) + _P['fert_res']) if 8 <= day <= 26 else 0
        sell('FERTILIZER', shed.get('FERTILIZER', 0) - fk, fl('FERTILIZER'), cp('FERTILIZER', 99))
    # 拥有的动物(场上+仓内+背上)
    own = {'COW': n_cow + shed.get('COW', 0), 'SHEEP': n_sheep + shed.get('SHEEP', 0), 'GOOSE': n_goose + shed.get('GOOSE', 0)}
    for iv in invs:
        for sp in own: own[sp] += iv.get(sp, 0)
    n_owned = own['COW'] + own['SHEEP'] + own['GOOSE']
    if day == 0 and hour == 0:
        # 开局参数化(vN11p): 牛/羊/瓜/麦/莓 数量与前 3 天雇工数全部可搜(顶级克隆家族 = 2牛+2羊+12瓜+麦, 无莓, 雇 4-5)
        _o = [['BUY_ANIMAL', 'COW', _P['d0_cows']], ['BUY_ANIMAL', 'SHEEP', _P['d0_sheep']], ['BUY_SEED', 'MELON', _P['d0_melons']],
              ['BUY_SEED', 'WHEAT', _P['d0_wheat']], ['BUY_SEED', 'STRAWBERRY', _P['d0_straw']]]
        buys += [o for o in _o if o[2] > 0]
        n_owned += _P['d0_cows'] + _P['d0_sheep']
    # 1. 饲料: 只买缺口 = (今日未喂 + 待放置) − 仓内麦 − 背上麦; h>=18 备明日口粮(背上麦夜里入仓)
    wheat_have = shed.get('WHEAT', 0) + sum(iv.get('WHEAT', 0) for iv in invs)
    # 未放置(当日新买)的动物当日不吃(新动物 consecutive_unfed=0, 参照 d0 FEED=0), 只算明日口粮
    unfed_now = 0 if day == 0 else sum(1 for a in animals if not a[3])   # d0 不喂(见饲养员注)
    # 两段: 今日缺口(排雇工之前) + 明日整份口粮(排雇工/牲畜之后、种子之前) = 有界 1-2 天缓冲
    # 零缓冲版实测饿逃(傍晚口粮被种子单吃掉→次晨无麦→饲养员空跑 [attic/vN9a_feedstarve]);
    # 整份并在雇工前实测 d1 雇工被饲料单吃光(U=4) ⇒ 拆两段
    feed_today = max(0, unfed_now - wheat_have)
    feed_tmrw = max(0, unfed_now + int(round(n_owned * _P['feed_buf_k'])) - wheat_have) - feed_today
    feed_need = feed_today + feed_tmrw
    wheat_px = _price('WHEAT', mkinv.get('WHEAT', 10000) - 1) + 1
    if feed_today > 0: buys.append(['BUY_PRODUCT', 'WHEAT', feed_today])
    # 2. 圈存: 今日剩余雇工费(逐个 fib [引擎 _hire_cost]) + 傍晚起明日首6工 $20 + 零头 $30
    want = _P['hands_early'] if day < _P['hands_mid_day'] else (_P['hands_mid'] if day < 10 else _P['hands_late'])
    # 晚期按活雇(vN9i): d25 起莓陆续枯死、PASS 60-120/天, 12 工 $376/天 白付 [audit vN9f d27]
    # 需求 = 饲养员(3 只/人) + 浇水员(每 5 格 1 人, 至少 2) + 1; 第 k 个工的边际工资 fib(k) 由这一步隐含限制
    if day >= 24:
        _n_plots = n_straw + n_melon + n_wheat
        want = min(_P['hands_late'], max(4, -(-n_owned // 3) + max(2, -(-_n_plots // _P['hands_late_k'])) + 2))   # +2 余量: +1 时 d27 漏喂 1 只 [audit]
    hired = me.get('hires_today', 0)
    fib = [1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89, 144, 233, 377, 610, 987, 1597, 2584, 4181, 6765]  # 20 项: hands_late 上界放宽后第 14 个工曾越界 [0902 搜索冒烟]
    hire_cost = sum(fib[k] for k in range(hired, want))
    reserve = hire_cost + (20 if hour >= 18 else 0) + 30
    cash = money + est[0] - max(0, feed_need) * wheat_px - reserve
    if day == 0 and hour == 0: cash -= 400 * _P['d0_cows'] + 500 * _P['d0_sheep'] + 80 * _P['d0_melons'] + 10 * _P['d0_wheat'] + 100 * _P['d0_straw']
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
    _base_px = {'MILK': 160, 'WOOL': 200, 'EGG': 50}
    for sp in ('COW', 'SHEEP', 'GOOSE'):
        room = _cons[_prod_of[sp]] - _yield[sp] * opp_cnt[sp]
        cap[sp] = int(max(0, min(10, room // _yield[sp])))
        # 规模修正(vN11a): 流量平衡是软偏好不是硬顶 —— 只要该品现价×日产 ≥ vol_k×麦价(压价市场里仍覆盖饲料)就允许买到 10.
        # 证据: 同局 kenjo 奶 307 vs 我们 129, 他 d10 已 9 牛; 我们按「城镇消费−对手产量」把牛封在 0-3 [market_autopsy 1500000]
        if float(mkpx.get(_prod_of[sp], _base_px[_prod_of[sp]])) * _yield[sp] >= _P['vol_k'] * wheat_px:
            cap[sp] = 10
        cap[sp] = max(cap[sp], _P['cap_' + sp.lower()])   # 普查先验: F1 牛10羊4鹅0 不看店
    _tot_target = int(round(_P['herd_scale'] * _HERD_TOT[max(k for k in _HERD_TOT if k <= day)]))
    ref = (cap['COW'], cap['SHEEP'], cap['GOOSE'])
    herd_o = []
    if 1 <= day <= _P['herd_end_day'] and 5 <= hour <= 21 and n_owned < _tot_target:
        # 选种: 上限内、现价/基价 ≥0.7 且 3 天内没塌 ≥25%, 取 (价比 + 趋势惩罚 + 剩余容量) 最高者
        cands = []
        for sp, cost, base in (('COW', 400, 160), ('SHEEP', 500, 200), ('GOOSE', 300, 50)):
            prod = _prod_of[sp]
            if own[sp] >= cap[sp] or cash < cost: continue
            p_now = float(mkpx.get(prod, base)); ratio = p_now / base
            hist = _PX['hist'].get(prod, [])
            p_old = next((pp for d_, pp in reversed(hist) if d_ <= day - 3), None)
            slope = (p_now - p_old) / max(1.0, p_old) if p_old else 0.0
            if ratio < _P['herd_ratio_min'] or slope < _P['herd_slope_min']: continue
            cands.append((ratio + 2.0 * min(0.0, slope) + 0.02 * (cap[sp] - own[sp]), sp, cost))
        if cands:
            _, sp, cost = max(cands)
            herd_o.append(['BUY_ANIMAL', sp, 1]); cash -= cost
    tmrw_o = [['BUY_PRODUCT', 'WHEAT', feed_tmrw]] if feed_tmrw > 0 else []
    # 4. 地 d7/d9 [引擎 LAND_PRICES 1000/2000]
    if day >= _P['land_day1'] and 'NE' not in uq and cash >= 1000:
        buys.append(['BUY_LAND']); cash -= 1000
    elif day >= _P['land_day2'] and 'NE' in uq and 'SW' not in uq and cash >= 2000:
        buys.append(['BUY_LAND']); cash -= 2000
    # 5. 种子(剩余预算; 种价固定 莓100/瓜80/麦10 [引擎CROPS]; 不买超过空地数)
    room = len([c for c in frees if c not in SHED]) - sum(seeds.values())
    straw_have = n_straw + seeds.get('STRAWBERRY', 0)
    # 瓜二批(普查 F1: d6-7 追加 8 颗到 20; F3/F4: d10 追加到 12)
    if day == _P['melon_wave2_day'] and _P['melon_wave2'] > 0 and cash >= 80 and room > 0:
        k = min(_P['melon_wave2'] - (n_melon + seeds.get('MELON', 0) - _P['melon_cap'] if n_melon + seeds.get('MELON', 0) > _P['melon_cap'] else 0), int(cash // 80), room)
        if k > 0: buys.append(['BUY_SEED', 'MELON', k]); cash -= 80 * k; room -= k
    if 3 <= day <= _P['melon_day_end'] and n_melon + seeds.get('MELON', 0) < _P['melon_cap'] and cash >= 80 and room > 0:
        k = min(_P['melon_cap'] - n_melon - seeds.get('MELON', 0), int(cash // 80), room)
        if k > 0: buys.append(['BUY_SEED', 'MELON', k]); cash -= 80 * k; room -= k
    if straw_have < _P['straw_cap'] and cash >= 100 and room > 0:
        if _P['straw_start'] <= day < _P['straw_wave'] and hour == 9:
            buys.append(['BUY_SEED', 'STRAWBERRY', 1]); cash -= 100; room -= 1
        elif _P['straw_wave'] <= day <= 13:
            k = min(_P['straw_cap'] - straw_have, _P['straw_daily'], int(cash // 100), room)
            if k > 0: buys.append(['BUY_SEED', 'STRAWBERRY', k]); cash -= 100 * k; room -= k
    # 麦作为量产作物(vN11a): 同局 kenjo 卖麦 386 件 vs 我们 42 [market_autopsy]; 4 天一收 6 件, 派工按估值自然接手
    if 1 <= day <= 25 and (n_wheat + seeds.get('WHEAT', 0)) < _P['wheat_cap'] and cash >= 60 and room > 0:
        k = min(_P['wheat_cap'] - n_wheat - seeds.get('WHEAT', 0), room)
        if k > 0: buys.append(['BUY_SEED', 'WHEAT', k]); cash -= 10 * k
    # 6. 余麦出售(超过明日口粮的部分; 无饲料缺口时)
    # 卖出线 = 买入目标 + 2 (滞回; 无滞回版实测 d0 整天买4卖4震荡, 现金被压在 $6 [feed_trace])
    sw = shed.get('WHEAT', 0) - (unfed_now + n_owned + 2)
    if sw > 0 and feed_need <= 0: sell('WHEAT', sw, _FLOOR['WHEAT'])
    # 装配: 卖单 → 饲料 → 雇工 → 其余; 截 10 条(超出引擎静默丢弃, 未雇满下一小时自动补)
    feed_o = [b for b in buys if b[0] == 'BUY_PRODUCT']
    rest_o = [b for b in buys if b[0] != 'BUY_PRODUCT']
    if day == 0 and hour == 0:
        market = (rest_o + hires)[:10]   # 开局 ≤5 买 + 雇工, 超 10 条的雇工 h1 自动补
    else:
        market = (sells + feed_o + hires + herd_o + tmrw_o + rest_o)[:10]

    # ==== 单位: 统一价值派工(vN10) ====
    # 原则(USER 0902 夜):不再堆 if-链——代码位置即优先级, 34 条规则互斥 9 处且逐条消解在配对钱差上中性/为负。
    # 现在: 每小时列出全部待办任务, 每项带 $ 估值(来自当前共享市场价与引擎机制), 每个单位对每项算 效用 = 估值 − 走路成本;
    # 全局贪心拍卖: 反复取效用最高的 (单位,任务) 对, 直到无正效用. 旧规则里的知识全部变成估值参数(见 _V), 不再有分支次序.
    units = [tuple(me['farmer'])] + [tuple(h) for h in me['hands']]
    n_units = len(units)
    if day == 0 and hour == 0: _LAST.clear()
    px = lambda it, d: float(mkpx.get(it, d))
    p_straw, p_melon, p_wheat = px('STRAWBERRY', 120), px('MELON', 250), px('WHEAT', 25)
    p_prod = {'COW': px('MILK', 160), 'SHEEP': px('WOOL', 200), 'GOOSE': px('EGG', 50)}
    p_fert = px('FERTILIZER', 100)
    _MAXH = {'COW': 6, 'SHEEP': 6, 'GOOSE': 4}
    shed_left = dict(shed)
    n_struct = len(animals) + len(pastures_empty) + len(coops_empty)
    _tgt3 = int(round(_P['herd_scale'] * _HERD_TOT[max(k for k in _HERD_TOT if k <= day + _P['reserve_days'])]))  # 棚位只预留未来 3 天要建的(F1-set 实测: 预留 11 格把麦/瓜种压到 d8 才种, 瓜二批 room<=0 买不到)
    R = max(0, min(int(round(_P['herd_scale'] * max(_HERD_TOT.values()))), _tgt3) - n_struct)
    near_free = sorted([c for c in frees if c not in SHED], key=lambda c: (abs(c[0] - 4) + abs(c[1] - 4), c[1], c[0]))
    crop_free = near_free[R:]
    n_plots = n_straw + n_melon + n_wheat
    labor_fac = 1.0 if n_plots < _P['plant_labor_k'] * max(1, n_units - 1) else 0.35   # 作物数逼近浇水劳力上限时压低种植估值(vN9g 教训)

    tasks = []   # dict: kind, tile, act, val, need(None/'WHEAT'/'FERT'/('CARRY',sp)), pool(None/名字)
    def T(kind, tile, act, val, need=None, pool=None):
        tasks.append({'kind': kind, 'tile': tile, 'act': act, 'val': float(val), 'need': need, 'pool': pool})
    late = _P['late_k'] if hour >= 18 else 1.0
    for zx, zy in zones:
        for dy in range(5):
            for dx in range(5):
                x, y = zx + dx, zy + dy
                t = tiles[y][x]
                if not isinstance(t, dict): continue
                k = t.get('kind')
                if k == 'PLANT':
                    crop = t.get('crop', ''); age = day - t.get('planted_day', day)
                    yu = t.get('yield_units', 0); cu = t.get('consecutive_unwatered', 0)
                    pv = {'STRAWBERRY': p_straw, 'MELON': p_melon, 'WHEAT': p_wheat}.get(crop, 20)
                    if not t.get('watered_today', False) and not (crop == 'MELON' and age >= 10) and not (crop == 'WHEAT' and age >= 4):
                        # 浇水 = 保株(连续 2 个未浇日即死) + 当日施肥加成生效; 新种/已欠一日 ⇒ 今晚必死
                        dying = (age <= 0) or (cu >= 1)
                        T('WATER', (x, y), ['WATER'], (_V['water'] + 0.3 * pv) * (_P['water_dying_k'] if dying else 1.0) * late)
                    if crop == 'STRAWBERRY' and yu > 0:
                        T('HARVEST', (x, y), ['HARVEST'], yu * p_straw * (_P['harv_full_k'] if yu >= 4 else _P['harv_part_k']))
                    elif crop == 'MELON' and age >= 10:
                        T('HARVEST', (x, y), ['HARVEST'], max(1, yu) * p_melon * 0.9)
                    elif crop == 'WHEAT' and age >= (3 if day < 8 else 4):
                        T('HARVEST', (x, y), ['HARVEST'], max(1, yu) * p_wheat * 0.8)
                    fu = t.get('fertilized_until_day', -1)
                    if crop == 'STRAWBERRY' and 8 <= age <= 15 and fu < day:
                        T('FERTILIZE', (x, y), ['FERTILIZE'], _V['fert_k'] * p_straw, need='FERT')
                    elif crop == 'MELON' and 5 <= age <= 9 and fu < day and yu < 6:
                        T('FERTILIZE', (x, y), ['FERTILIZE'], _V['fert_k'] * p_melon * 0.6, need='FERT')
                elif k == 'WEED':
                    T('DIG', (x, y), ['DIG'], _V['dig'])
                elif k in ('PASTURE', 'COOP') and t.get('animal'):
                    sp = t['animal']
                    if day > 0 and not t.get('fed_today', False):
                        # 喂 = 保畜(连续 2 个未喂日逃跑, 畜值 $300-500 + 余期产出) + 当日照料奖励条件
                        T('FEED', (x, y), ['FEED'], (_V['feed'] + (450.0 if t.get('consecutive_unfed', 0) >= 1 else 0.0)) * late, need='WHEAT')
                    if not t.get('cared_today', False):
                        T('CARE', (x, y), ['CARE'], _V['care_k'] * p_prod[sp] * late)
                    if t.get('fertilizer_available', False):
                        T('COLLECT_FERTILIZER', (x, y), ['COLLECT_FERTILIZER'], max(p_fert, _V['collect_min']))
                    yu = t.get('yield_units', 0)
                    if yu > 0:
                        T('HARVEST', (x, y), ['HARVEST'], yu * p_prod[sp] * (_P['harv_full_k'] if yu >= _MAXH[sp] - 1 else _P['harv_part_k'] * 0.8))
    # 物流/放置(仓位任务; tile 取最近仓格由单位决定)
    unfed_total = sum(1 for a in animals if not a[3]) if day > 0 else 0
    due_total = sum(1 for x in tasks if x['kind'] == 'FERTILIZE')
    wait_p = shed.get('COW', 0) + shed.get('SHEEP', 0) + sum(iv.get('COW', 0) + iv.get('SHEEP', 0) for iv in invs)
    wait_c = shed.get('GOOSE', 0) + sum(iv.get('GOOSE', 0) for iv in invs)
    for _ in range(max(0, wait_p - len(pastures_empty))):
        T('BUILD', None, ['BUILD_PASTURE'], _V['build'], pool='build_p')
    for _ in range(max(0, wait_c - len(coops_empty))):
        T('BUILD', None, ['BUILD_COOP'], _V['build'], pool='build_c')
    pools = {'WHEAT': shed.get('WHEAT', 0), 'FERT': shed.get('FERTILIZER', 0), 'ANIMAL_P': shed.get('COW', 0) + shed.get('SHEEP', 0),
             'ANIMAL_C': shed.get('GOOSE', 0), 'PLANT_STRAWBERRY': seeds.get('STRAWBERRY', 0) if day <= 13 else 0,
             'PLANT_MELON': seeds.get('MELON', 0) if day <= 17 else 0, 'PLANT_WHEAT': seeds.get('WHEAT', 0) if day <= 24 else 0}
    free_slots = {'build_p': sorted(frees, key=lambda c: (abs(c[0] - 4) + abs(c[1] - 4), c[1], c[0])),
                  'build_c': sorted(frees, key=lambda c: (abs(c[0] - 4) + abs(c[1] - 4), c[1], c[0]))}

    def dist(a, b): return abs(a[0] - b[0]) + abs(a[1] - b[1])
    def shed_near(u): return min(SHED, key=lambda c: dist(u, c))
    def carried_value(inv_):
        return sum(inv_.get(k, 0) * {'MILK': p_prod['COW'], 'WOOL': p_prod['SHEEP'], 'EGG': p_prod['GOOSE'],
                                     'STRAWBERRY': p_straw, 'MELON': p_melon, 'WHEAT': p_wheat, 'FERTILIZER': p_fert}.get(k, 0) for k in _PRODUCTS)

    def unit_options(ui, inv_):
        u = units[ui]; opts = []
        cw = _V['walk']
        for ti, x in enumerate(tasks):
            if x.get('taken'): continue
            if x['need'] == 'WHEAT' and inv_.get('WHEAT', 0) <= 0: continue
            if x['need'] == 'FERT' and inv_.get('FERTILIZER', 0) <= 0: continue
            if x['kind'] == 'BUILD':
                cands = [c for c in free_slots[x['pool']] if c not in claimed]
                if not cands: continue
                tile = cands[0]
            else:
                tile = x['tile']
            d = dist(u, tile)
            bonus = _V['stick'] if _LAST.get(ui) == (x['kind'], tile) else 0.0
            opts.append((x['val'] - cw * d + bonus, d, ('task', ti, tile)))
        sh = shed_near(u); ds = dist(u, sh)
        # 仓位任务(单位专属)
        for sp, kd, emp in (('COW', 'PASTURE', pastures_empty), ('SHEEP', 'PASTURE', pastures_empty), ('GOOSE', 'COOP', coops_empty)):
            if inv_.get(sp, 0) > 0:
                targs = [c for c in emp if c not in claimed]
                if targs:
                    tt = min(targs, key=lambda c: dist(u, c))
                    opts.append((_V['place'] - cw * dist(u, tt), dist(u, tt), ('place', sp, tt)))
        if pools['ANIMAL_P'] > 0 and len([c for c in pastures_empty if c not in claimed]) > 0 and not any(inv_.get(s, 0) for s in ('COW', 'SHEEP', 'GOOSE')):
            opts.append((_V['fetch'] - cw * ds, ds, ('pickup_animal', 'P', sh)))
        if pools['ANIMAL_C'] > 0 and len([c for c in coops_empty if c not in claimed]) > 0 and not any(inv_.get(s, 0) for s in ('COW', 'SHEEP', 'GOOSE')):
            opts.append((_V['fetch'] - cw * ds, ds, ('pickup_animal', 'C', sh)))
        if day > 0 and pools['WHEAT'] > 0 and unfed_total > 0 and inv_.get('WHEAT', 0) == 0:
            k = min(_V['wheat_k'], unfed_total, pools['WHEAT'])
            opts.append((_V['feed'] * k * 0.9 - cw * ds, ds, ('pickup', 'WHEAT', k, sh)))
        if pools['FERT'] > 0 and due_total > 0 and inv_.get('FERTILIZER', 0) == 0:
            k = min(_V['fert_take'], due_total, pools['FERT'])
            opts.append((_V['fert_k'] * p_straw * k * 0.7 - cw * ds, ds, ('pickup', 'FERTILIZER', k, sh)))
        cv = carried_value(inv_)
        if cv > 0:
            liq = _V['drop_k'] * (6.0 if (day >= 29 and hour >= 15) else 1.0)
            opts.append((cv * liq - cw * ds, ds, ('drop', sh)))
        for crop, base in (('STRAWBERRY', _V['plant_straw']), ('MELON', _V['plant_melon']), ('WHEAT', _V['plant_wheat'])):
            if hour <= 20 and pools['PLANT_' + crop] > 0:
                cf = [c for c in crop_free if c not in claimed]
                if cf:
                    tt = min(cf, key=lambda c: dist(u, c))
                    opts.append((base * labor_fac - cw * dist(u, tt), dist(u, tt), ('plant', crop, tt)))
        return opts

    claimed = set()
    ops = [None] * n_units
    inv_of = [dict(invs[ui]) if ui < len(invs) else {} for ui in range(n_units)]
    free_units = set(range(n_units))
    for _round in range(n_units):
        best = None
        for ui in free_units:
            for o in unit_options(ui, inv_of[ui]):
                if o[0] <= 0: continue
                if best is None or o[0] > best[0]: best = (o[0], ui, o[2])
        if best is None: break
        _, ui, sel = best
        u = units[ui]
        kind = sel[0]
        if kind == 'task':
            ti, tile = sel[1], sel[2]; x = tasks[ti]; x['taken'] = True; claimed.add(tile)
            m = _mv(u[0], u[1], tile[0], tile[1])
            ops[ui] = [m] if m else x['act']
            _LAST[ui] = (x['kind'], tile)
        elif kind == 'place':
            sp, tt = sel[1], sel[2]; claimed.add(tt)
            m = _mv(u[0], u[1], tt[0], tt[1]); ops[ui] = [m] if m else ['PLACE', sp]
        elif kind == 'pickup_animal':
            grp, sh = sel[1], sel[2]
            m = _mv(u[0], u[1], sh[0], sh[1])
            if m: ops[ui] = [m]
            else:
                if grp == 'P':
                    sp = 'COW' if shed_left.get('COW', 0) > 0 else 'SHEEP'
                else: sp = 'GOOSE'
                shed_left[sp] = shed_left.get(sp, 0) - 1
                pools['ANIMAL_' + grp] -= 1
                ops[ui] = ['PICKUP', sp, 1]
            if grp == 'P': pools['ANIMAL_P'] -= 0   # 走路中的不扣池, 到仓才扣
        elif kind == 'pickup':
            item, k, sh = sel[1], sel[2], sel[3]
            m = _mv(u[0], u[1], sh[0], sh[1])
            if m: ops[ui] = [m]
            else:
                pools['WHEAT' if item == 'WHEAT' else 'FERT'] -= k
                ops[ui] = ['PICKUP', item, k]
        elif kind == 'drop':
            sh = sel[1]; m = _mv(u[0], u[1], sh[0], sh[1]); ops[ui] = [m] if m else ['DROP']
        elif kind == 'plant':
            crop, tt = sel[1], sel[2]; claimed.add(tt); pools['PLANT_' + crop] -= 1
            m = _mv(u[0], u[1], tt[0], tt[1]); ops[ui] = [m] if m else ['PLANT', crop]
        free_units.discard(ui)
    for ui in range(n_units):
        if ops[ui] is None: ops[ui] = ['PASS']

    return {'farmer': ops[0], 'hands': ops[1:], 'market': market}
