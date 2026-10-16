# -*- coding: utf-8 -*-
# 0914 卫星农场(项目层② VT7_SAT):把番茄块推广为「按店序与价格选作物、选开块日」的自研规划层。
#   决策点 d14/d16/d18 h0:对 番茄/草莓/萝卜 各自的日程模板, 用精确价格模型投影收入(库存缺口 + 已知店排水 + 我方逐件卖出的价格冲击), 减去成本
#   (地 4000 若未买 + 种子 + 每块日加雇 2 人的 fib 费 + 肥), 取净收益最大且 ≥ SAT_MIN_NET 的 (作物, 开块日) 承诺;承诺后由块控制器执行(与番茄块同一套两人控制器)。
#   模板(引擎规则直证):
#     番茄@s: 种 s(种+浇), 浇 s+2/s+4/s+6, 施肥+浇 s+7(盖 s+7..s+9 夜的 3 次结果), 收+浇 s+8/s+9/s+10, 终收 s+11 ⇒ 7 件/格
#     草莓@s(s≤16): 种 s, 浇 s+2/s+4/s+6/s+8, 施肥+浇 s+9(盖 s+9/s+11 夜), 收 s+10, 浇 s+11, 收+施肥 s+12(盖 s+13 夜), 浇 s+13, 收 s+14 ⇒ 6 件/格(s=14) / 4 件(s=16, 少一轮)
#     萝卜@s: 4 天一轮 [种+浇, 施肥, 浇, 浇] 收在下一轮首日(收+种+浇), 直到 d29 ⇒ 每轮 4 件/格
import ast, re
p = 'D:/kaggle/kaggriculture/dev_vT7.py'; s = open(p, encoding='utf-8').read()
marker = "# ⚠️ Kaggle 取文件里最后一个 callable 当 agent"
block = r'''
# ---------------- 项目层②:卫星农场(0914, 自研规划层 + 块控制器) ----------------
SAT = os.environ.get('VT7_SAT', '0') == '1'
SAT_MIN_NET = float(os.environ.get('VT7_SAT_MIN_NET', '2000')); SAT_RESERVE = float(os.environ.get('VT7_SAT_RESERVE', '6000'))
SAT_STARTS = [int(x) for x in os.environ.get('VT7_SAT_STARTS', '14,16,18').split(',')]
SAT_CROPS = os.environ.get('VT7_SAT_CROPS', 'TOMATO,STRAWBERRY,CARROT').split(',')
SAT_EFF = float(os.environ.get('VT7_SAT_EFF', '0.85'))            # 劳动实现率(块控制器漏收/漏浇折扣)
_SEED = {'WHEAT': 10, 'CARROT': 20, 'TOMATO': 50, 'STRAWBERRY': 100, 'MELON': 80}
_SAT_MARKET = {'CARROT': (35, 10000, 450, 'HINGE', 1.00, 'SQRT', 0.70), 'TOMATO': (60, 10000, 200, 'HINGE', 0.40, 'SQRT', 0.60),
               'STRAWBERRY': (120, 10000, 100, 'SQRT', 0.70, 'LINEAR', 1.60), 'WHEAT': (25, 10000, 400, 'SQRT', 0.80, 'LOG', 0.20),
               'MELON': (250, 10000, 300, 'LOG', 0.20, 'SQ', 3.60)}
_SAT_SHOPS = {'BAKERY': ('EGG', 'WHEAT'), 'BRUNCH_SPOT': ('EGG', 'WHEAT', 'STRAWBERRY'), 'FARMERS_MARKET': ('WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY'),
              'ICE_CREAM_SHOP': ('STRAWBERRY', 'MILK', 'WHEAT'), 'PET_CAFE': ('CARROT',), 'PIZZA_SHOP': ('MILK', 'TOMATO', 'WHEAT'),
              'SMOOTHIE_SHOP': ('STRAWBERRY', 'MILK'), 'YARN_STORE': ('WOOL',)}
_SAT_MULT = {'PET_CAFE': 2, 'YARN_STORE': 2}


def _sat_shape(f, x, T):
    import math
    if x < 0: x = 0.0
    if f == 'LINEAR': return x
    if f == 'SQ': return x * x
    if f == 'SQRT': return math.sqrt(x)
    if f == 'LOG': return math.log(1.0 + x)
    if f == 'HINGE':
        if T <= 0: return x
        u = x / T; e = max(0.0, u - 1.0); return u + 8.0 * e * e
    return x


def _sat_price(item, inv):
    b, I0, T, bf, bt, af, at = _SAT_MARKET[item]
    lo = bt * b / _sat_shape(bf, T, T); hi = at * b / _sat_shape(af, T, T)
    p = b + lo * _sat_shape(bf, float(I0 - inv), T) if inv < I0 else b - hi * _sat_shape(af, float(inv - I0), T)
    v = int(round(p)); return v if v >= 1 else 1


def _sat_template(crop, s):
    """返回 (日程 {day: kind}, 收获日 -> 每格件数, 施肥日数, 种子数)。kind ∈ plant/water/fert/harv/final/harv_plant。"""
    if crop == 'TOMATO':
        days = {s: 'plant', s + 2: 'water', s + 4: 'water', s + 6: 'water', s + 7: 'fert', s + 8: 'harv', s + 9: 'harv', s + 10: 'harv', s + 11: 'final'}
        harv = {s + 8: 2, s + 9: 2, s + 10: 2, s + 11: 1}
        return days, harv, 1, 10
    if crop == 'STRAWBERRY':
        if s <= 14:
            days = {s: 'plant', s + 2: 'water', s + 4: 'water', s + 6: 'water', s + 8: 'water', s + 9: 'fert', s + 10: 'harv', s + 11: 'water', s + 12: 'fert_harv', s + 13: 'water', s + 14: 'final'}
            harv = {s + 10: 2, s + 12: 2, s + 14: 2}; nf = 2
        else:
            days = {s: 'plant', s + 2: 'water', s + 4: 'water', s + 6: 'water', s + 8: 'water', s + 9: 'fert', s + 10: 'harv', s + 11: 'water', s + 12: 'final'}
            harv = {s + 10: 2, s + 12: 2}; nf = 1
        days = {d: k for d, k in days.items() if d <= 29}; harv = {d: u for d, u in harv.items() if d <= 29}
        return days, harv, nf, 10
    if crop == 'CARROT':
        days = {}; harv = {}; nf = 0; d = s
        while d <= 29:
            days[d] = 'harv_plant' if d > s else 'plant'
            if d + 1 <= 29: days[d + 1] = 'fert'; nf += 1
            if d + 2 <= 29: days[d + 2] = 'water'
            if d + 3 <= 29: days[d + 3] = 'water'
            if d + 4 <= 29: harv[d + 4] = 4
            elif d + 3 <= 29: days[d + 3] = 'water_harv'; harv[d + 3] = 4
            d += 4
        return days, harv, nf, 10 * (1 + (29 - s) // 4)
    return None


def _sat_eval(obs, day, T):
    """在 day h0 评估每个 (作物, 开块日=day):投影净收益;返回按净收益排序的列表。"""
    p = int(obs.get('player', 0)); farm = (obs.get('farms') or [{}])[p]
    shops = list(((obs.get('town') or {}).get('unlocked_shops')) or []); inv = (obs.get('market') or {}).get('inventory') or {}
    prices = (obs.get('market') or {}).get('prices') or {}
    land = 0 if 'SE' in (farm.get('unlocked_quadrants') or []) else 4000
    fert_px = float(prices.get('FERTILIZER', 90) or 90)
    out = []
    for crop in SAT_CROPS:
        tpl = _sat_template(crop, day)
        if not tpl: continue
        days, harv, nf, nseed = tpl
        if not harv: continue
        rate = sum(6 * _SAT_MULT.get(sh, 1) for sh in shops if crop in _SAT_SHOPS.get(sh, ())) + 1     # 件/天(已知店 + 中心)
        I = float(inv.get(crop, 10000) or 10000); rev = 0.0; cur = I; last = day
        for hd in sorted(harv):
            cur -= rate * (hd - last); last = hd
            units = int(round(harv[hd] * 10 * SAT_EFF))
            for j in range(units):
                rev += _sat_price(crop, cur); cur += 1
        hire_cost = 0.0
        for d in days:
            k = sum(1 for t in range(d * 24, d * 24 + 2) if t < len(T) for m in (T[t].get('market') or []) if m and m[0] == 'HIRE')
            a, b = 1, 1
            for _ in range(k): a, b = b, a + b
            hire_cost += a + b                                        # fib(k) + fib(k+1)
        cost = land + nseed * _SEED[crop] + hire_cost + nf * 10 * fert_px
        out.append((rev - cost, crop, rev, cost, rate))
    out.sort(reverse=True)
    return out


def _sat_unit_action(kind, pos, tiles, inv, seeds, day, ti_state, shed, crop):
    """一名卫星工的下一步动作(番茄块控制器的作物通用版)。"""
    row = ti_state['row']
    if kind in ('fert', 'fert_harv') and not ti_state['picked']:
        ti_state['picked'] = True
        if int(inv.get('FERTILIZER', 0) or 0) < 5 and int(shed.get('FERTILIZER', 0) or 0) > 0 and pos[0] in (4, 5) and pos[1] in (4, 5):
            return ['PICKUP', 'FERTILIZER', min(5, int(shed.get('FERTILIZER', 0) or 0))]
    while ti_state['ti'] < 5:
        tx, ty = row[ti_state['ti']]
        if pos[0] != tx: return ['EAST' if pos[0] < tx else 'WEST']
        if pos[1] != ty: return ['SOUTH' if pos[1] < ty else 'NORTH']
        t = tiles[ty][tx]; tile = t if isinstance(t, dict) else {'kind': ('EMPTY' if t is None else str(t))}
        is_plant = tile.get('kind') == 'PLANT' and tile.get('crop') == crop
        want_plant = kind in ('plant', 'harv_plant')
        if want_plant and tile.get('kind') == 'WEED': return ['DIG']
        if is_plant:
            fyd = {'TOMATO': 8, 'STRAWBERRY': 10, 'CARROT': 2}[crop]
            if kind in ('harv', 'fert_harv', 'final', 'harv_plant', 'water_harv') and int(tile.get('yield_units', 0) or 0) > 0 and day - int(tile.get('planted_day', day)) >= fyd:
                if kind == 'water_harv' and not tile.get('watered_today', False): return ['WATER']   # 先浇(窗内 +件)再收
                return ['HARVEST']
            if kind in ('fert', 'fert_harv') and int(inv.get('FERTILIZER', 0) or 0) > 0 and int(tile.get('fertilized_until_day', -1)) < day + 2: return ['FERTILIZE']
            if kind not in ('final', 'fert') and not tile.get('watered_today', False): return ['WATER']
            if kind == 'fert' and crop != 'CARROT' and not tile.get('watered_today', False): return ['WATER']
        elif want_plant and tile.get('kind') == 'EMPTY' and int(seeds.get(crop, 0) or 0) > 0:
            return ['PLANT', crop]
        ti_state['ti'] += 1
    tom = int(inv.get(crop, 0) or 0)
    if pos[0] != 5: return ['EAST' if pos[0] < 5 else 'WEST']
    if pos[1] != 5: return ['SOUTH' if pos[1] < 5 else 'NORTH']
    if tom > 0: return ['PLACE', crop, tom]
    return ['PASS']


def _satellite(obs, step, T, a, mkt):
    st = _state; day = step // 24; h = step % 24; p = int(obs.get('player', 0)); farm = (obs.get('farms') or [{}])[p]
    hands = [list(h2) for h2 in (a.get('hands') or [])]
    sat = st.get('sat')
    if sat is None and h == 0 and day in SAT_STARTS and not st.get('tom'):
        own_block = any(m and m[0] == 'BUY_LAND' for t in range(432, 434) for m in (T[t].get('market') or []))
        money = float(farm.get('money', 0) or 0)
        cands = _sat_eval(obs, day, T) if not own_block else []
        if cands and cands[0][0] >= SAT_MIN_NET and money >= cands[0][3] + SAT_RESERVE:
            net, crop, rev, cost, rate = cands[0]
            days, harv, nf, nseed = _sat_template(crop, day)
            st['sat'] = {'crop': crop, 'start': day, 'days': days, 'nseed': nseed, 'idx': None, 'day': -1, 'net': net,
                         'units': [{'row': TB_ROWS[0], 'ti': 0, 'picked': False}, {'row': TB_ROWS[1], 'ti': 0, 'picked': False}]}
            st['sat_log'] = cands
        elif day == max(SAT_STARTS):
            st['sat'] = False
    sat = st.get('sat')
    if not sat: return hands, mkt
    kind = sat['days'].get(day); crop = sat['crop']
    shed = (obs.get('private') or {}).get('shed') or {}
    if kind and h in (1, 2) and sat.get('day') != day:
        pre = [['HIRE'], ['HIRE']]
        if day == sat['start']:
            pre = ([['BUY_LAND']] if 'SE' not in (farm.get('unlocked_quadrants') or []) else []) + [['BUY_SEED', crop, sat['nseed']]] + pre
        if kind in ('fert', 'fert_harv'):
            shed_f = int(shed.get('FERTILIZER', 0) or 0)
            if shed_f < 10: pre = [['BUY_PRODUCT', 'FERTILIZER', 10 - shed_f]] + pre
        if len(mkt) + len(pre) <= 10 or h == 2:
            room = 10 - len(mkt)
            mkt = mkt + pre[-room:] if room > 0 else mkt
            sat['idx'] = _tb_route_hires(T, step); sat['day'] = day; sat['hire_h'] = h
            for u in sat['units']: u['ti'] = 0; u['picked'] = False
    if int(shed.get(crop, 0) or 0) > 0 and len(mkt) < 10 and not any(m and len(m) > 2 and m[0] == 'SELL' and m[1] == crop for m in mkt):
        mkt = [['SELL', crop, int(shed[crop])]] + mkt
    if kind and sat.get('day') == day and h > sat.get('hire_h', 1) and sat.get('idx') is not None:
        obs_hands = farm.get('hands') or []; k = sat['idx']
        if len(obs_hands) < k + 2: return hands, mkt[:10]
        invs = (obs.get('private') or {}).get('inventories') or []; seeds = (obs.get('private') or {}).get('seeds') or {}
        tiles = farm.get('tiles') or []
        acts = []
        for i in (0, 1):
            pos = list(obs_hands[k + i]); inv = invs[k + 1 + i] if k + 1 + i < len(invs) else {}
            acts.append(_sat_unit_action(kind, pos, tiles, inv or {}, seeds, day, sat['units'][i], shed, crop))
        while len(hands) < k: hands.append(['PASS'])
        hands = hands[:k] + acts + hands[k:]
    return hands, mkt[:10]


'''
assert marker in s; s = s.replace(marker, block + marker, 1)
# 钩子:SAT 优先于 TOMBLOCK;番茄整段变体切换在 sat 已承诺时不做
old = "    if TOMBLOCK and step >= 432:\n        try:\n            hands_out, mkt = _tomblock(obs, step, T, a, mkt)\n        except Exception:\n            hands_out = [list(h) for h in (a.get('hands') or [])]\n"
new = ("    if SAT and step >= 24 * min(SAT_STARTS):\n        try:\n            hands_out, mkt = _satellite(obs, step, T, a, mkt)\n        except Exception:\n            hands_out = [list(h) for h in (a.get('hands') or [])]\n"
       "    elif TOMBLOCK and step >= 432:\n        try:\n            hands_out, mkt = _tomblock(obs, step, T, a, mkt)\n        except Exception:\n            hands_out = [list(h) for h in (a.get('hands') or [])]\n")
