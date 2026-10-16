# vN13a: vN12u 行为不动的三层重构(judge 判断层 / plan 策略层 / 执行器) —— tools/(本文件的重构脚手架待补, 手工按 vN13_refactor.md 的映射表切出)
# 由来: vN12a: vN11p 派工/几何不动, 市场一节 = 现金优先队列 + 到手即卖(tools/make_vN12a.py 生成; 见 STRATEGY.md 六)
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
_PX = {'hist': {}, 'hh': {}}
# 统一价值派工的估值参数(vN10; 旧 if-链规则全部折成这些数, 单位 $)
_V = {'water': 39.588118564023176, 'feed': 171.90865429075612, 'care_k': 1.0078601715882438, 'collect_min': 28.772386290140844, 'fert_k': 0.708074481537081, 'dig': 8.242579212163555, 'build': 330.2247068833102, 'place': 308.08735725863835, 'fetch': 139.30605247908005, 'wheat_k': 6, 'fert_take': 7, 'drop_k': 0.14687275974966926, 'plant_straw': 365.976021623832, 'plant_melon': 450.0, 'plant_wheat': 104.72682451907379, 'walk': 23.447127019465498, 'stick': 25.795544604467022}
_LAST = {}
_ROUTE = {}
_ZONES = {}
_KEEP = {}
_DAYPLAN = {}   # 日排班(0904 dayplan): {'day':d, 'assign': {ui: zone_or_None}} 只在 h0/h12 重算
_DPTGT = {}     # 日排班每单位当前锁定目标: {ui: (kind, tile)}
_DP_FB = {'fert_ahead': 0}   # 日排班 h23 反馈: 昨日因无肥缺口的莓/番茄/瓜施肥件数, 供 dayplan_fert_ahead 读取
_DP2 = {}   # dayplan_mode=2 当日必做任务"见过"集合(供 h23 created/completed 计数), {'day':d, 'seen': set((kind,tile))}
import os as _os
_DBG = set((_os.environ.get('DISPATCH_DEBUG') or '').split(',')) - {''}
# 搜索旋钮(L1 层 6 个; 与 _V 一起由 tools/param_search.py 注入)
_P = {'herd_scale': 0.9965512147820274, 'straw_cap': 34, 'melon_cap': 15, 'floor_scale': 0.3, 'fert_res': 0, 'hands_late': 11, 'melon_day_end': 6, 'vol_k': 99.0, 'wheat_cap': 26, 'd0_cows': 2, 'd0_sheep': 2, 'd0_melons': 12, 'd0_wheat': 7, 'd0_straw': 0, 'hands_early': 7, 'hands_mid': 9, 'melon_wave2_day': 7, 'melon_wave2': 7, 'straw_start': 3, 'straw_wave': 7, 'cap_cow': 11, 'cap_sheep': 12, 'cap_goose': 0, 'land_day1': 5, 'land_day2': 9, 'hands_mid_day': 5, 'wheat_cut_early': 3, 'wheat_cut_late': 4, 'herd_end_day': 16, 'herd_ratio_min': 0.0, 'herd_slope_min': -9.0, 'straw_daily': 40, 'hands_late_k': 5, 'press_half': 0.99, 'press_zero': 1.0, 'endgame_day': 24, 'sell_cap_k': 1.0, 'floor_milk': 1.0, 'floor_wool': 1.0, 'floor_straw': 1.0, 'floor_egg': 1.0, 'floor_melon': 1.0, 'floor_fert': 1.0, 'feed_buf_k': 0.8835780741871501, 'reserve_days': 1, 'plant_labor_k': 6.0, 'late_k': 2.0, 'water_dying_k': 6.0, 'harv_full_k': 0.9, 'harv_part_k': 0.5, 'straw_s0': 4, 'straw_full_day': 12, 'rich_cash': 5000, 'cows_first': 4, 'fert_melon_from': 0, 'wheat_cap_early': 5, 'melon_harvest_age': 10, 'water_idle_k': 0.1, 'wheat_fert_k': 1.0, 'drop_full_n': 10, 'drop_eve_h': 18, 'straw_end_day': 20, 'straw_fert_mode': 1, 'wheat_harvest_mode': 0, 'wheat_yu_cut': 3, 'zone_k': 1.0, 'night_clear': 1, 'night_clear_h': 23, 'wheat_fert_from': 10, 'stick_mult': 1.0, 'care_min': 0.0, 'herd_interleave': 1, 'wheat_seed_ahead': 0, 'drop_risk_frac': 0.0, 'drop_risk_h': 0, 'ref_px_mode': 2, 'collect_perish_k': 1.0, 'reach_gate': 1, 'wheat_water_k': 2.0, 'straw_cap_harvest': 0, 'sell_every': 1, 'feed_net_carried': 1, 'feed_bonus_k': 0.0, 'feed_eve_k': 1.0, 'feed_eve_h': 16, 'land_day3': 99, 'straw_fert_val_k': 1.0, 'fert_lookahead': 0, 'drop_eve_mode': 0, 'drop_eve_margin': 0, 'herd_shop_mode': 2, 'herd_shop_base': 4, 'herd_shop_base_sheep': 2, 'herd_shop_k': 2.2294870756298755, 'melon_water_first': 0, 'opp_herd_k': 1.0, 'opp_herd_floor': 3, 'goose_shop_mode': 1, 'goose_base': 1, 'opp_straw_k': 0.0, 'opp_straw_ref': 30, 'straw_cap_floor': 20, 'herd_slack': 1.856184723553012, 'px_forecast': 0, 'px_horizon': 1.0, 'sell_hold_mode': 0, 'sell_hold_ratio': 0.8, 'sell_hold_cap': 60, 'hire_first_h0': 0, 'fert_buy_mode': 1, 'fert_buy_px': 60.88443756706483, 'chain_first': 0, 'sell_roll_mode': 0, 'sell_roll_h': 24, 'sell_roll_disc': 0.95, 'plant_last_straw': 13, 'plant_last_melon': 17, 'plant_last_wheat': 26, 'wheat_buy_last': 26, 'hands_min_early': 3, 'hands_min_late': 4, 'reserve_eve': 20, 'reserve_base': 30, 'wheat_sell_every': 12, 'buy_px_mult': 1.1, 'bo_mode': 0, 'bo_feed': 0.0, 'bo_land': 1.0, 'bo_herd': 2.0, 'bo_straw': 3.0, 'bo_melon': 4.0, 'bo_wheat': 5.0, 'bo_feed_tmrw': 6.0, 'bo_fert': 5.5, 'wheat_bulk_days': 0, 'wheat_bulk_px': 30.0, 'hands_late_from': 99, 'hands_late2': 10, 'h0_sell_max': 99, 'routine_mode': 0, 'wheat_cap_late': 14, 'wheat_late_from': 99, 'herd_shift': 0, 'end_drop_dl': 21, 'end_drop_mode': 2, 'fert_keep_last': 26, 'fert_chain': 0, 'route_mode': 0, 'route_r': 2, 'route_n': 3, 'route_minval': 30.0, 'adj_k': 1.0, 'zone_mode': 0, 'zone_keep': 2, 'zone_size': 20, 'zone_fert_h': 18, 'water_anticipate': 0, 'berry_keeper': 0, 'berry_keeper_unit': 0, 'berry_keeper_h': 20, 'straw_expire_k': 0.0, 'straw_demand_mode': 0, 'straw_demand_slack': 2.0, 'straw_yield_day': 0.5, 'straw_demand_oppk': 1.0, 'straw_late_dem': 19, 'plant_last_straw_hi': 17, 'straw_cap_hi': 40, 'melon_wave3': 0, 'melon_wave3_day': 13, 'tomato_mode': 1, 'tomato_shops_min': 0, 'tomato_n': 12, 'tomato_day': 17, 'tomato_last': 19, 'plant_tomato_v': 300.0, 'due_boost_k': 0.0, 'drop_prod_only': 0, 'feed_boost_k': 0.0, 'dayplan_mode': 0, 'dayplan_fert_ahead': 0, 'dayplan_share': 0.5, 'keeper_n': 0, 'keeper_free_h': 20, 'keeper_mode': 1, 'keeper_bonus_k': 1.0, 'keeper_auto': 0, 'drop_near_only': 0, 'drop_near_d': 1, 'far_gate': 0, 'far_val': 200.0, 'walk_cost_k': 1.0, 'throttle_drop': 0.0, 'throttle_until': 28, 'throttle_min': 1}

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

# ============================================================================
# 扫描层(_scan): 纯读 obs, 逐格分类, 不做任何策略取舍(阈值取自 _P, 但只用来分类"能不能收/该不该浇/是否到施肥窗", 与 plan() 里的"买多少/留多少"目标量算式不是一回事)。
# 输出交给 judge()(取公开事实)和 agent() 本体(执行器仍照原样使用这些原始扫描结果建 tasks)。
# ============================================================================
def _scan(obs):
    p = obs['player']
    me = obs['farms'][p]
    day, hour = obs['day'], obs['hour']
    tiles = me['tiles']
    uq = me.get('unlocked_quadrants', ['NW'])
    # 对手畜群/莓田/雇工/现金(L3: 对手农场在 obs 里可见, 判断层只取计数, 不认对手是谁)
    opp_cnt = {'COW': 0, 'SHEEP': 0, 'GOOSE': 0}
    opp_straw = 0
    opp_hands = 0
    opp_money = 0.0
    if len(obs['farms']) > 1:
        of = obs['farms'][1 - p]
        for row in of['tiles']:
            for t in row:
                if isinstance(t, dict):
                    if t.get('animal') in opp_cnt: opp_cnt[t['animal']] += 1
                    if t.get('kind') == 'PLANT' and t.get('crop') == 'STRAWBERRY': opp_straw += 1
        opp_hands = len(of.get('hands') or [])
        opp_money = of.get('money', 0.0)

    animals = []          # (x,y,species,fed,cared,fert,yield)
    crops_unwatered, crops_harvest, crops_fert, weeds, frees = [], [], [], [], []
    wheat_fert = []   # 麦施肥候选: 不进 crops_fert(那个数决定肥料留仓), 只用手上的肥顺手施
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
                        _sfm2 = _P['straw_fert_mode']
                        if fu < day and ((8 <= age <= 15) if _sfm2 == 0 else ((9 <= age <= 10 or 13 <= age <= 14) if _sfm2 == 1 else ((8 <= age <= 9 or 12 <= age <= 13) if _sfm2 == 3 else (age in (9, 13) or (age in (10, 14) and fu < day - 1))))): crops_fert.append((x, y))
                    elif crop == 'MELON':
                        n_melon += 1
                        if age > _P['melon_harvest_age'] or (age == _P['melon_harvest_age'] and (not _P['melon_water_first'] or t.get('watered_today', False) or t.get('yield_units', 0) >= 6)): crops_harvest.append((x, y))
                        elif not t.get('watered_today', False):
                            (critical if age <= 0 else crops_unwatered).append((x, y))
                        if 5 <= age <= 9 and fu < day and t.get('yield_units', 0) + (10 - age) < 6 and day >= _P['fert_melon_from']: crops_fert.append((x, y))
                    else:
                        if crop == 'WHEAT': n_wheat += 1
                        # 麦早收换现金(参照d3收age3): 前8天age>=3收, 之后age>=4攒满
                        wh_cut = _P['wheat_cut_early'] if (crop == 'WHEAT' and day < 8) else _P['wheat_cut_late']
                        if crop == 'WHEAT' and 1 <= age <= 3 and fu < day and _P['wheat_fert_k'] > 0 and day >= _P['wheat_fert_from']: wheat_fert.append((x, y))
                        if age >= wh_cut + 1 or t.get('yield_units', 0) >= _P['wheat_yu_cut'] or (age >= wh_cut and (t.get('watered_today', False) or _P['wheat_harvest_mode'] == 1)): crops_harvest.append((x, y))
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
    return {
        'p': p, 'day': day, 'hour': hour, 'tiles': tiles, 'uq': uq, 'zones': zones,
        'animals': animals, 'crops_unwatered': crops_unwatered, 'crops_harvest': crops_harvest,
        'crops_fert': crops_fert, 'wheat_fert': wheat_fert, 'weeds': weeds, 'frees': frees, 'critical': critical,
        'n_straw': n_straw, 'n_wheat': n_wheat, 'n_melon': n_melon,
        'pastures_empty': pastures_empty, 'coops_empty': coops_empty,
        'opp_cnt': opp_cnt, 'opp_straw': opp_straw, 'opp_hands': opp_hands, 'opp_money': opp_money,
    }

# ============================================================================
# 判断层(judge): obs(+scan) -> CTX。只装"公开状态推出的事实": 日/时/阶段, 各品类已开店数, 对手畜群/雇工/现金画像,
# 市场库存/价。不装对手身份/指纹, 不装我方私有仓/种子/钱(那些是 state, 给 plan() 单独传)。
# ============================================================================
def judge(obs, scan):
    day, hour = obs['day'], obs['hour']
    town = obs.get('town') or {}
    shops = list(town.get('unlocked_shops', []) or [])
    def _cnt(names): return sum(1 for s_ in shops if s_ in names)
    mkt = obs.get('market') or {}
    return {
        'day': day, 'hour': hour,
        'phase': 'startup' if (day == 0 and hour == 0) else ('endgame' if day >= 29 else ('evening' if hour >= 18 else 'day')),
        'shops': shops,
        # 品类开店数(милк/毛/蛋/番茄/莓 五族, 与 _capw / 需求阀 / 番茄开火条件用的分组一致)
        'shop_counts': {
            'milk': _cnt(('PIZZA_SHOP', 'ICE_CREAM_SHOP', 'SMOOTHIE_SHOP')),
            'yarn': _cnt(('YARN_STORE',)),
            'egg': _cnt(('BAKERY', 'BRUNCH_SPOT')),
            'tomato': _cnt(('PIZZA_SHOP', 'FARMERS_MARKET')),
            'berry': _cnt(('BRUNCH_SPOT', 'ICE_CREAM_SHOP', 'SMOOTHIE_SHOP', 'FARMERS_MARKET')),
        },
        'opp': {
            'cow': scan['opp_cnt']['COW'], 'sheep': scan['opp_cnt']['SHEEP'], 'goose': scan['opp_cnt']['GOOSE'],
            'straw': scan['opp_straw'], 'hands': scan['opp_hands'], 'money': scan['opp_money'],
        },
        'market': {'inventory': mkt.get('inventory') or {}, 'prices': mkt.get('prices') or {}},
    }

# ============================================================================
# 策略层(plan): CTX + state(我方私有: 仓/钱/未喂数/已养数/地块/已开象限) + _P/_V -> PLAN。
# 只产出"今天/这一时刻的目标量", 公式逐字从 vN12u 原地搬来(不改阈值/顺序); 采购队列怎么排、怎么花钱、
# 单位怎么派工——那些是执行器的事, 仍在 agent() 里, 只是改成读 PLAN[...] 而不是就地算。
# ============================================================================
def plan(ctx, state, _P, _V):
    day, hour = ctx['day'], ctx['hour']
    sc = ctx['shop_counts']
    opp = ctx['opp']

    # 畜群上限(店感知 + 需求式 + 对手扣减; 原 275-292 行逐字搬入)
    capw = {'COW': int(_P['cap_cow']), 'SHEEP': int(_P['cap_sheep']), 'GOOSE': int(_P['cap_goose'])}
    if _P['herd_shop_mode']:
        _n_milk, _n_yarn, _n_egg = sc['milk'], sc['yarn'], sc['egg']
        capw['COW'] = min(capw['COW'], int(_P['herd_shop_base'] + _P['herd_shop_k'] * _n_milk))
        capw['SHEEP'] = min(capw['SHEEP'], int(_P['herd_shop_base_sheep'] + _P['herd_shop_k'] * 2 * _n_yarn))
        if _P['herd_shop_mode'] == 2:
            _D = {'MILK': 1 + 6 * _n_milk, 'WOOL': 1 + 12 * _n_yarn, 'EGG': 1 + 6 * _n_egg}
            _yd = {'COW': 1.5, 'SHEEP': 4.0 / 3, 'GOOSE': 2.0}
            capw['COW'] = max(int(_P['opp_herd_floor']), min(int(_P['cap_cow']), int(_D['MILK'] * _P['herd_slack'] / _yd['COW'] - _P['opp_herd_k'] * opp['cow'])))
            capw['SHEEP'] = max(int(_P['opp_herd_floor']), min(int(_P['cap_sheep']), int(_D['WOOL'] * _P['herd_slack'] / _yd['SHEEP'] - _P['opp_herd_k'] * opp['sheep'])))
        elif _P['opp_herd_k'] > 0:
            capw['COW'] = max(int(_P['opp_herd_floor']), int(round(capw['COW'] - _P['opp_herd_k'] * opp['cow'])))
            capw['SHEEP'] = max(int(_P['opp_herd_floor']), int(round(capw['SHEEP'] - _P['opp_herd_k'] * opp['sheep'])))
        if _P['goose_shop_mode']:
            capw['GOOSE'] = max(capw['GOOSE'], int(_P['goose_base'] + 2 * _n_egg - _P['opp_herd_k'] * opp['goose']))

    # 畜群总数时刻表(原 293 行)
    tot_now = int(round(_P['herd_scale'] * _HERD_TOT[max(k for k in _HERD_TOT if k <= day + _P['herd_shift'])]))

    # 雇工顶格(原 261 行; need/want/hires 仍是执行器的事, 因为它们要混入 hires_today/n_plots_m 这些当下扫描量)
    hands_top = _P['hands_early'] if day < _P['hands_mid_day'] else (_P['hands_mid'] if day < 10 else (_P['hands_late2'] if day >= _P['hands_late_from'] else _P['hands_late']))

    # 麦格上限(原 354 行)
    wheat_cap = _P['wheat_cap_early'] if day < _P['land_day2'] else (_P['wheat_cap_late'] if day >= _P['wheat_late_from'] else _P['wheat_cap'])

    # 莓格上限(需求式/对手扣减) + 莓种植截止日(原 313-322 行; _Dst_hi 与原 _Dst 是同一条算式, 合一避免重复扫店表)
    straw_cap = max(int(_P['straw_cap_floor']), int(round(_P['straw_cap'] - _P['opp_straw_k'] * max(0, opp['straw'] - _P['opp_straw_ref']))))
    _Dst_hi = 1 + 6 * sc['berry']
    cut_straw = int(_P['plant_last_straw_hi']) if _Dst_hi >= _P['straw_late_dem'] else int(_P['plant_last_straw'])
    if _Dst_hi >= _P['straw_late_dem']: straw_cap = max(straw_cap, int(_P['straw_cap_hi']))
    if _P['straw_demand_mode']:
        _dcap = int(_Dst_hi * _P['straw_demand_slack'] / _P['straw_yield_day'] - _P['straw_demand_oppk'] * opp['straw'])
        straw_cap = max(int(_P['straw_cap_floor']), min(straw_cap, _dcap))

    # 瓜格上限(纯 _P 直通, 原代码本就没有独立算式, 只是散落在 3 处直接读 _P['melon_cap'])
    melon_cap = _P['melon_cap']

    # 种植/买种截止日(原 526-527 行 pools 字典里的 3 个 day<=X 门)
    cut_melon = max(_P['plant_last_melon'], _P['melon_wave3_day'] + 2)
    cut_wheat = _P['plant_last_wheat']
    cut_tomato = int(_P['tomato_last'])

    # 番茄开火(原 337-340 行: tomato_mode 且到 tomato_day 且已开店数达标; _nts 与 CTX.shop_counts.tomato 是同一条算式)
    tomato_active = bool(_P['tomato_mode'] and day == int(_P['tomato_day']) and sc['tomato'] >= int(_P['tomato_shops_min']))
    tomato_n = int(_P['tomato_n'])

    # 肥料留仓(原 188-189 行; _tmrw_fert 明日到施肥窗的莓数, fert_lookahead 关时恒 0)
    tiles = state['tiles']
    tmrw_fert = sum(1 for row in tiles for t in row if isinstance(t, dict) and t.get('kind') == 'PLANT' and t.get('crop') == 'STRAWBERRY' and (day + 1 - t.get('planted_day', day)) in (9, 13)) if _P['fert_lookahead'] else 0
    fert_keep = (state['crops_fert_n'] + tmrw_fert + _P['fert_res']) if 8 <= day <= _P['fert_keep_last'] else 0

    # 口粮留仓(原 183-185 行)
    money = state['money']; mkpx = ctx['market']['prices']
    _bufk = _P['feed_buf_k'] if money >= _P['rich_cash'] else 1.0
    if _P['wheat_bulk_days'] > 0 and money >= _P['rich_cash'] and float(mkpx.get('WHEAT', 25)) < _P['wheat_bulk_px']: _bufk = max(_bufk, float(_P['wheat_bulk_days']))
    feed_keep = state['unfed_now'] + int(round(state['n_owned'] * _bufk))

    # 夜清(原 190 行): 两者共用同一个门, 必须一起改, 不能拆开(拆开=改行为)
    if _P['night_clear'] and hour >= _P['night_clear_h']:
        fert_keep = 0
        feed_keep = state['n_owned']

    # 卖出节拍(原 195 行)
    sell_now = (_P['sell_every'] <= 1) or (hour % int(_P['sell_every']) == int(_P['sell_every']) - 1) or hour >= 23

    # 地块购入时机(原 267-269 行)
    uq = state['uq']
    land_target = land_cost = None
    if day >= _P['land_day1'] and 'NE' not in uq: land_target, land_cost = 'NE', 1000.0
    elif day >= _P['land_day2'] and 'NE' in uq and 'SW' not in uq: land_target, land_cost = 'SW', 2000.0
    elif day >= _P['land_day3'] and 'SW' in uq and 'SE' not in uq: land_target, land_cost = 'SE', 4000.0

    # 收官清仓/收网标志(原 191/605/608/611/724 五处 day>=29 共用同一个日期常数)
    day29 = (day >= 29)

    return {
        'capw': capw, 'tot_now': tot_now, 'hands_top': hands_top,
        'wheat_cap': wheat_cap, 'straw_cap': straw_cap, 'melon_cap': melon_cap,
        'cut_straw': cut_straw, 'cut_melon': cut_melon, 'cut_wheat': cut_wheat, 'cut_tomato': cut_tomato,
        'tomato_active': tomato_active, 'tomato_n': tomato_n,
        'fert_keep': fert_keep, 'tmrw_fert': tmrw_fert, 'feed_keep': feed_keep,
        'sell_now': sell_now, 'land_target': land_target, 'land_cost': land_cost,
        'day29': day29,
    }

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
        _PX.setdefault('hh', {}).setdefault(it, []).append(float(pp))
        if len(_PX['hh'][it]) > 48: del _PX['hh'][it][:-48]

    # ---- 扫描(逐格分类; 原 81-146 行, 现搬进 _scan, 逐字不动) ----
    scan = _scan(obs)
    # ---- dayplan_mode=2 必做任务单(有界版, 0904 v2): 只有 产出格FERTILIZE+WATER 与 未喂FEED 三种进必做,
    # CARE/COLLECT/HARVEST/PLANT/DIG/DROP 一律留在下面原拍卖里. 提前到这里(scan 之后)算, 是因为 h0 卖单节拍
    # (item④, 见下面 fert_keep 调整)需要在真正派工之前就知道"今天必做的施肥件数", 此时市场参考价还没算出来,
    # 所以这里只建"需不需要/在哪/要什么料"的骨架(不带 pv), pv 在下面 dayplan_mode==2 分支里(价格算出来之后)才补上.
    def _dp_build2():
        out = []
        for zx, zy in scan['zones']:
            for dy in range(5):
                for dx in range(5):
                    x, y = zx + dx, zy + dy
                    t = tiles[y][x]
                    if not isinstance(t, dict): continue
                    k_ = t.get('kind')
                    if k_ == 'PLANT':
                        crop = t.get('crop', ''); age = day - t.get('planted_day', day)
                        yu = t.get('yield_units', 0); fu = t.get('fertilized_until_day', -1)
                        watered = t.get('watered_today', False)
                        if crop == 'STRAWBERRY' and age in (9, 11, 13, 15):
                            if fu < day: out.append({'kind': 'FERTILIZE', 'tile': (x, y), 'act': ['FERTILIZE'], 'need': 'FERT', 'tag': 'STRAWBERRY'})
                            if not watered: out.append({'kind': 'WATER', 'tile': (x, y), 'act': ['WATER'], 'need': None, 'tag': 'STRAWBERRY'})
                        elif crop == 'TOMATO' and 7 <= age <= 10:
                            if fu < day: out.append({'kind': 'FERTILIZE', 'tile': (x, y), 'act': ['FERTILIZE'], 'need': 'FERT', 'tag': 'TOMATO'})
                            if not watered: out.append({'kind': 'WATER', 'tile': (x, y), 'act': ['WATER'], 'need': None, 'tag': 'TOMATO'})
                        elif crop == 'MELON':
                            _ready2 = age > _P['melon_harvest_age'] or (age == _P['melon_harvest_age'] and (not _P['melon_water_first'] or watered or yu >= 6))
                            if 6 <= age <= 12 and yu < 6 and not watered and not _ready2:
                                out.append({'kind': 'WATER', 'tile': (x, y), 'act': ['WATER'], 'need': None, 'tag': 'MELON'})
                            if 5 <= age <= 9 and fu < day and yu < 6 and day >= _P['fert_melon_from'] and yu + (10 - age) < 6:
                                out.append({'kind': 'FERTILIZE', 'tile': (x, y), 'act': ['FERTILIZE'], 'need': 'FERT', 'tag': 'MELON'})
                    elif k_ in ('PASTURE', 'COOP') and t.get('animal'):
                        sp_ = t['animal']
                        if day > 0 and not t.get('fed_today', False):
                            out.append({'kind': 'FEED', 'tile': (x, y), 'act': ['FEED'], 'need': 'WHEAT', 'tag': sp_, 'cu': t.get('consecutive_unfed', 0)})
        return out
    dtasks2 = _dp_build2() if _P['dayplan_mode'] == 2 else None
    _dp2_fert_n = sum(1 for t_ in dtasks2 if t_['kind'] == 'FERTILIZE') if dtasks2 is not None else 0
    opp_cnt = scan['opp_cnt']
    animals = scan['animals']
    _ANIM_TILES = {(a[0], a[1]) for a in animals}
    crops_unwatered, crops_harvest, crops_fert, weeds, frees = scan['crops_unwatered'], scan['crops_harvest'], scan['crops_fert'], scan['weeds'], scan['frees']
    wheat_fert = scan['wheat_fert']
    critical = scan['critical']
    n_straw, n_wheat, n_melon = scan['n_straw'], scan['n_wheat'], scan['n_melon']
    pastures_empty, coops_empty = scan['pastures_empty'], scan['coops_empty']
    zones = scan['zones']

    n_cow = sum(1 for a in animals if a[2] == 'COW')
    n_sheep = sum(1 for a in animals if a[2] == 'SHEEP')
    n_goose = sum(1 for a in animals if a[2] == 'GOOSE')
    n_anim = len(animals)

    # ---- 判断层: 公开事实(日/时/阶段, 开店数, 对手画像, 市场) ----
    ctx = judge(obs, scan)

    # ---- 市场: 现金优先队列 + 到手即卖(vN12, STRATEGY.md 六.1) ----
    # F1 霸权家族(65% 席位, 银行中位 $90k)的可复现做法: 优先级清单固定, 现金一到就按清单买, 产品一到就全卖;
    # 不看价、不设地板、不留仓、不算城镇消费. 旧「日程+闸门」执行器装 F1 目标只拿 $32-77k(state_trace 1510000 对照).
    # 引擎: 单步只结算前 10 条; 同步内按下标顺序结算(SELL 先到账后面 BUY 可用); 买单逐件成交钱尽即止.
    sells, buys = [], []
    est = [0.0]
    def _sup_of(farm_tiles):
        c = {'MILK': 0.0, 'WOOL': 0.0, 'EGG': 0.0, 'STRAWBERRY': 0.0, 'WHEAT': 0.0, 'MELON': 0.0, 'FERTILIZER': 0.0}
        for row in farm_tiles:
            for t in row:
                if not isinstance(t, dict): continue
                an = t.get('animal')
                if an == 'COW': c['MILK'] += 1.5; c['FERTILIZER'] += 1
                elif an == 'SHEEP': c['WOOL'] += 4.0 / 3; c['FERTILIZER'] += 1
                elif an == 'GOOSE': c['EGG'] += 2.0; c['FERTILIZER'] += 1
                elif t.get('kind') == 'PLANT':
                    cr = t.get('crop')
                    if cr == 'STRAWBERRY': c['STRAWBERRY'] += 0.8
                    elif cr == 'WHEAT': c['WHEAT'] += 1.0
                    elif cr == 'MELON': c['MELON'] += 0.5
        return c
    _SUP_EARLY = _sup_of(tiles)
    if len(obs['farms']) > 1:
        for k_, v_ in _sup_of(obs['farms'][1 - p]['tiles']).items(): _SUP_EARLY[k_] += v_
    def sell_all(item, keep=0):
        have = shed.get(item, 0) - keep
        if have > 0:
            inv0 = mkinv.get(item, 10000)
            if _P['throttle_drop'] > 0 and item in ('MELON', 'WOOL', 'STRAWBERRY', 'WHEAT', 'MILK') and day < int(_P['throttle_until']):
                p0 = _price(item, inv0); lim = p0 * (1.0 - _P['throttle_drop'])
                lo, hi = 0, have
                while lo < hi:
                    mid = (lo + hi + 1) // 2
                    if _price(item, inv0 + mid - 1) >= lim: lo = mid
                    else: hi = mid - 1
                have = max(int(_P['throttle_min']), lo) if lo > 0 else min(have, int(_P['throttle_min']))
                have = min(have, shed.get(item, 0) - keep)
            if have > 0:
                sells.append(['SELL', item, have]); est[0] += sum(_price(item, inv0 + q) for q in range(have))
    own = {'COW': n_cow + shed.get('COW', 0), 'SHEEP': n_sheep + shed.get('SHEEP', 0), 'GOOSE': n_goose + shed.get('GOOSE', 0)}
    for iv in invs:
        for sp in own: own[sp] += iv.get(sp, 0)
    n_owned = own['COW'] + own['SHEEP'] + own['GOOSE']
    wheat_have = shed.get('WHEAT', 0) + sum(iv.get('WHEAT', 0) for iv in invs)
    unfed_now = 0 if day == 0 else sum(1 for a in animals if not a[3])

    # ---- 策略层: CTX + 我方私有状态 -> PLAN(今日/本小时目标量) ----
    state = {'tiles': tiles, 'money': money, 'unfed_now': unfed_now, 'n_owned': n_owned, 'crops_fert_n': len(crops_fert), 'uq': uq}
    PLAN = plan(ctx, state, _P, _V)
    feed_keep = PLAN['feed_keep']
    fert_keep = PLAN['fert_keep']
    if _P['dayplan_mode'] == 2 and hour == 0:
        # item④: h0 卖单节拍别把今天必做的施肥件数卖掉(否则 dayplan 派工时仓里已经没肥了)
        fert_keep = max(fert_keep, _dp2_fert_n)

    _bufk = _P['feed_buf_k'] if money >= _P['rich_cash'] else 1.0       # 口粮留仓: 穷时 1 天, 富时 feed_buf_k 天(F1 磁带: d6-8 麦 12-13, 瓜钱到账后 40-55)
    if _P['wheat_bulk_days'] > 0 and money >= _P['rich_cash'] and float(mkpx.get('WHEAT', 25)) < _P['wheat_bulk_px']: _bufk = max(_bufk, float(_P['wheat_bulk_days']))   # 便宜时囤口粮
    # 1. 卖出: 除口粮麦与待施肥外全卖; 收官 d29 h20 清仓
    # 肥料留仓 = 今日待施 + 明日将到 age 9/13 的莓(fert_lookahead) + 常数; 产出夜分类(1560000 vs v48): 28 夜「浇了未施肥」且当日有肥, 施肥动作 17/52 晚了一天
    if PLAN['day29'] and hour >= 20:
        for it in ('MILK', 'WOOL', 'EGG', 'MELON', 'STRAWBERRY', 'TOMATO', 'CARROT', 'FERTILIZER', 'WHEAT'): sell_all(it)
    else:
        # 卖出节拍(可搜): sell_every=1 每小时全卖(现行); 否则只在 hour % sell_every == sell_every-1 或 h23 卖成品(磁带 = h23 成批; 价格在白天由城镇消费恢复)
        _sell_now = PLAN['sell_now']
        def _hold(it):
            if not _P['sell_hold_mode'] or hour >= 20 or day >= 28: return False
            if sum(shed.values()) >= _P['sell_hold_cap']: return False
            _shops_h = list((obs.get('town', {}) or {}).get('unlocked_shops', []) or [])
            _dem = {'STRAWBERRY': ('BRUNCH_SPOT', 'ICE_CREAM_SHOP', 'SMOOTHIE_SHOP', 'FARMERS_MARKET'), 'MILK': ('PIZZA_SHOP', 'ICE_CREAM_SHOP', 'SMOOTHIE_SHOP'), 'WOOL': ('YARN_STORE',), 'EGG': ('BAKERY', 'BRUNCH_SPOT'), 'MELON': ('FARMERS_MARKET', 'SMOOTHIE_SHOP')}
            D_ = 1 + (12 if it == 'WOOL' else 6) * sum(1 for s_ in _shops_h if s_ in _dem.get(it, ()))
            inv_now = float(mkinv.get(it, 10000)); now_px = float(mkpx.get(it, 0))
            # 无对手日产信息时用市场库存趋势: 昨日同小时价 vs 现价 (hh 历史)
            hh = (_PX.get('hh') or {}).get(it) or []
            fut = float(_price(it, int(max(0.0, inv_now - D_ * _P['px_horizon']))))   # 若无人再卖, 城镇消耗 D_×horizon 后的价
            return now_px < fut * _P['sell_hold_ratio']
        def _rollout_qty(it, have):
            # 返回该小时该品应卖件数(v48 v23.simulator 机制): 逐件锁步收入 + 折扣×剩余×滚动后价
            if have <= 0: return 0
            if sum(shed.values()) >= _P['sell_hold_cap'] or hour >= 20 or day >= 28: return have
            _shops_r = list((obs.get('town', {}) or {}).get('unlocked_shops', []) or [])
            _SP = {'BAKERY': ('WHEAT', 'EGG'), 'BRUNCH_SPOT': ('EGG', 'STRAWBERRY'), 'FARMERS_MARKET': ('WHEAT', 'STRAWBERRY', 'MELON'), 'ICE_CREAM_SHOP': ('STRAWBERRY', 'MILK', 'WHEAT'), 'PET_CAFE': ('FERTILIZER',), 'PIZZA_SHOP': ('MILK', 'TOMATO', 'WHEAT'), 'SMOOTHIE_SHOP': ('STRAWBERRY', 'MILK'), 'YARN_STORE': ('WOOL',)}
            tick = sum((2 if len(_SP.get(sh_, ())) == 1 else 1) for sh_ in _shops_r if it in _SP.get(sh_, ()))
            inv0 = int(mkinv.get(it, 10000))
            try: sup_turn = float(_SUP_EARLY.get(it, 0.0)) / 24.0
            except Exception: sup_turn = 0.0
            step0 = day * 24 + hour; H = int(_P['sell_roll_h'])
            best_q, best_obj = have, -1e18
            for q in sorted({0, have, have // 4, have // 2, (3 * have) // 4}):
                inv = inv0; rev = 0.0
                for _ in range(q):
                    pq = _price(it, inv); rev += pq
                    if pq > 1: inv += 1
                for off in range(H):
                    fs = step0 + off; inv += int(round(sup_turn))
                    if fs % 4 == 0: inv -= tick
                    if fs % 24 == 0: inv -= 1
                obj = rev + _P['sell_roll_disc'] * (have - q) * _price(it, max(0, inv))
                if obj > best_obj + 1e-9: best_obj, best_q = obj, q
            return best_q
        if _sell_now:
            for it in ('STRAWBERRY', 'MILK', 'WOOL', 'EGG', 'MELON', 'TOMATO'):
                if _P['sell_roll_mode']:
                    q_ = _rollout_qty(it, shed.get(it, 0))
                    if q_ > 0: sell_all(it, shed.get(it, 0) - q_)
                elif not _hold(it): sell_all(it)
            sell_all('FERTILIZER', fert_keep)
        sw = shed.get('WHEAT', 0) - feed_keep - 2                            # 滞回 +2(无滞回实测 d0 买4卖4震荡 [feed_trace])
        if sw > 0 and hour % int(_P['wheat_sell_every']) == 6 % int(_P['wheat_sell_every']): sell_all('WHEAT', shed.get('WHEAT', 0) - sw)
    sells.sort(key=lambda o: -o[2])
    if hour == 0 and len(sells) > int(_P['h0_sell_max']): sells = sells[:int(_P['h0_sell_max'])]   # h0 给雇工腾位(自审: 78 次/局雇工落 h1)
    cash = money + est[0]
    n_plots_m = n_straw + n_melon + n_wheat + sum(seeds.values())
    # 2. 开局(d0 h0): 参数化, 不走队列
    if day == 0 and hour == 0:
        _o = [['BUY_ANIMAL', 'COW', _P['d0_cows']], ['BUY_ANIMAL', 'SHEEP', _P['d0_sheep']], ['BUY_SEED', 'MELON', _P['d0_melons']],
              ['BUY_SEED', 'WHEAT', _P['d0_wheat']], ['BUY_SEED', 'STRAWBERRY', _P['d0_straw']]]
        buys += [o for o in _o if o[2] > 0]
        cash -= 400 * _P['d0_cows'] + 500 * _P['d0_sheep'] + 80 * _P['d0_melons'] + 10 * _P['d0_wheat'] + 100 * _P['d0_straw']
        n_owned += _P['d0_cows'] + _P['d0_sheep']; own['COW'] += _P['d0_cows']; own['SHEEP'] += _P['d0_sheep']
    # 3. 优先队列(顺序即优先级; 每项 (单, 单价)): 今日饲料 → 雇工 → 地 → 牲畜(参照坡) → 莓(坡) → 瓜(波) → 麦(填空) → 明日口粮
    Q = []
    p_wheat_buy = float(mkpx.get('WHEAT', 25)) * _P['buy_px_mult'] + 1.0
    # 今日饲料只认仓内麦: 远处收麦单位手上的麦当天到不了畜栏, 算进供给会让喂食停摆(op_trace d18 未喂 6/14 ⇒ 当夜不产奶且照料奖励作废)
    feed_today = max(0, unfed_now - shed.get('WHEAT', 0))
    if feed_today > 0: Q.append((['BUY_PRODUCT', 'WHEAT', feed_today], p_wheat_buy))
    # 雇工按劳需(F1 磁带: d0 5, d6 8, d8 10, d16+ 12): 动物/3 + 格/hands_late_k + 2, 前 hands_mid_day 天以 hands_early 为顶
    fib = [1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89, 144, 233, 377, 610, 987, 1597, 2584, 4181, 6765]
    hired = me.get('hires_today', 0)
    need = -(-n_owned // 3) + -(-n_plots_m // _P['hands_late_k']) + 2
    top = PLAN['hands_top']
    want = int(max(min(top, need), _P['hands_min_early'] if day < 10 else _P['hands_min_late']))
    if day == 0 and hour == 0: want = int(_P['hands_early'])
    hires = [(['HIRE'], float(fib[min(k, 19)])) for k in range(hired, want)]
    reserve = (_P['reserve_eve'] if hour >= 18 else 0) + _P['reserve_base']   # 明日首 6 工 $20 + 零头(可搜)
    # 地: F1 d6 NE(毛钱到账当天), d11 SW
    if PLAN['land_target']: Q.append((['BUY_LAND', PLAN['land_target']], PLAN['land_cost']))   # 第四象限: 多 25 格 = 麦/莓的格·天
    # 莓优先于牲畜的条件: 牛已够 cows_first 只(F1 磁带: d5 牛 4 后莓与牛交替, d8 莓 16 牛 8)
    _straw_first = own['COW'] >= _P['cows_first']
    _Qs = []
    # 牲畜: 牛 → 羊 → 鹅 到各自目标, 总数受参照坡 _HERD_TOT×herd_scale(F1 中位 4/6/8/9/10/12/14/15)约束; 不看店不看价
    # 店感知畜群上限(可搜, 默认关): 我方奶 22%/毛 26% 的件数卖在 $15 以下(边际≈0), 而每头畜吃麦+占劬力. 上限 = base + k × 已开该品店数(d3/6/9 抽店后才可见)
    _capw = PLAN['capw']
    tot_now = PLAN['tot_now']
    if 1 <= day <= _P['herd_end_day'] and 5 <= hour <= 21:
        slots = max(0, tot_now - n_owned)
        _order = [('COW', 400.0), ('SHEEP', 500.0), ('GOOSE', 300.0)]
        if _P['herd_interleave']:
            _order = sorted(_order, key=lambda sc_: (own[sc_[0]] / max(1.0, float(_capw[sc_[0]])) if _capw[sc_[0]] > 0 else 9.0))
            for sp, cost in _order:
                if slots <= 0: break
                if own[sp] < _capw[sp]: Q.append((['BUY_ANIMAL', sp, 1], cost)); slots -= 1
            _order = []
        for sp, cost in _order:
            k = min(slots, max(0, _capw[sp] - own[sp]))
            if k > 0: Q.append((['BUY_ANIMAL', sp, k], cost)); slots -= k
    # 莓: 线性坡 (straw_start, straw_s0) → (straw_full_day, straw_cap); F1 中位 d5 4 / d8 16 / d11 30 / d12 34
    straw_have = n_straw + seeds.get('STRAWBERRY', 0)
    _straw_cap_eff = PLAN['straw_cap']
    _pls_eff = PLAN['cut_straw']
    # 空地预算 = 空格 − 派工要预留给棚位的格(与派工同一算式) − 已买未种的种子. 早期 NW 只有 24 格可用: 12 瓜+7 麦+4 畜=23,
    # 牛/莓/麦在抢同一批格 ⇒ 不按格预算买种子 = 种子压在包里(econ_trace 1510000 d3-5 麦种 4-5 袋没地种)
    _n_struct_m = len(animals) + len(pastures_empty) + len(coops_empty)
    _tgt3_m = int(round(_P['herd_scale'] * _HERD_TOT[max(k for k in _HERD_TOT if k <= day + _P['reserve_days'] + _P['herd_shift'])]))
    _R_m = max(0, min(int(round(_P['herd_scale'] * max(_HERD_TOT.values()))), _tgt3_m) - _n_struct_m)
    room = max(0, len([c for c in frees if c not in SHED]) - _R_m - sum(seeds.values()))
    if _P['straw_start'] <= day <= max(_P['straw_end_day'], _pls_eff):
        fd = max(_P['straw_start'] + 1, _P['straw_full_day'])
        tgt = _P['straw_s0'] + (_straw_cap_eff - _P['straw_s0']) * min(1.0, (day - _P['straw_start']) / float(fd - _P['straw_start']))
        k = min(int(round(tgt)) - straw_have, int(_P['straw_daily']), room)
        if k > 0: (_Qs if _straw_first else Q).append((['BUY_SEED', 'STRAWBERRY', k], 100.0)); room -= k
    if _Qs:   # 莓插到牲畜之前(地/雇工/饲料之后)
        _i = next((i for i, (o, c) in enumerate(Q) if o[0] == 'BUY_ANIMAL'), len(Q)); Q[_i:_i] = _Qs
    # 瓜: d0 一波(开局) + 第二波 melon_wave2_day(F1 d7 +8); d3..melon_day_end 补齐到 melon_cap
    if PLAN['tomato_active']:
        k = min(PLAN['tomato_n'], room)
        if k > 0: Q.append((['BUY_SEED', 'TOMATO', k], 50.0)); room -= k
    mel_have = n_melon + seeds.get('MELON', 0)
    if _P['melon_wave3'] > 0 and day == _P['melon_wave3_day']:
        k = min(int(_P['melon_wave3']), room)
        if k > 0: Q.append((['BUY_SEED', 'MELON', k], 80.0)); room -= k
    if day == _P['melon_wave2_day'] and _P['melon_wave2'] > 0:
        k = min(int(PLAN['melon_cap'] + _P['melon_wave2']) - mel_have, room)
        if k > 0: Q.append((['BUY_SEED', 'MELON', k], 80.0)); room -= k
    elif 3 <= day <= _P['melon_day_end'] and mel_have < PLAN['melon_cap']:
        k = min(int(PLAN['melon_cap']) - mel_have, room)
        if k > 0: Q.append((['BUY_SEED', 'MELON', k], 80.0)); room -= k
    # 麦: 填空地到 wheat_cap(F1 d11+ 13-37 格, 麦 $25 硬地板 = 劳动保底转换器)
    _wcap = PLAN['wheat_cap']   # F1: 麦 7→3(d5) 4-5(d8-10), SW 地后 13-37
    _ahead = sum(1 for (x_, y_) in crops_harvest if isinstance(tiles[y_][x_], dict) and tiles[y_][x_].get('crop') == 'WHEAT') if _P['wheat_seed_ahead'] else 0
    if 1 <= day <= _P['wheat_buy_last'] and n_wheat + seeds.get('WHEAT', 0) < _wcap + _ahead:
        k = min(int(_wcap) + _ahead - n_wheat - seeds.get('WHEAT', 0), room + _ahead)
        if k > 0: Q.append((['BUY_SEED', 'WHEAT', k], 10.0)); room -= k
    if _P['fert_buy_mode'] and float(mkpx.get('FERTILIZER', 100)) < _P['fert_buy_px'] and 8 <= day <= 25:
        _need_f = len(crops_fert) + PLAN['tmrw_fert'] - shed.get('FERTILIZER', 0) - sum(iv.get('FERTILIZER', 0) for iv in invs)
        if _P['dayplan_fert_ahead'] or _P['dayplan_mode'] == 2: _need_f += _DP_FB.get('fert_ahead', 0)   # 日排班反馈: 昨日 h23 因无肥缺口的施肥件数, 提前拉高今日采购量; mode 2 默认开(item④)
        if _need_f > 0: Q.append((['BUY_PRODUCT', 'FERTILIZER', int(_need_f)], float(mkpx.get('FERTILIZER', 100)) * 1.1 + 1.0))
    # 明日口粮(排最后: 种子之后; 夜里背上麦入仓)
    feed_tmrw = max(0, feed_keep - wheat_have - feed_today)
    if feed_tmrw > 0 and ((hour >= 12) if not _P['night_clear'] else (hour <= 4)): Q.append((['BUY_PRODUCT', 'WHEAT', feed_tmrw], p_wheat_buy))
    # 4a. 采购顺序权重(可搜; 默认复现原顺序): 饲料缺口/地/畜/莓/瓜/麦/明日口粮
    def _cat_w(o):
        k = o[0]
        if k == 'BUY_PRODUCT' and o[1] == 'WHEAT': return _P['bo_feed'] if o is _feed_first else _P['bo_feed_tmrw']
        if k == 'BUY_PRODUCT': return _P['bo_fert']
        if k == 'BUY_LAND': return _P['bo_land']
        if k == 'BUY_ANIMAL': return _P['bo_herd']
        if k == 'BUY_SEED': return {'STRAWBERRY': _P['bo_straw'], 'MELON': _P['bo_melon'], 'WHEAT': _P['bo_wheat']}.get(o[1], 5.0)
        return 9.0
    _feed_first = Q[0][0] if (Q and feed_today > 0) else None
    if _P['bo_mode']: Q.sort(key=lambda oc: _cat_w(oc[0]))
    # 4. 现金贪心: 按顺序尽量成交(整单买不起就买得起的件数; 地/雇工整笔)
    hire_o = []
    for j, (o, c) in enumerate(hires):
        # 前 3 个工($1/$1/$2)不受圈存约束: 零雇工日 = 全场无人浇水, 作物连续未浇即死(vN12f 1600000 d8 实测 h0 → 终局 $13k)
        if cash - c >= (0 if hired + j < 3 else reserve): hire_o.append(o); cash -= c
        else: break
    feed_o, rest_o = [], []
    for o, c in Q:
        if o[0] == 'BUY_LAND':
            if cash - c >= reserve: rest_o.append(o); cash -= c
            continue
        qty = min(o[2], int(max(0.0, cash - reserve) // c))
        if qty <= 0: continue
        o = [o[0], o[1], int(qty)]; cash -= qty * c
        (feed_o if o[0] == 'BUY_PRODUCT' else rest_o).append(o)
    if day == 0 and hour == 0:
        market = (buys + hire_o)[:10]
    elif _P['hire_first_h0'] and hour == 0 and hire_o and money >= sum(float(fib[min(k, 19)]) for k in range(hired, hired + len(hire_o))) + reserve:
        market = (hire_o + sells + feed_o + rest_o)[:10]   # 雇工先于卖单: h0 现金本就够付工钱时, 不让卖单挤掉雇工(自审: 78 次/局落到 h1)
    else:
        market = (sells + feed_o + hire_o + rest_o)[:10]

    # ==== 单位: 统一价值派工(vN10) ====
    # 原则(USER 0902 夜):不再堆 if-链——代码位置即优先级, 34 条规则互斥 9 处且逐条消解在配对钱差上中性/为负。
    # 现在: 每小时列出全部待办任务, 每项带 $ 估值(来自当前共享市场价与引擎机制), 每个单位对每项算 效用 = 估值 − 走路成本;
    # 全局贪心拍卖: 反复取效用最高的 (单位,任务) 对, 直到无正效用. 旧规则里的知识全部变成估值参数(见 _V), 不再有分支次序.
    units = [tuple(me['farmer'])] + [tuple(h) for h in me['hands']]
    n_units = len(units)
    if day == 0 and hour == 0: _LAST.clear(); _DAYPLAN.clear(); _DPTGT.clear(); _DP_FB.clear(); _DP_FB['fert_ahead'] = 0; _DP2.clear()
    # 动态博弈(USER 0903): 价格不是常数. 供给 = 我方 + 对手(农场可见)日产, 需求 = 城镇日耗(中心 1 + 每店 6, 单品店 12); 预测库存 = 现库存 + (供−需)×px_horizon; 预测价 = 引擎价格函数在预测库存上的值
    _shops_f = list((obs.get('town', {}) or {}).get('unlocked_shops', []) or [])
    _cnt = lambda names: sum(1 for s_ in _shops_f if s_ in names)
    _DEM = {'MILK': 1 + 6 * _cnt(('PIZZA_SHOP', 'ICE_CREAM_SHOP', 'SMOOTHIE_SHOP')), 'WOOL': 1 + 12 * _cnt(('YARN_STORE',)), 'EGG': 1 + 6 * _cnt(('BAKERY', 'BRUNCH_SPOT')),
            'STRAWBERRY': 1 + 6 * _cnt(('BRUNCH_SPOT', 'ICE_CREAM_SHOP', 'SMOOTHIE_SHOP', 'FARMERS_MARKET')), 'WHEAT': 1 + 6 * _cnt(('BAKERY', 'PIZZA_SHOP', 'ICE_CREAM_SHOP', 'FARMERS_MARKET')), 'MELON': 1 + 6 * _cnt(('FARMERS_MARKET', 'SMOOTHIE_SHOP')), 'FERTILIZER': 1 + 12 * _cnt(('PET_CAFE',))}
    def _daily_supply(farm_tiles):
        c = {'MILK': 0.0, 'WOOL': 0.0, 'EGG': 0.0, 'STRAWBERRY': 0.0, 'WHEAT': 0.0, 'MELON': 0.0, 'FERTILIZER': 0.0}
        for row in farm_tiles:
            for t in row:
                if not isinstance(t, dict): continue
                an = t.get('animal')
                if an == 'COW': c['MILK'] += 1.5; c['FERTILIZER'] += 1
                elif an == 'SHEEP': c['WOOL'] += 4.0 / 3; c['FERTILIZER'] += 1
                elif an == 'GOOSE': c['EGG'] += 2.0; c['FERTILIZER'] += 1
                elif t.get('kind') == 'PLANT':
                    cr = t.get('crop')
                    if cr == 'STRAWBERRY': c['STRAWBERRY'] += 0.8
                    elif cr == 'WHEAT': c['WHEAT'] += 1.0
                    elif cr == 'MELON': c['MELON'] += 0.5
        return c
    _SUP = _daily_supply(tiles)
    if len(obs['farms']) > 1:
        _SO = _daily_supply(obs['farms'][1 - p]['tiles'])
        for k_ in _SUP: _SUP[k_] += _SO.get(k_, 0.0)
    def px_forecast(it, d):
        inv_now = float(mkinv.get(it, 10000)); flow = _SUP.get(it, 0.0) - _DEM.get(it, 1)
        inv_f = max(0.0, inv_now + flow * _P['px_horizon'])
        return float(_price(it, int(inv_f)))
    def px(it, d):
        if _P['px_forecast']: return max(1.0, px_forecast(it, d))
        # 估值参考价: mode 0 = max(现价, 今晨价); 1 = 近 24 小时均价; 2 = max(现价, 24h 均价). 排障(1520000 d18 h8): 奶价被昨夜倾销砸到 $7, 照料估值 4-9 ⇒ 全天不照料, 而当日实际成交均价 $35
        now = float(mkpx.get(it, d)); h_ = _PX['hist'].get(it); hh = _PX['hh'].get(it) or []
        m24 = (sum(hh[-24:]) / len(hh[-24:])) if hh else now
        mode = _P['ref_px_mode']
        if mode == 1: return m24
        if mode == 2: return max(now, m24)
        return max(now, float(h_[-1][1])) if h_ else now
    p_straw, p_melon, p_wheat = px('STRAWBERRY', 120), px('MELON', 250), px('WHEAT', 25); p_tomato = px('TOMATO', 60)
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
    def _fb_(v):
        return v * ((1.0 + _P['due_boost_k'] * max(0, hour - 6) / 17.0) if _P['due_boost_k'] > 0 else 1.0)
    def _feedb_(v):
        return v * ((1.0 + _P['feed_boost_k'] * max(0, hour - 12) / 11.0) if _P['feed_boost_k'] > 0 else 1.0)
    def T(kind, tile, act, val, need=None, pool=None):
        tasks.append({'kind': kind, 'tile': tile, 'act': act, 'val': float(val), 'need': need, 'pool': pool, 'anim': kind in ('FEED', 'CARE', 'COLLECT_FERTILIZER') or (kind == 'HARVEST' and tile in _ANIM_TILES)})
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
                    pv = {'STRAWBERRY': p_straw, 'MELON': p_melon, 'WHEAT': p_wheat, 'TOMATO': p_tomato}.get(crop, 20)
                    fu = t.get('fertilized_until_day', -1)
                    if not t.get('watered_today', False) and not (crop == 'MELON' and (age > _P['melon_harvest_age'] or (age == _P['melon_harvest_age'] and not _P['melon_water_first']) or yu >= 6)) and not (crop == 'WHEAT' and age >= 5):
                        dying = (age <= 0) or (cu >= 1)          # 新种当日/已欠一日: 今晚不浇成草 [引擎 cu 初值 1, >=2 成草]
                        if dying: wv = (_V['water'] + 0.3 * pv) * _P['water_dying_k']
                        elif crop == 'STRAWBERRY': wv = (p_straw if (age >= 9 and (age - 9) % 2 == 0 and (fu >= day or (_P['water_anticipate'] and (t.get('fertilized_until_day', -1) < day) and ((9 <= age <= 10 or 13 <= age <= 14) if _P['straw_fert_mode'] == 1 else 8 <= age <= 15) and (shed.get('FERTILIZER', 0) + sum(iv.get('FERTILIZER', 0) for iv in invs)) > 0))) else 0.0) + _V['water'] * _P['water_idle_k']   # 只有施肥产出夜浇水才 +1; water_anticipate: 今日待施肥且有肥 ⇒ 视同已施
                        elif crop == 'WHEAT': wv = ((2.0 if fu >= day else 1.0) * p_wheat * _P['wheat_water_k'] if 2 <= age <= 4 else 0.0) + _V['water'] * _P['water_idle_k']   # 种下即 1 件, 窗内每浇 +1; 早一天凑够 3 件 = 早一天换轮 [探针 0903]
                        elif crop == 'MELON': wv = ((2.0 if fu >= day else 1.0) * p_melon if 6 <= age <= 12 and yu < 6 else 0.0) + _V['water'] * _P['water_idle_k']
                        elif crop == 'TOMATO': wv = (p_tomato if (7 <= age <= 10 and fu >= day) else 0.0) + _V['water'] * _P['water_idle_k']
                        else: wv = _V['water']
                        _due_b = (1.0 + _P['due_boost_k'] * max(0, hour - 6) / 17.0) if (_P['due_boost_k'] > 0 and ((crop == 'STRAWBERRY' and age in (9, 11, 13, 15)) or (crop == 'TOMATO' and 7 <= age <= 10) or (crop == 'MELON' and 6 <= age <= 12 and yu < 6))) else 1.0
                        T('WATER', (x, y), ['WATER'], wv * late * _due_b)
                    if crop == 'STRAWBERRY' and yu > 0:
                        # 莓持有上限 4 [引擎 max_yield]: 今夜产出(age-9 偶数, 前 4 次)会把 yu+1/+2 截断 ⇒ 产出夜前满值收(可搜: straw_cap_harvest)
                        _prod_tonight = (age >= 9 and (age - 9) % 2 == 0 and (age - 9) // 2 < 4)
                        _cap_risk = _P['straw_cap_harvest'] and _prod_tonight and yu + (2 if fu >= day else 1) > 4
                        T('HARVEST', (x, y), ['HARVEST'], yu * p_straw * (max(_P['harv_full_k'], _P['straw_expire_k']) if (yu >= 4 or _cap_risk or (_P['straw_expire_k'] > 0 and age >= 16)) else _P['harv_part_k']))
                    elif crop == 'TOMATO' and yu > 0:
                        T('HARVEST', (x, y), ['HARVEST'], yu * p_tomato * (0.95 if (yu >= 3 or age >= 11) else 0.6))
                    elif crop == 'MELON' and (age > _P['melon_harvest_age'] or (age == _P['melon_harvest_age'] and (not _P['melon_water_first'] or t.get('watered_today', False) or yu >= 6))):
                        T('HARVEST', (x, y), ['HARVEST'], max(1, yu) * p_melon * 0.9)
                    elif crop == 'WHEAT' and (age >= 5 or yu >= _P['wheat_yu_cut'] or (age >= 4 and (t.get('watered_today', False) or _P['wheat_harvest_mode'] == 1))):
                        T('HARVEST', (x, y), ['HARVEST'], max(1, yu) * p_wheat * 0.8)
                    _sfm = _P['straw_fert_mode']
                    _sf_ok = (8 <= age <= 15) if _sfm == 0 else ((9 <= age <= 10 or 13 <= age <= 14) if _sfm == 1 else ((8 <= age <= 9 or 12 <= age <= 13) if _sfm == 3 else (age in (9, 13) or (age in (10, 14) and fu < day - 1))))
                    if crop == 'STRAWBERRY' and fu < day and _sf_ok:
                        # v48 同城对照: 产出夜 浇+肥 覆盖 97% → 8 件/株; 我们 62% → 6.35 件/株. 每次施肥覆盖两个产出夜 = +2 件
                        T('FERTILIZE', (x, y), ['FERTILIZE'], _fb_((_V['fert_k'] * p_straw * 2.0 * _P['straw_fert_val_k']) - p_fert), need='FERT')
                    elif crop == 'WHEAT' and 1 <= age <= 3 and fu < day and 3.0 * p_wheat - p_fert > 0 and day >= _P['wheat_fert_from']:
                        T('FERTILIZE', (x, y), ['FERTILIZE'], (3.0 * p_wheat - p_fert) * _P['wheat_fert_k'], need='FERT')
                    elif crop == 'TOMATO' and 7 <= age <= 10 and fu < day:
                        T('FERTILIZE', (x, y), ['FERTILIZE'], _fb_(_V['fert_k'] * p_tomato * 2.0 - p_fert), need='FERT')
                    elif crop == 'MELON' and 5 <= age <= 9 and fu < day and yu < 6 and day >= _P['fert_melon_from'] and yu + (10 - age) < 6:   # 派工侧同样受日期门与「靠浇水到不了 6」约束(早期真账: d5-7 12 件 $95 的肥进了瓜)
                        T('FERTILIZE', (x, y), ['FERTILIZE'], _fb_(_V['fert_k'] * p_melon * 0.6 - p_fert), need='FERT')
                elif k == 'WEED':
                    T('DIG', (x, y), ['DIG'], _V['dig'])
                elif k in ('PASTURE', 'COOP') and t.get('animal'):
                    sp = t['animal']
                    if day > 0 and not t.get('fed_today', False):
                        # 喂 = 保畜(连续 2 个未喂日逃跑, 畜值 $300-500 + 余期产出) + 当日照料奖励条件
                        T('FEED', (x, y), ['FEED'], _feedb_((_V['feed'] + _P['feed_bonus_k'] * p_prod[sp] + (450.0 if t.get('consecutive_unfed', 0) >= 1 else 0.0)) * late * (_P['feed_eve_k'] if hour >= _P['feed_eve_h'] else 1.0)), need='WHEAT')   # 未喂一天 = 当天照料奖励作废 + 次日逃跑风险
                    if not t.get('cared_today', False):
                        T('CARE', (x, y), ['CARE'], max(_V['care_k'] * p_prod[sp], _P['care_min']) * late)
                    if t.get('fertilizer_available', False):
                        T('COLLECT_FERTILIZER', (x, y), ['COLLECT_FERTILIZER'], max(p_fert, _V['collect_min']) * (1.0 + _P['collect_perish_k']))   # 今天不收 = 明天那件没了(fertilizer_available 不累积)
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
             'ANIMAL_C': shed.get('GOOSE', 0), 'PLANT_STRAWBERRY': seeds.get('STRAWBERRY', 0) if day <= _pls_eff else 0,
             'PLANT_MELON': seeds.get('MELON', 0) if day <= PLAN['cut_melon'] else 0, 'PLANT_WHEAT': seeds.get('WHEAT', 0) if day <= PLAN['cut_wheat'] else 0, 'PLANT_TOMATO': seeds.get('TOMATO', 0) if day <= PLAN['cut_tomato'] else 0}
    free_slots = {'build_p': sorted(frees, key=lambda c: (abs(c[0] - 4) + abs(c[1] - 4), c[1], c[0])),
                  'build_c': sorted(frees, key=lambda c: (abs(c[0] - 4) + abs(c[1] - 4), c[1], c[0]))}

    def dist(a, b): return abs(a[0] - b[0]) + abs(a[1] - b[1])
    def shed_near(u): return min(SHED, key=lambda c: dist(u, c))
    def carried_value(inv_):
        # 麦/肥只在「已无喂食/施肥需求」时算可交付(否则取来的投入品会被当成该放回的货, 仓边取放死循环)
        pv_ = {'MILK': p_prod['COW'], 'WOOL': p_prod['SHEEP'], 'EGG': p_prod['GOOSE'], 'STRAWBERRY': p_straw, 'MELON': p_melon, 'TOMATO': p_tomato}
        if unfed_total == 0 and not _P['drop_prod_only']: pv_['WHEAT'] = p_wheat
        if due_total == 0 and not _P['drop_prod_only']: pv_['FERTILIZER'] = p_fert
        return sum(inv_.get(k, 0) * pv_.get(k, 0) for k in _PRODUCTS), sum(inv_.get(k, 0) for k in pv_)   # 麦/肥是投入品: 取来是为了喂/施, 不计入「该放回仓」的价值(否则仓边 取→放→取 死循环)

    # 象限 = (x>=5, y>=5); 各区任务数 → 应配单位数; 单位按到区中心距离贪心配区; 本区还有任务时出区任务效用 × zone_k
    _zone = lambda t: (t[0] >= 5, t[1] >= 5)
    _zcnt = {}
    for x in tasks:
        if x.get('tile') is not None: _zcnt[_zone(x['tile'])] = _zcnt.get(_zone(x['tile']), 0) + 1
    _home = {}
    if _P['zone_k'] < 1.0 and _zcnt:
        _tot = float(sum(_zcnt.values())); _quota = {z: max(1, int(round(n_units * c / _tot))) for z, c in _zcnt.items()}
        _cent = {z: (7 if z[0] else 2, 7 if z[1] else 2) for z in _zcnt}
        _left = set(range(n_units))
        for z in sorted(_zcnt, key=lambda z: -_zcnt[z]):
            for _ in range(_quota[z]):
                if not _left: break
                ui_ = min(_left, key=lambda i: abs(units[i][0] - _cent[z][0]) + abs(units[i][1] - _cent[z][1])); _home[ui_] = z; _left.discard(ui_)
    def _zf(ui, tile):
        h = _home.get(ui)
        return 1.0 if (h is None or tile is None or _zone(tile) == h or _zcnt.get(h, 0) == 0) else _P['zone_k']
    _KEEPERS = set()
    if int(_P['keeper_n']) > 0 and animals:
        _acx = sum(a[0] for a in animals) / len(animals); _acy = sum(a[1] for a in animals) / len(animals)
        _cand = sorted(range(1, n_units), key=lambda i: abs(units[i][0] - _acx) + abs(units[i][1] - _acy) + 0.001 * i)
        _need_k = int(_P['keeper_n']) if not _P['keeper_auto'] else max(1, min(n_units - 1, int((len(animals) * 3 + 17) // 18)))
        _KEEPERS = set(_cand[:_need_k])
    def unit_options(ui, inv_):
        u = units[ui]; opts = []
        cw = _V['walk']; cwk = _V['walk'] / 20.0 * _P['walk_cost_k']   # 每步折价系数(1 步 ≈ 一个动作机会); walk_cost_k 放大走路惩罚
        _kn = int(_P['keeper_n']); _is_keeper = _kn > 0 and ui in _KEEPERS
        _kfree = _kn > 0 and hour >= int(_P['keeper_free_h'])
        for ti, x in enumerate(tasks):
            if x.get('taken'): continue
            if _kn > 0 and not _kfree and _is_keeper and not x.get('anim') and _P['keeper_mode'] == 1: continue
            if x['need'] == 'WHEAT' and inv_.get('WHEAT', 0) <= 0: continue
            if x['need'] == 'FERT' and inv_.get('FERTILIZER', 0) <= 0: continue
            if x['kind'] == 'BUILD':
                cands = [c for c in free_slots[x['pool']] if c not in claimed]
                if not cands: continue
                tile = cands[0]
            else:
                tile = x['tile']
            d = dist(u, tile)
            if _P['reach_gate'] and d > 23 - hour: continue   # 今天走不到(单位每天 h0 回仓位; 整局 647 步走到半路天黑)
            if _P['far_gate'] > 0 and d > int(_P['far_gate']) and x['val'] < _P['far_val']: continue
            _same = bool(_LAST.get(ui) and _LAST[ui][1] == tile)
            bonus = _V['stick'] if _same else 0.0   # 同一格连做(喂→照料→收肥), 不限种类
            _kb = _P['keeper_bonus_k'] if (_kn > 0 and _is_keeper and x.get('anim')) else 1.0
            opts.append(((x['val'] + bonus) * _kb * (_P['stick_mult'] if _same else 1.0) * (_P['adj_k'] if d == 1 else 1.0) * _zf(ui, tile) / (1.0 + cwk * d), d, ('task', ti, tile)))
        sh = shed_near(u); ds = dist(u, sh)
        # 仓位任务(单位专属)
        for sp, kd, emp in (('COW', 'PASTURE', pastures_empty), ('SHEEP', 'PASTURE', pastures_empty), ('GOOSE', 'COOP', coops_empty)):
            if inv_.get(sp, 0) > 0:
                targs = [c for c in emp if c not in claimed]
                if targs:
                    tt = min(targs, key=lambda c: dist(u, c))
                    opts.append((_V['place'] / (1.0 + cwk * dist(u, tt)), dist(u, tt), ('place', sp, tt)))
        if pools['ANIMAL_P'] > 0 and len([c for c in pastures_empty if c not in claimed]) > 0 and not any(inv_.get(s, 0) for s in ('COW', 'SHEEP', 'GOOSE')):
            opts.append((_V['fetch'] / (1.0 + cwk * ds), ds, ('pickup_animal', 'P', sh)))
        if pools['ANIMAL_C'] > 0 and len([c for c in coops_empty if c not in claimed]) > 0 and not any(inv_.get(s, 0) for s in ('COW', 'SHEEP', 'GOOSE')):
            opts.append((_V['fetch'] / (1.0 + cwk * ds), ds, ('pickup_animal', 'C', sh)))
        if _P['feed_net_carried'] == 2:
            _unfed_tiles = [(a_[0], a_[1]) for a_ in animals if not a_[3]]
            _carried_wheat = sum(inv_of[i_].get('WHEAT', 0) for i_ in range(n_units) if any(abs(units[i_][0] - tx) + abs(units[i_][1] - ty) <= 2 for tx, ty in _unfed_tiles))   # 只算离未喂动物 2 格内单位的麦(物流计数: 站畜栏无麦 1405/2 局而仓有麦)
        else:
            _carried_wheat = sum(x.get('WHEAT', 0) for x in inv_of) if _P['feed_net_carried'] else 0
        _carried_fert = sum(x.get('FERTILIZER', 0) for x in inv_of)
        if day > 0 and pools['WHEAT'] > 0 and unfed_total - _carried_wheat > 0 and inv_.get('WHEAT', 0) == 0:
            k = min(_V['wheat_k'], unfed_total - _carried_wheat, pools['WHEAT'])
            opts.append((_V['feed'] * k * 0.9 / (1.0 + cwk * ds), ds, ('pickup', 'WHEAT', k, sh)))
        if pools['FERT'] > 0 and due_total - _carried_fert > 0 and inv_.get('FERTILIZER', 0) == 0:
            k = min(_V['fert_take'], due_total - _carried_fert, pools['FERT'])
            # 每件肥的净值 = 施肥收益(莓 +1 件/产出夜) − 肥本身卖价; 旧值 fert_k×莓价×k 把取肥抬到 00+ ⇒ 单位在仓边反复取/放(op_trace 取 19-39/日)
            opts.append((max(0.0, _V['fert_k'] * p_straw * 2.0 - p_fert) * k * 0.7 / (1.0 + cwk * ds), ds, ('pickup', 'FERTILIZER', k, sh)))
        cv, n_car = carried_value(inv_)
        if cv > 0:
            # 放回系数: 平时 drop_k; 背上 ≥ drop_full_n 件或傍晚 ≥ drop_eve_h 时升到 1.0(夜里进仓超 100 即丢, 白天不送到仓 = 白干)
            _load = sum(shed.values()) + sum(sum(v for k, v in iv.items()) for iv in invs)   # 现在仓内 + 全体背上 = 今夜入仓量(下限)
            # 傍晚放回按「最后出发时刻」个体化: 到仓 ds 步 + 1 步放, 必须在 h23 前完成; 够不着今天就不再奔仓(自审: h20 后走步 596/局, 夜丢 108 件 $9.5k/局)
            _dl_ = int(_P['end_drop_dl']) if PLAN['day29'] else 23
            _last_chance = (hour + ds + 1 >= _dl_ - _P['drop_eve_margin']) if _P['drop_eve_mode'] else (hour >= _P['drop_eve_h'])
            _reachable = (hour + ds + 1 <= _dl_) if _P['drop_eve_mode'] else True
            if _P['end_drop_mode'] and PLAN['day29']:
                _last_chance = (hour + ds + 1 >= _dl_ - _P['drop_eve_margin']); _reachable = (hour + ds + 1 <= _dl_)
            _risk = ((_load >= _P['drop_risk_frac'] * 100.0 and hour >= _P['drop_risk_h']) or _last_chance) and _reachable
            liq = max(_V['drop_k'] * (6.0 if (PLAN['day29'] and hour >= 15) else 1.0), (min(1.0, n_car / float(_P['drop_full_n'])) if _risk else 0.0), 1.0 if (_last_chance and _reachable) else 0.0)
            if (not _P['drop_near_only']) or ds <= int(_P['drop_near_d']) or _last_chance or (PLAN['day29'] and hour >= 15):
                opts.append((cv * liq / (1.0 + cwk * ds), ds, ('drop', sh)))
        for crop, base in (('STRAWBERRY', _V['plant_straw']), ('MELON', _V['plant_melon']), ('WHEAT', _V['plant_wheat']), ('TOMATO', _P['plant_tomato_v'])):
            if hour <= 20 and pools['PLANT_' + crop] > 0:
                cf = [c for c in crop_free if c not in claimed]
                if cf:
                    tt = min(cf, key=lambda c: dist(u, c))
                    opts.append((base * labor_fac / (1.0 + cwk * dist(u, tt)), dist(u, tt), ('plant', crop, tt)))
        return opts

    claimed = set()
    ops = [None] * n_units
    inv_of = [dict(invs[ui]) if ui < len(invs) else {} for ui in range(n_units)]
    free_units = set(range(n_units))
    if _P['routine_mode']:
        # ---- 例程调度器(0903 核心测试): 静态分组 + 固定顺序 ----
        _by_tile = {}
        for ti, x in enumerate(tasks):
            if x.get('taken') or x.get('tile') is None: continue
            _by_tile.setdefault(x['tile'], []).append(ti)
        _pri_r = {'FEED': 0, 'CARE': 1, 'COLLECT_FERTILIZER': 2, 'HARVEST': 3, 'FERTILIZE': 4, 'WATER': 5}
        _tiles_all = sorted(_by_tile.keys(), key=lambda c: (c[0], c[1]))
        _anim_tiles = [c for c in _tiles_all if any(tasks[ti]['kind'] in ('FEED', 'CARE', 'COLLECT_FERTILIZER') for ti in _by_tile[c])]
        _crop_tiles = [c for c in _tiles_all if c not in set(_anim_tiles)]
        # 空格(可种)也按行序分给单位
        _plant_free = sorted([c for c in crop_free if c not in claimed], key=lambda c: (c[0], c[1]))
        _groups = [[] for _ in range(n_units)]
        for i_, c in enumerate(_anim_tiles): _groups[i_ % n_units].append(c)
        if n_units > 0:
            _per = max(1, -(-len(_crop_tiles) // n_units))
            for i_ in range(n_units): _groups[i_] += _crop_tiles[i_ * _per:(i_ + 1) * _per]
            _perf = max(1, -(-len(_plant_free) // n_units))
            _pfree = {i_: _plant_free[i_ * _perf:(i_ + 1) * _perf] for i_ in range(n_units)}
        else: _pfree = {}
        def _step_to(u, tgt):
            m_ = _mv(u[0], u[1], tgt[0], tgt[1]); return [m_] if m_ else None
        _near_shed_unit = min(range(n_units), key=lambda i_: dist(units[i_], shed_near(units[i_]))) if n_units else -1
        for ui in range(n_units):
            if ops[ui] is not None: continue
            u = units[ui]; inv_ = inv_of[ui]; grp = _groups[ui] if ui < len(_groups) else []
            sh = shed_near(u); ds = dist(u, sh)
            unfed_g = [c for c in grp if any(tasks[ti]['kind'] == 'FEED' for ti in _by_tile.get(c, []))]
            fert_g = [c for c in grp if any(tasks[ti]['kind'] == 'FERTILIZE' for ti in _by_tile.get(c, []))]
            act = None
            # ⓪ 放畜 / 取畜 / 建棚(离仓最近的单位负责; 背着动物的先去放)
            _carry_an = next((sp_ for sp_ in ('COW', 'SHEEP', 'GOOSE') if inv_.get(sp_, 0) > 0), None)
            if _carry_an is not None:
                _emp = coops_empty if _carry_an == 'GOOSE' else pastures_empty
                _targs = [c for c in _emp if c not in claimed]
                if _targs:
                    tt = min(_targs, key=lambda c: dist(u, c))
                    if u == tt: claimed.add(tt); act = ['PLACE', _carry_an]
                    else: act = _step_to(u, tt)
            if act is None and ui == _near_shed_unit:
                _bt = [ti for ti, x in enumerate(tasks) if not x.get('taken') and x['kind'] == 'BUILD']
                if _bt:
                    x = tasks[_bt[0]]; cands_ = [c for c in free_slots[x['pool']] if c not in claimed]
                    if cands_:
                        tt = cands_[0]
                        if u == tt: x['taken'] = True; claimed.add(tt); act = x['act']
                        else: act = _step_to(u, tt)
                if act is None and not any(inv_.get(sp_, 0) for sp_ in ('COW', 'SHEEP', 'GOOSE')):
                    if pools['ANIMAL_P'] > 0 and [c for c in pastures_empty if c not in claimed]:
                        if ds == 0: sp_ = 'COW' if shed_left.get('COW', 0) > 0 else 'SHEEP'; shed_left[sp_] = shed_left.get(sp_, 0) - 1; pools['ANIMAL_P'] -= 1; act = ['PICKUP', sp_, 1]
                        else: act = _step_to(u, sh)
                    elif pools['ANIMAL_C'] > 0 and [c for c in coops_empty if c not in claimed]:
                        if ds == 0: shed_left['GOOSE'] = shed_left.get('GOOSE', 0) - 1; pools['ANIMAL_C'] -= 1; act = ['PICKUP', 'GOOSE', 1]
                        else: act = _step_to(u, sh)
            # ① 取麦 / 取肥
            if act is None and unfed_g and inv_.get('WHEAT', 0) <= 0 and pools['WHEAT'] > 0:
                if ds == 0: k_ = min(int(_V['wheat_k']), len(unfed_g), pools['WHEAT']); pools['WHEAT'] -= k_; act = ['PICKUP', 'WHEAT', k_]
                else: act = _step_to(u, sh)
            elif fert_g and inv_.get('FERTILIZER', 0) <= 0 and pools['FERT'] > 0 and not unfed_g:
                if ds == 0: k_ = min(int(_V['fert_take']), len(fert_g), pools['FERT']); pools['FERT'] -= k_; act = ['PICKUP', 'FERTILIZER', k_]
                else: act = _step_to(u, sh)
            if act is None:
                # ② 动物 → ③ 作物: 先看当前格能做的, 再按固定顺序找下一个目标
                order_tiles = [c for c in grp if c in _anim_tiles] + [c for c in grp if c not in _anim_tiles]
                target = None; tgt_ti = None
                for c in order_tiles:
                    cand = [ti for ti in _by_tile.get(c, []) if not tasks[ti].get('taken') and tasks[ti]['kind'] in _pri_r
                            and not (tasks[ti]['need'] == 'WHEAT' and inv_.get('WHEAT', 0) <= 0) and not (tasks[ti]['need'] == 'FERT' and inv_.get('FERTILIZER', 0) <= 0)]
                    if cand:
                        cand.sort(key=lambda ti: _pri_r[tasks[ti]['kind']]); target = c; tgt_ti = cand[0]; break
                if target is None:
                    # 种植: 组内空格 + 有种子
                    for crop_, base_ in (('STRAWBERRY', 0), ('MELON', 0), ('WHEAT', 0)):
                        if hour <= 20 and pools.get('PLANT_' + crop_, 0) > 0:
                            cf = [c for c in _pfree.get(ui, []) if c not in claimed]
                            if cf: target = min(cf, key=lambda c: dist(u, c)); tgt_ti = ('plant', crop_); break
                if target is not None:
                    if u == target:
                        if isinstance(tgt_ti, tuple):
                            claimed.add(target); pools['PLANT_' + tgt_ti[1]] -= 1; act = ['PLANT', tgt_ti[1]]
                        else:
                            x = tasks[tgt_ti]; x['taken'] = True; claimed.add(target); act = x['act']; _LAST[ui] = (x['kind'], target)
                    else:
                        act = _step_to(u, target)
            if act is None:
                # ④ 送货 / ⑤ 空转
                carried = sum(v for k_, v in inv_.items() if k_ not in (('COW', 'SHEEP', 'GOOSE', 'WHEAT', 'FERTILIZER') if _P['drop_prod_only'] else ('COW', 'SHEEP', 'GOOSE')))
                if carried > 0 and (hour >= 20 or carried >= int(_P['drop_full_n'])):
                    act = ['DROP'] if ds == 0 else _step_to(u, sh)
                if act is None: act = ['PASS']
            ops[ui] = act; free_units.discard(ui)
    if _P['fert_chain']:
        for ui in range(n_units):
            if ops[ui] is not None or inv_of[ui].get('FERTILIZER', 0) <= 0: continue
            u = units[ui]; t_ = tiles[u[1]][u[0]] if 0 <= u[1] < 10 and 0 <= u[0] < 10 else None
            if isinstance(t_, dict) and t_.get('kind') == 'PLANT' and t_.get('crop') == 'STRAWBERRY' and t_.get('fertilized_until_day', -1) < day and ((day - t_.get('planted_day', day)) in (9, 11, 13, 15) or (_P['fert_chain'] >= 2 and (day - t_.get('planted_day', day)) in (8, 10, 12, 14))):
                ti_ = next((i_ for i_, x_ in enumerate(tasks) if x_.get('tile') == u and x_['kind'] == 'FERTILIZE' and not x_.get('taken')), None)
                if ti_ is not None: tasks[ti_]['taken'] = True
                ops[ui] = ['FERTILIZE']; claimed.add(u); free_units.discard(ui); _LAST[ui] = ('FERT_CHAIN', u)
    if _P['end_drop_mode'] == 2 and PLAN['day29']:
        for ui in range(n_units):
            if ops[ui] is not None: continue
            u = units[ui]; sh = shed_near(u); ds = dist(u, sh); cv, n_car = carried_value(inv_of[ui])
            if cv > 0 and hour + ds + 1 >= int(_P['end_drop_dl']) - _P['drop_eve_margin']:
                m_ = _mv(u[0], u[1], sh[0], sh[1]); ops[ui] = [m_] if m_ else ['DROP']; free_units.discard(ui); _LAST[ui] = ('END_DROP', sh)
    if _P['chain_first']:
        _pri = {'FEED': 0, 'CARE': 1, 'COLLECT_FERTILIZER': 2, 'HARVEST': 3, 'FERTILIZE': 4, 'WATER': 5}
        for ui in range(n_units):
            u = units[ui]; here = [(_pri.get(x['kind'], 9), ti) for ti, x in enumerate(tasks) if not x.get('taken') and x.get('tile') == u and x['kind'] in _pri and x['val'] > 0
                    and not (x['need'] == 'WHEAT' and inv_of[ui].get('WHEAT', 0) <= 0) and not (x['need'] == 'FERT' and inv_of[ui].get('FERTILIZER', 0) <= 0)]
            if here:
                here.sort(); ti = here[0][1]; x = tasks[ti]; x['taken'] = True; claimed.add(u)
                ops[ui] = x['act']; _LAST[ui] = (x['kind'], u); free_units.discard(ui)
    if _P['berry_keeper'] and n_units >= 2 and day >= 8:
        _ku = int(_P['berry_keeper_unit'])
        if _ku < n_units and ops[_ku] is None:
            if _KEEP.get('day') != day: _KEEP.clear(); _KEEP['day'] = day; _KEEP['picked'] = 0
            _due = []
            for _y in range(10):
                for _x in range(10):
                    _t = tiles[_y][_x]
                    if isinstance(_t, dict) and _t.get('kind') == 'PLANT' and _t.get('crop') == 'STRAWBERRY' and (day - _t.get('planted_day', day)) in (9, 11, 13, 15):
                        _nf = _t.get('fertilized_until_day', -1) < day; _nw = not _t.get('watered_today', False)
                        if (_nf or _nw) and (_x, _y) not in claimed: _due.append(((_x, _y), _nf, _nw))
            if _due and hour <= int(_P['berry_keeper_h']):
                u = units[_ku]; inv_ = inv_of[_ku]; _need_f = sum(1 for _c, _nf, _nw in _due if _nf)
                sh = shed_near(u)
                if _need_f > inv_.get('FERTILIZER', 0) and pools['FERT'] > 0 and not _KEEP['picked']:
                    if dist(u, sh) == 0: k_ = min(_need_f - inv_.get('FERTILIZER', 0), pools['FERT'], int(_V['fert_take'])); pools['FERT'] -= k_; ops[_ku] = ['PICKUP', 'FERTILIZER', k_]; _KEEP['picked'] = 1
                    else: ops[_ku] = [_mv(u[0], u[1], sh[0], sh[1])]
                    free_units.discard(_ku); _LAST[_ku] = ('KEEP_FETCH', sh)
                else:
                    _cands = [(_c, _nf, _nw) for _c, _nf, _nw in _due if (_nf and inv_.get('FERTILIZER', 0) > 0) or _nw]
                    if _cands:
                        _c, _nf, _nw = min(_cands, key=lambda z: dist(u, z[0]))
                        if u == _c:
                            _act = ['FERTILIZE'] if (_nf and inv_.get('FERTILIZER', 0) > 0) else ['WATER']
                            for x_ in tasks:
                                if x_.get('tile') == _c and x_['kind'] == _act[0]: x_['taken'] = True
                            ops[_ku] = _act; claimed.add(_c)
                        else: ops[_ku] = [_mv(u[0], u[1], _c[0], _c[1])]
                        free_units.discard(_ku); _LAST[_ku] = ('KEEP', _c)
    if _P['zone_mode'] and n_units >= 3:
        _ck = ('WATER', 'HARVEST', 'FERTILIZE')
        if _ZONES.get('day') != day or hour == 0:
            _ct = sorted({x['tile'] for x in tasks if x.get('tile') is not None and x['kind'] in _ck}, key=lambda c: (c[1] // 2, c[0] if (c[1] // 2) % 2 == 0 else -c[0]))
            _nz = max(0, min(n_units - int(_P['zone_keep']), -(-len(_ct) // int(_P['zone_size']))))
            _per = -(-len(_ct) // _nz) if _nz else 0
            _ZONES.clear(); _ZONES['day'] = day; _ZONES['zones'] = [set(_ct[i_ * _per:(i_ + 1) * _per]) for i_ in range(_nz)]; _ZONES['units'] = list(range(n_units - _nz, n_units))
        for zi_, ui in enumerate(_ZONES.get('units', [])):
            if ui >= n_units or ops[ui] is not None or zi_ >= len(_ZONES['zones']): continue
            z_ = _ZONES['zones'][zi_]; u = units[ui]; inv_ = inv_of[ui]
            due_ = [x for x in tasks if not x.get('taken') and x['kind'] == 'FERTILIZE' and x['tile'] in z_ and x['val'] > 0]
            if due_ and inv_.get('FERTILIZER', 0) <= 0 and pools['FERT'] > 0 and hour <= int(_P['zone_fert_h']):
                sh = shed_near(u)
                if dist(u, sh) == 0: k_ = min(len(due_), pools['FERT'], int(_V['fert_take'])); pools['FERT'] -= k_; ops[ui] = ['PICKUP', 'FERTILIZER', k_]
                else: ops[ui] = [_mv(u[0], u[1], sh[0], sh[1])]
                free_units.discard(ui); _LAST[ui] = ('ZONE_FERT', sh); continue
            cand_ = [(ti_, x) for ti_, x in enumerate(tasks) if not x.get('taken') and x['kind'] in _ck and x['tile'] in z_ and x['val'] > 0 and not (x['need'] == 'FERT' and inv_.get('FERTILIZER', 0) <= 0)]
            if not cand_: continue
            ti_, x = min(cand_, key=lambda p_: (dist(u, p_[1]['tile']), -p_[1]['val'])); tl = x['tile']
            x['taken'] = True; claimed.add(tl); m_ = _mv(u[0], u[1], tl[0], tl[1]); ops[ui] = [m_] if m_ else x['act']; _LAST[ui] = (x['kind'], tl); free_units.discard(ui)
    if _P['route_mode']:
        for ui in range(n_units):
            if ops[ui] is not None or not _ROUTE.get(ui): continue
            u = units[ui]; q = _ROUTE[ui]
            while q:
                kd, tl = q[0]
                ti2 = next((i2 for i2, x2 in enumerate(tasks) if x2['kind'] == kd and x2.get('tile') == tl and not x2.get('taken') and x2['val'] > 0
                            and not (x2['need'] == 'WHEAT' and inv_of[ui].get('WHEAT', 0) <= 0) and not (x2['need'] == 'FERT' and inv_of[ui].get('FERTILIZER', 0) <= 0)), None)
                if ti2 is None or dist(u, tl) > int(_P['route_r']) + 2: q.pop(0); continue
                x2 = tasks[ti2]; x2['taken'] = True; claimed.add(tl); m2 = _mv(u[0], u[1], tl[0], tl[1]); ops[ui] = [m2] if m2 else x2['act']; _LAST[ui] = (x2['kind'], tl); free_units.discard(ui)
                if not m2: q.pop(0)
                break
    # ============================================================================
    # 日排班(dayplan, STRATEGY.md §"0904 日排班执行器规格"): h0(及 h12 复排)按象限把"今晚必做"
    # (产出格施肥→浇水、每畜喂/照料/收、到期收割)分给单位, 组内按"截止期(h23)−现在−路程"最紧先做;
    # 单位无待办时本段完全不碰它, 落回下面原有拍卖(不变)。默认 dayplan_mode=0, 整段不跑, 不影响任何既有行为。
    # ============================================================================
    if _P['dayplan_mode'] == 1:
        def _dp_pv(k_):
            return {'STRAWBERRY': p_straw, 'TOMATO': p_tomato, 'MELON': p_melon, 'WHEAT': p_wheat,
                    'COW': p_prod['COW'], 'SHEEP': p_prod['SHEEP'], 'GOOSE': p_prod['GOOSE']}.get(k_, 0.0)
        _dp_zone = lambda tl: (tl[0] >= 5, tl[1] >= 5)

        def _dp_build():
            # 必做任务单 D(现场重扫, 每小时自然反映"已做/未做"——完成状态就是引擎状态本身, 不另存进度)
            out = []
            for zx, zy in scan['zones']:
                for dy in range(5):
                    for dx in range(5):
                        x, y = zx + dx, zy + dy
                        t = tiles[y][x]
                        if not isinstance(t, dict): continue
                        k_ = t.get('kind')
                        if k_ == 'PLANT':
                            crop = t.get('crop', ''); age = day - t.get('planted_day', day)
                            yu = t.get('yield_units', 0); fu = t.get('fertilized_until_day', -1)
                            watered = t.get('watered_today', False)
                            if crop == 'STRAWBERRY':
                                if age in (9, 11, 13, 15):
                                    if fu < day: out.append({'kind': 'FERTILIZE', 'tile': (x, y), 'act': ['FERTILIZE'], 'need': 'FERT', 'pv': _dp_pv('STRAWBERRY')})
                                    if not watered: out.append({'kind': 'WATER', 'tile': (x, y), 'act': ['WATER'], 'need': None, 'pv': _dp_pv('STRAWBERRY')})
                                if yu > 0 and (yu >= 4 or age >= 16):
                                    out.append({'kind': 'HARVEST', 'tile': (x, y), 'act': ['HARVEST'], 'need': None, 'pv': _dp_pv('STRAWBERRY')})
                            elif crop == 'TOMATO':
                                if 7 <= age <= 10:
                                    if fu < day: out.append({'kind': 'FERTILIZE', 'tile': (x, y), 'act': ['FERTILIZE'], 'need': 'FERT', 'pv': _dp_pv('TOMATO')})
                                    if not watered: out.append({'kind': 'WATER', 'tile': (x, y), 'act': ['WATER'], 'need': None, 'pv': _dp_pv('TOMATO')})
                            elif crop == 'MELON':
                                _ready = age > _P['melon_harvest_age'] or (age == _P['melon_harvest_age'] and (not _P['melon_water_first'] or watered or yu >= 6))
                                if 6 <= age <= 12 and yu < 6 and not watered and not _ready:
                                    out.append({'kind': 'WATER', 'tile': (x, y), 'act': ['WATER'], 'need': None, 'pv': _dp_pv('MELON')})
                                if 5 <= age <= 9 and fu < day and yu < 6 and day >= _P['fert_melon_from'] and yu + (10 - age) < 6:
                                    out.append({'kind': 'FERTILIZE', 'tile': (x, y), 'act': ['FERTILIZE'], 'need': 'FERT', 'pv': _dp_pv('MELON')})
                                if yu > 0 and _ready:
                                    out.append({'kind': 'HARVEST', 'tile': (x, y), 'act': ['HARVEST'], 'need': None, 'pv': _dp_pv('MELON')})
                            elif crop == 'WHEAT':
                                wh_cut = _P['wheat_cut_early'] if day < 8 else _P['wheat_cut_late']
                                if yu > 0 and (age >= wh_cut + 1 or yu >= _P['wheat_yu_cut'] or (age >= wh_cut and (watered or _P['wheat_harvest_mode'] == 1))):
                                    out.append({'kind': 'HARVEST', 'tile': (x, y), 'act': ['HARVEST'], 'need': None, 'pv': _dp_pv('WHEAT')})
                        elif k_ in ('PASTURE', 'COOP') and t.get('animal'):
                            sp = t['animal']; pv = _dp_pv(sp)
                            if day > 0 and not t.get('fed_today', False):
                                out.append({'kind': 'FEED', 'tile': (x, y), 'act': ['FEED'], 'need': 'WHEAT', 'pv': pv, 'cu': t.get('consecutive_unfed', 0)})
                            if not t.get('cared_today', False):
                                out.append({'kind': 'CARE', 'tile': (x, y), 'act': ['CARE'], 'need': None, 'pv': pv})
                            if t.get('fertilizer_available', False):
                                out.append({'kind': 'COLLECT_FERTILIZER', 'tile': (x, y), 'act': ['COLLECT_FERTILIZER'], 'need': None, 'pv': p_fert})
                            if t.get('yield_units', 0) > 0:
                                out.append({'kind': 'HARVEST', 'tile': (x, y), 'act': ['HARVEST'], 'need': None, 'pv': pv})
            return out
        dtasks = _dp_build()
        _DP_GATE = 10   # 截止期(h23)−现在−路程 ≤ 此值才算"紧"; h13 起 min_d<=0 等于不设门槛(23-13-10=0)
        # h0/h12 复排: 单位数 ∝ 象限任务数(大余数法), 各区选距区中心最近的单位
        if hour == 0 or hour == 12 or _DAYPLAN.get('day') != day:
            zcnt = {}
            for t_ in dtasks: zcnt[_dp_zone(t_['tile'])] = zcnt.get(_dp_zone(t_['tile']), 0) + 1
            zkeys = sorted({(zx >= 5, zy >= 5) for zx, zy in scan['zones']})
            tot = float(sum(zcnt.get(z, 0) for z in zkeys))
            assign = {}
            if zkeys and tot > 0:
                raw = {z: n_units * zcnt.get(z, 0) / tot for z in zkeys}
                quota = {z: int(raw[z]) for z in zkeys}
                left_n = n_units - sum(quota.values())
                order = sorted(zkeys, key=lambda z: -(raw[z] - quota[z]))
                for i_ in range(max(0, left_n)):
                    if not order: break
                    quota[order[i_ % len(order)]] += 1
                cent = {z: (7 if z[0] else 2, 7 if z[1] else 2) for z in zkeys}
                left_u = set(range(n_units))
                for z in sorted(zkeys, key=lambda z: -quota[z]):
                    for _ in range(quota[z]):
                        if not left_u: break
                        ui_ = min(left_u, key=lambda i_: abs(units[i_][0] - cent[z][0]) + abs(units[i_][1] - cent[z][1]))
                        assign[ui_] = z; left_u.discard(ui_)
            _DAYPLAN['day'] = day; _DAYPLAN['assign'] = assign
            _DPTGT.clear()
        assign = _DAYPLAN.get('assign', {})
        tasks_by_key = {(x_['kind'], x_['tile']): x_ for x_ in tasks if x_.get('tile') is not None}
        dp_claimed = set()
        wheat_need_tot = sum(1 for t_ in dtasks if t_['need'] == 'WHEAT')
        fert_need_tot = sum(1 for t_ in dtasks if t_['need'] == 'FERT')
        wheat_short = pools['WHEAT'] < wheat_need_tot
        fert_short = pools['FERT'] < fert_need_tot
        for ui in range(n_units):
            z = assign.get(ui)
            if z is None: continue
            u = units[ui]
            # 送货优先于下一个必做任务(否则收下的莓/瓜/麦/奶/毛一直背在身上, 仓里永远等不到货, 卖不掉也喂不到):
            # 只在"背够一批"或"今天再不走就送不到仓"两种情形才打断, 避免傍晚为 1 件货反复往返偷走 h18-23 的施肥/浇水/喂食时间
            _cv0, _ncar0 = carried_value(inv_of[ui])
            if _cv0 > 0:
                _sh0 = shed_near(u); _ds0 = dist(u, _sh0)
                _must_now = (hour + _ds0 + 1 >= 24) or (PLAN['day29'] and hour >= 20)
                if _ncar0 >= int(_P['drop_full_n']) or _must_now:
                    ops[ui] = [_mv(u[0], u[1], _sh0[0], _sh0[1])] if _ds0 > 0 else ['DROP']
                    free_units.discard(ui); continue
            zone_tasks = [t_ for t_ in dtasks if _dp_zone(t_['tile']) == z and (t_['kind'], t_['tile']) not in dp_claimed]
            if not zone_tasks: continue
            cur = _DPTGT.get(ui)
            tgt = next((t_ for t_ in zone_tasks if (t_['kind'], t_['tile']) == cur), None)
            if tgt is None:
                def _dp_rank(t_):
                    d_ = dist(u, t_['tile'])
                    boost = 0.0
                    if t_['need'] == 'WHEAT' and wheat_short: boost = 1e6 + t_.get('cu', 0) * 1000.0 + t_.get('pv', 0.0)
                    elif t_['need'] == 'FERT' and fert_short: boost = 1e6 + t_.get('pv', 0.0)
                    return (-boost, d_, -t_.get('pv', 0.0))
                # 早上/上午 slack 还很大时不硬拉单位(把 h0-12 让给拍卖种植/番茄/DIG——种植本身要求 hour<=20,
                # 若单位一早就被日排班占满, 种子/DIG 只能等傍晚零星几个单位轮空才做, 经济活动会整段断档);
                # 只在"截止期−现在−路程"已经收紧到 _DP_GATE 以内(快来不及了)时才强占, 越晚门槛越松, h13 起等于不设门槛
                cands = [t_ for t_ in zone_tasks if dist(u, t_['tile']) <= 23 - hour and (23 - hour - dist(u, t_['tile'])) <= _DP_GATE]
                if not cands: continue
                cands.sort(key=_dp_rank)
                tgt = cands[0]
                _DPTGT[ui] = (tgt['kind'], tgt['tile'])
            need = tgt['need']; inv_ = inv_of[ui]
            item = 'WHEAT' if need == 'WHEAT' else ('FERTILIZER' if need == 'FERT' else None)
            if need is not None and inv_.get(item, 0) <= 0:
                poolk = 'WHEAT' if need == 'WHEAT' else 'FERT'
                if pools[poolk] <= 0:
                    # 真无库存: 不占用这个单位, 交还目标, 让它落回下面的拍卖(自行找别的活干)
                    _DPTGT.pop(ui, None); continue
                sh = shed_near(u); ds = dist(u, sh)
                dp_claimed.add((tgt['kind'], tgt['tile']))
                xk = tasks_by_key.get((tgt['kind'], tgt['tile']))
                if xk is not None: xk['taken'] = True
                claimed.add(tgt['tile'])
                if ds == 0:
                    need_tasks = sorted([t2 for t2 in zone_tasks if t2['need'] == need], key=lambda t2: (-t2.get('cu', 0), -t2.get('pv', 0.0)))
                    k_ = min(len(need_tasks), pools[poolk])
                    pools[poolk] -= k_
                    ops[ui] = ['PICKUP', item, k_] if k_ > 0 else ['PASS']
                else:
                    m_ = _mv(u[0], u[1], sh[0], sh[1]); ops[ui] = [m_] if m_ else ['PASS']
            else:
                dp_claimed.add((tgt['kind'], tgt['tile']))
                xk = tasks_by_key.get((tgt['kind'], tgt['tile']))
                if xk is not None: xk['taken'] = True
                claimed.add(tgt['tile'])
                if u == tgt['tile']:
                    ops[ui] = tgt['act']; _LAST[ui] = (tgt['kind'], tgt['tile']); _DPTGT.pop(ui, None)
                else:
                    m_ = _mv(u[0], u[1], tgt['tile'][0], tgt['tile'][1]); ops[ui] = [m_] if m_ else tgt['act']
            free_units.discard(ui)
        if 'dpdiag' in _DBG:
            import sys as _sys
            print('[DPDIAG] d%d h%d dtasks=%d assign_z=%d free_after=%d/%d' % (day, hour, len(dtasks), sum(1 for v in assign.values() if v is not None), len(free_units), n_units), file=_sys.stderr)
        # 硬约束(item④): h>=20 时任何本小时还没动作的单位, 若能在 h23 前赶到未喂动物/未浇产出格, 强制去做(跨区兜底)
        if hour >= 20:
            for t_ in dtasks:
                key = (t_['kind'], t_['tile'])
                if key in dp_claimed or t_['kind'] not in ('FEED', 'WATER'): continue
                reach = [ui for ui in range(n_units) if ops[ui] is None and dist(units[ui], t_['tile']) <= 23 - hour]
                if not reach: continue
                ui = min(reach, key=lambda i_: dist(units[i_], t_['tile']))
                u = units[ui]; inv_ = inv_of[ui]
                if t_['need'] == 'WHEAT' and inv_.get('WHEAT', 0) <= 0:
                    if pools['WHEAT'] <= 0: continue
                    sh = shed_near(u); ds = dist(u, sh)
                    if ds == 0:
                        pools['WHEAT'] -= 1; ops[ui] = ['PICKUP', 'WHEAT', 1]
                    else:
                        m_ = _mv(u[0], u[1], sh[0], sh[1]); ops[ui] = [m_] if m_ else ['PASS']
                else:
                    if u == t_['tile']:
                        ops[ui] = t_['act']; _LAST[ui] = (t_['kind'], t_['tile'])
                    else:
                        m_ = _mv(u[0], u[1], t_['tile'][0], t_['tile'][1]); ops[ui] = [m_] if m_ else t_['act']
                dp_claimed.add(key)
                xk = tasks_by_key.get(key)
                if xk is not None: xk['taken'] = True
                claimed.add(t_['tile']); free_units.discard(ui)
        # h23 反馈: 未完成必做任务按类型/原因(no_stock/no_unit/unreachable)计数; 无肥缺口数存入 _DP_FB 供次日采购读取
        if hour == 23:
            left = [t_ for t_ in dtasks if (t_['kind'], t_['tile']) not in dp_claimed]
            reason_count = {}; fert_deficit = 0
            for t_ in left:
                if t_['need'] == 'WHEAT' and pools['WHEAT'] <= 0: reason = 'no_stock'
                elif t_['need'] == 'FERT' and pools['FERT'] <= 0: reason = 'no_stock'
                else:
                    reach = [ui for ui in range(n_units) if dist(units[ui], t_['tile']) <= 23 - hour]
                    reason = 'no_unit' if reach else 'unreachable'
                key2 = (t_['kind'], reason); reason_count[key2] = reason_count.get(key2, 0) + 1
                if t_['kind'] == 'FERTILIZE' and reason == 'no_stock': fert_deficit += 1
            _DP_FB['fert_ahead'] = fert_deficit
            if 'plan' in _DBG:
                import sys as _sys
                print('[DAYPLAN] d%d h23 unfinished: %s' % (day, ' '.join('%s/%s=%d' % (kk[0], kk[1], vv) for kk, vv in sorted(reason_count.items())) or 'none'), file=_sys.stderr)
    elif _P['dayplan_mode'] == 2:
        # ============================================================================
        # dayplan_mode=2(0904 v2, 见 intel_notes/dayplan_0904.md "v2" 一节): 必做单收窄为
        # 产出格 FERTILIZE→WATER(莓 age∈{9,11,13,15}/番茄 7-10/瓜产出窗且 yu<6) + 未喂 FEED 三种;
        # CARE/COLLECT_FERTILIZER/HARVEST/PLANT/DIG/DROP 完全不进必做单, 留在下面原拍卖(unit_options)里跟
        # 其它任务同台竞价——这是 v1 money -14.8% 的主因(见 v1 报告"已知局限"), v2 把必做单从 6 类砍到 3 类,
        # 就是为了不再挤占这些原本就在拍卖里表现良好的类别。不设分区锁定/不设跨小时目标锁定(_DPTGT 不用),
        # 每小时对 dtasks2 重新贪心配对一次: 最紧任务(deadline=h23 一律相同, 用 value 打破平局)优先, 给它挑
        # 能在 h23 前到达的最近空闲单位; 已背着所需物资的单位优先, 否则派工里含一段回仓取货腿。
        # h18 起份额闸放开(任意空闲单位都能被必做单拿走), h20 起 v1 同款硬约束(未喂/未浇, 不含施肥)兜底。
        def _dp_pv2(t_):
            if t_['kind'] == 'FEED': return _V['feed']
            return {'STRAWBERRY': p_straw, 'TOMATO': p_tomato, 'MELON': p_melon}.get(t_['tag'], 0.0)
        # 设计调整①(见 dayplan_0904.md v2 "尝试与舍弃"): 纯按 value 排会让 FEED(_V['feed']≈172)被瓜/莓等更贵的
        # WATER/FERTILIZE(pv 可达 250)挤到份额末尾, share<=0.5 时 unfed% 压不下去; 未喂动物有真实"次日逃跑"风险,
        # 视同比一般产出格更紧的 deadline(22<23), 让它在共享份额里优先于作物, 而不改变"最紧先做"这条排序规则本身
        for t_ in dtasks2: t_['pv'] = _dp_pv2(t_); t_['deadline'] = 22 if t_['kind'] == 'FEED' else 23
        if _DP2.get('day') != day: _DP2.clear(); _DP2['day'] = day; _DP2['seen'] = set()
        for t_ in dtasks2: _DP2['seen'].add((t_['kind'], t_['tile']))

        tasks_by_key2 = {(x_['kind'], x_['tile']): x_ for x_ in tasks if x_.get('tile') is not None}
        dp_claimed2 = set()
        _dp2_share = 1.0 if hour >= 18 else float(_P['dayplan_share'])   # item③: h18 起份额闸放开
        cap_units2 = int(_dp2_share * n_units)
        order2 = sorted(dtasks2, key=lambda t_: (t_['deadline'], -t_['pv']))   # 最紧(deadline 相同则按 value)先派
        used2 = 0
        for t_ in order2:
            if used2 >= cap_units2: break
            key = (t_['kind'], t_['tile'])
            if key in dp_claimed2: continue
            need = t_['need']; item = 'WHEAT' if need == 'WHEAT' else ('FERTILIZER' if need == 'FERT' else None)
            direct = []
            for ui in free_units:
                if item is not None and inv_of[ui].get(item, 0) <= 0: continue
                d_ = dist(units[ui], t_['tile'])
                if d_ + 1 <= 23 - hour: direct.append((d_, ui))
            chosen = None
            if direct:
                direct.sort(key=lambda z: z[0]); chosen = ('direct', direct[0][1])
            elif item is not None:
                pickup = []
                for ui in free_units:
                    u_ = units[ui]; sh_ = shed_near(u_)
                    d_ = dist(u_, sh_) + dist(sh_, t_['tile'])
                    if d_ + 1 <= 23 - hour: pickup.append((d_, ui))
                if pickup:
                    pickup.sort(key=lambda z: z[0]); chosen = ('pickup', pickup[0][1])
            if chosen is None: continue   # 没有单位够得着: 不占用, 交回拍卖(下面原样跑)
            via, ui = chosen; u = units[ui]
            if via == 'direct':
                if u == t_['tile']: ops[ui] = t_['act']; _LAST[ui] = (t_['kind'], t_['tile'])
                else:
                    m_ = _mv(u[0], u[1], t_['tile'][0], t_['tile'][1]); ops[ui] = [m_] if m_ else t_['act']
            else:
                sh_ = shed_near(u)
                if dist(u, sh_) == 0:
                    poolk = 'WHEAT' if need == 'WHEAT' else 'FERT'
                    if pools[poolk] <= 0: continue   # 真无库存: 放弃这一手, 单位留给拍卖
                    pools[poolk] -= 1; ops[ui] = ['PICKUP', item, 1]
                else:
                    m_ = _mv(u[0], u[1], sh_[0], sh_[1]); ops[ui] = [m_] if m_ else ['PASS']
            dp_claimed2.add(key)
            xk = tasks_by_key2.get(key)
            if xk is not None: xk['taken'] = True
            claimed.add(t_['tile']); free_units.discard(ui); used2 += 1
        # item③ 后半: h>=20 硬约束(与 v1 同款, 仅 FEED/WATER, 不含 FERTILIZE), 不受份额闸限制, 跨区兜底
        if hour >= 20:
            for t_ in dtasks2:
                key = (t_['kind'], t_['tile'])
                if key in dp_claimed2 or t_['kind'] not in ('FEED', 'WATER'): continue
                reach2 = [ui for ui in free_units if dist(units[ui], t_['tile']) <= 23 - hour]
                if not reach2: continue
                ui = min(reach2, key=lambda i_: dist(units[i_], t_['tile']))
                u = units[ui]; inv_ = inv_of[ui]
                if t_['need'] == 'WHEAT' and inv_.get('WHEAT', 0) <= 0:
                    if pools['WHEAT'] <= 0: continue
                    sh_ = shed_near(u); ds_ = dist(u, sh_)
                    if ds_ == 0: pools['WHEAT'] -= 1; ops[ui] = ['PICKUP', 'WHEAT', 1]
                    else:
                        m_ = _mv(u[0], u[1], sh_[0], sh_[1]); ops[ui] = [m_] if m_ else ['PASS']
                else:
                    if u == t_['tile']: ops[ui] = t_['act']; _LAST[ui] = (t_['kind'], t_['tile'])
                    else:
                        m_ = _mv(u[0], u[1], t_['tile'][0], t_['tile'][1]); ops[ui] = [m_] if m_ else t_['act']
                dp_claimed2.add(key)
                xk = tasks_by_key2.get(key)
                if xk is not None: xk['taken'] = True
                claimed.add(t_['tile']); free_units.discard(ui)
        # item⑤: h23 反馈(与 v1 同款 reason 分桶) + 当日必做任务 created/completed 计数行
        if hour == 23:
            left2 = [t_ for t_ in dtasks2 if (t_['kind'], t_['tile']) not in dp_claimed2]
            reason_count2 = {}; fert_deficit2 = 0
            for t_ in left2:
                if t_['need'] == 'WHEAT' and pools['WHEAT'] <= 0: reason2 = 'no_stock'
                elif t_['need'] == 'FERT' and pools['FERT'] <= 0: reason2 = 'no_stock'
                else:
                    reach2 = [ui for ui in range(n_units) if dist(units[ui], t_['tile']) <= 23 - hour]
                    reason2 = 'no_unit' if reach2 else 'unreachable'
                kk2 = (t_['kind'], reason2); reason_count2[kk2] = reason_count2.get(kk2, 0) + 1
                if t_['kind'] == 'FERTILIZE' and reason2 == 'no_stock': fert_deficit2 += 1
            _DP_FB['fert_ahead'] = fert_deficit2
            created2 = len(_DP2.get('seen', set())); completed2 = created2 - len(left2)
            if 'plan' in _DBG:
                import sys as _sys
                print('[DAYPLAN] d%d h23 unfinished: %s' % (day, ' '.join('%s/%s=%d' % (kk[0], kk[1], vv) for kk, vv in sorted(reason_count2.items())) or 'none'), file=_sys.stderr)
                print('[DAYPLAN2] d%d h23 mandatory: created=%d completed=%d by_reason(%s)' % (
                    day, created2, completed2, ' '.join('%s/%s=%d' % (kk[0], kk[1], vv) for kk, vv in sorted(reason_count2.items())) or 'none'), file=_sys.stderr)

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
            if _P['route_mode']:
                _cands = [(ti2, x2) for ti2, x2 in enumerate(tasks) if not x2.get('taken') and x2.get('tile') is not None and x2['val'] >= _P['route_minval'] and x2['tile'] != tile and dist(x2['tile'], tile) <= int(_P['route_r'])
                          and not (x2['need'] == 'WHEAT' and inv_of[ui].get('WHEAT', 0) <= 0) and not (x2['need'] == 'FERT' and inv_of[ui].get('FERTILIZER', 0) <= 0)]
                _q = [(x['kind'], tile)] if m else []; _cur = tile
                while _cands and len(_q) < int(_P['route_n']):
                    _j = min(range(len(_cands)), key=lambda i2: (dist(_cands[i2][1]['tile'], _cur), -_cands[i2][1]['val'])); ti2, x2 = _cands.pop(_j); _q.append((x2['kind'], x2['tile'])); _cur = x2['tile']
                _ROUTE[ui] = _q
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
    if _DBG and ('%d:%d' % (day, hour)) in _DBG:
        import sys as _sys
        print('--- DISPATCH d%d h%d units=%d tasks=%d ---' % (day, hour, n_units, len(tasks)), file=_sys.stderr)
        for ui in range(n_units):
            print('  u%-2d @%s -> %s last=%s' % (ui, units[ui], ops[ui], _LAST.get(ui)), file=_sys.stderr)
        _left = [x for x in tasks if not x.get('taken') and x['kind'] in ('CARE', 'COLLECT_FERTILIZER', 'FEED')]
        for x in _left[:12]:
            _d = min(abs(units[i][0] - x['tile'][0]) + abs(units[i][1] - x['tile'][1]) for i in range(n_units))
            print('  未接 %s @%s val=%.0f 最近单位距离 %d' % (x['kind'], x['tile'], x['val'], _d), file=_sys.stderr)
        print('  任务估值样本: ' + ' '.join('%s:%.0f' % (x['kind'][:5], x['val']) for x in tasks[:40]), file=_sys.stderr)

    # ---- 可选日志(DISPATCH_DEBUG 含 'plan' 时才跑, 纯打印不改行为): h0 一行 CTX+PLAN, h23 一行"未达标"对照 ----
    if 'plan' in _DBG and hour == 0:
        import sys as _sys
        print('[PLAN] d%d h0 phase=%s CTX shops(milk=%d yarn=%d egg=%d tomato=%d berry=%d) opp(cow=%d sheep=%d goose=%d straw=%d hands=%d money=%.0f) | PLAN capw=%s tot_now=%d hands_top=%d wheat_cap=%d straw_cap=%d melon_cap=%d cut(straw=%d melon=%d wheat=%d tomato=%d) tomato_active=%s fert_keep=%d feed_keep=%d sell_now=%s land=%s day29=%s' % (
            day, ctx['phase'],
            ctx['shop_counts']['milk'], ctx['shop_counts']['yarn'], ctx['shop_counts']['egg'], ctx['shop_counts']['tomato'], ctx['shop_counts']['berry'],
            ctx['opp']['cow'], ctx['opp']['sheep'], ctx['opp']['goose'], ctx['opp']['straw'], ctx['opp']['hands'], ctx['opp']['money'],
            PLAN['capw'], PLAN['tot_now'], PLAN['hands_top'], PLAN['wheat_cap'], PLAN['straw_cap'], PLAN['melon_cap'],
            PLAN['cut_straw'], PLAN['cut_melon'], PLAN['cut_wheat'], PLAN['cut_tomato'], PLAN['tomato_active'],
            PLAN['fert_keep'], PLAN['feed_keep'], PLAN['sell_now'], PLAN['land_target'], PLAN['day29']), file=_sys.stderr)
    if 'plan' in _DBG and hour == 23:
        import sys as _sys
        n_tomato_log = sum(1 for row in tiles for t in row if isinstance(t, dict) and t.get('kind') == 'PLANT' and t.get('crop') == 'TOMATO')
        print('[PLAN] d%d h23 land: free=%d R_m=%d room=%d seeds=%s weeds=%d' % (day, len([c for c in frees if c not in SHED]), _R_m, room, {k: v for k, v in seeds.items() if v}, len(weeds)), file=_sys.stderr)
        print('[PLAN] d%d h23 unmet: herd COW %d/%d SHEEP %d/%d GOOSE %d/%d | hands %d/%d | straw %d/%d wheat %d/%d melon %d/%d tomato_tiles=%d | fert shed %d vs keep %d' % (
            day, own['COW'], PLAN['capw']['COW'], own['SHEEP'], PLAN['capw']['SHEEP'], own['GOOSE'], PLAN['capw']['GOOSE'],
            hired, want, straw_have, PLAN['straw_cap'], n_wheat + seeds.get('WHEAT', 0), PLAN['wheat_cap'], mel_have, PLAN['melon_cap'],
            n_tomato_log, shed.get('FERTILIZER', 0), PLAN['fert_keep']), file=_sys.stderr)

    return {'farmer': ops[0], 'hands': ops[1:], 'market': market}