assert old in s; s = s.replace(old, new)
old2 = "        cands = TOM.get(str(_state['route'])) or []\n        if cands and npf >= TOM_MIN_PF and money >= TOM_MIN_MONEY:\n"
new2 = "        cands = TOM.get(str(_state['route'])) or []\n        if cands and npf >= TOM_MIN_PF and money >= TOM_MIN_MONEY and not _state.get('sat'):\n"
assert old2 in s; s = s.replace(old2, new2)
ast.parse(s); assert re.findall(r"^def (\w+)", s, re.M)[-1] == 'agent'
open(p, 'w', encoding='utf-8').write(s); print('satellite layer added')
q = 'D:/kaggle/kaggriculture/tools/pack_vt7.py'; t = open(q, encoding='utf-8').read()
old3 = "    elif ln.startswith(\"ECO = os.environ.get('VT7_ECO'\"):\n"
new3 = ("    elif ln.startswith(\"SAT = os.environ.get('VT7_SAT'\"):\n        out.append('SAT = %s' % ('True' if flags.get('SAT', '0') == '1' else 'False'))\n"
        "    elif ln.startswith(\"SAT_MIN_NET = float(os.environ.get('VT7_SAT_MIN_NET'\"):\n        out.append('SAT_MIN_NET = %.1f; SAT_RESERVE = %.1f' % (float(flags.get('SAT_MIN_NET', '2000')), float(flags.get('SAT_RESERVE', '6000'))))\n"
        "    elif ln.startswith(\"SAT_STARTS = [int(x) for x in os.environ.get('VT7_SAT_STARTS'\"):\n        out.append('SAT_STARTS = [%s]' % flags.get('SAT_STARTS', '14,16,18'))\n"
        "    elif ln.startswith(\"SAT_CROPS = os.environ.get('VT7_SAT_CROPS'\"):\n        out.append('SAT_CROPS = %r' % flags.get('SAT_CROPS', 'TOMATO,STRAWBERRY,CARROT').split(','))\n"
        "    elif ln.startswith(\"SAT_EFF = float(os.environ.get('VT7_SAT_EFF'\"):\n        out.append('SAT_EFF = %.2f' % float(flags.get('SAT_EFF', '0.85')))\n" + old3)
assert old3 in t; t = t.replace(old3, new3); ast.parse(t); open(q, 'w', encoding='utf-8').write(t); print('packer: SAT flags')
