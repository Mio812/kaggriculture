# -*- coding: utf-8 -*-
# 0914:给 dev_vT7.py 加「项目层①:番茄块编译器」(自研在线控制器) + packer 旗。运行一次。
import ast, re
p = 'D:/kaggle/kaggriculture/dev_vT7.py'; s = open(p, encoding='utf-8').read()
marker = "# ⚠️ Kaggle 取文件里最后一个 callable 当 agent"
block = r'''
# ---------------- 项目层①:番茄块编译器(0914, 自研;机制学自 0912-13 版血统, 引擎规则直证) ----------------
#   条件(d18 h0):披萨/农贸店 ≥ TB_MIN_PF 且 钱 ≥ TB_MIN_MONEY 且 SE 象限未买 且 路线自身没有番茄块(未切番茄变体、432/433 步无 BUY_LAND)。
#   动作:433 步 BUY_LAND + BUY_SEED TOMATO 10 + 加雇 2 人;之后在 TB_DAYS 的 h1 加雇 2 人, 两人只干 SE 象限 y=5/6 两行各 5 格:
#   d18 种+浇, d20/22/24 浇(隔天保命), d25 施肥+浇, d26/27 收+浇, d28 施肥+收+浇, d29 收;日终自动入仓, 仓里有番茄就卖。
TOMBLOCK = os.environ.get('VT7_TOMBLOCK', '0') == '1'
TB_MIN_PF = int(os.environ.get('VT7_TB_MIN_PF', '3')); TB_MIN_MONEY = float(os.environ.get('VT7_TB_MIN_MONEY', '12000'))
TB_ROWS = ([(5, 5), (6, 5), (7, 5), (8, 5), (9, 5)], [(5, 6), (6, 6), (7, 6), (8, 6), (9, 6)])
TB_DAYS = {18: 'plant', 20: 'water', 22: 'water', 24: 'water', 25: 'fert', 26: 'harv', 27: 'harv', 28: 'fert_harv', 29: 'final'}


def _tb_route_hires(T, step):
    """路线自己在本日到本步(含)为止的 HIRE 数(决定我方两人的下标)。"""
    d0 = (step // 24) * 24; n = 0
    for t in range(d0, step + 1):
        if t < len(T):
            n += sum(1 for m in (T[t].get('market') or []) if m and m[0] == 'HIRE')
    return n


def _tb_unit_action(kind, pos, tiles, inv, seeds, day, ti_state, shed):
    """一名番茄工的下一步动作。ti_state: {'row', 'ti': 下一格序号, 'picked': 是否已取肥}。"""
    row = ti_state['row']
    if kind in ('fert', 'fert_harv') and not ti_state['picked']:
        ti_state['picked'] = True
        if int(inv.get('FERTILIZER', 0) or 0) < 5 and int(shed.get('FERTILIZER', 0) or 0) > 0 and pos[0] in (4, 5) and pos[1] in (4, 5):
            return ['PICKUP', 'FERTILIZER', min(5, int(shed.get('FERTILIZER', 0) or 0))]
    while ti_state['ti'] < 5:
        tx, ty = row[ti_state['ti']]
        if pos[0] != tx: return ['EAST' if pos[0] < tx else 'WEST']
        if pos[1] != ty: return ['SOUTH' if pos[1] < ty else 'NORTH']
        t = tiles[ty][tx]; tile = t if isinstance(t, dict) else {'kind': str(t)}
        is_plant = tile.get('kind') == 'PLANT' and tile.get('crop') == 'TOMATO'
        if kind == 'plant' and tile.get('kind') == 'EMPTY' and int(seeds.get('TOMATO', 0) or 0) > 0: return ['PLANT', 'TOMATO']
        if is_plant:
            if kind in ('fert', 'fert_harv') and int(inv.get('FERTILIZER', 0) or 0) > 0 and int(tile.get('fertilized_until_day', -1)) < day + 2: return ['FERTILIZE']
            if kind in ('harv', 'fert_harv', 'final') and int(tile.get('yield_units', 0) or 0) > 0 and day - int(tile.get('planted_day', day)) >= 8: return ['HARVEST']
            if kind != 'final' and not tile.get('watered_today', False): return ['WATER']
        ti_state['ti'] += 1
    return ['PASS']


def _tomblock(obs, step, T, a, mkt):
    """返回 (hands 列表, 市场单)。未激活时原样返回。"""
    st = _state; day = step // 24; p = int(obs.get('player', 0)); farm = (obs.get('farms') or [{}])[p]
    hands = [list(h) for h in (a.get('hands') or [])]
    if step == 432:
        shops = list(((obs.get('town') or {}).get('unlocked_shops')) or [])
        npf = sum(1 for s in shops if s in ('PIZZA_SHOP', 'FARMERS_MARKET'))
        own_block = any(m and m[0] == 'BUY_LAND' for t in (432, 433) for m in (T[t].get('market') or []))
        ok = (npf >= TB_MIN_PF and float(farm.get('money', 0) or 0) >= TB_MIN_MONEY and 'SE' not in (farm.get('unlocked_quadrants') or [])
              and not st.get('tom') and not own_block)
        st['tb'] = {'on': ok, 'idx': None, 'day': -1, 'units': [{'row': TB_ROWS[0], 'ti': 0, 'picked': False}, {'row': TB_ROWS[1], 'ti': 0, 'picked': False}]}
    tb = st.get('tb')
    if not tb or not tb.get('on'): return hands, mkt
    kind = TB_DAYS.get(day)
    h = step % 24
    if h == 1 and kind:
        if day == 18: mkt = mkt + [['BUY_LAND'], ['BUY_SEED', 'TOMATO', 10]]
        if kind in ('fert', 'fert_harv'):
            shed_f = int(((obs.get('private') or {}).get('shed') or {}).get('FERTILIZER', 0) or 0)
            if shed_f < 10: mkt = mkt + [['BUY_PRODUCT', 'FERTILIZER', 10 - shed_f]]
        mkt = mkt + [['HIRE'], ['HIRE']]
        tb['idx'] = _tb_route_hires(T, step); tb['day'] = day
        for u in tb['units']: u['ti'] = 0; u['picked'] = False
    shed = (obs.get('private') or {}).get('shed') or {}
    if int(shed.get('TOMATO', 0) or 0) > 0 and not any(m and len(m) > 2 and m[0] == 'SELL' and m[1] == 'TOMATO' for m in mkt):
        mkt = [['SELL', 'TOMATO', int(shed['TOMATO'])]] + mkt
    if kind and tb.get('day') == day and h >= 2 and tb.get('idx') is not None:
        obs_hands = farm.get('hands') or []; k = tb['idx']
        if len(obs_hands) < k + 2: return hands, mkt[:10]           # 雇佣没成功
        invs = (obs.get('private') or {}).get('inventories') or []; seeds = (obs.get('private') or {}).get('seeds') or {}
        tiles = farm.get('tiles') or []
        acts = []
        for i in (0, 1):
            pos = list(obs_hands[k + i]); inv = invs[k + 1 + i] if k + 1 + i < len(invs) else {}
            acts.append(_tb_unit_action(kind, pos, tiles, inv or {}, seeds, day, tb['units'][i], shed))
        while len(hands) < k: hands.append(['PASS'])
        hands = hands[:k] + acts + hands[k:]
    return hands, mkt[:10]


'''
assert marker in s; s = s.replace(marker, block + marker, 1)
old = "    T = ROUTES.get(_state['route'], ROUTES[0])\n    a = T[step] if 0 <= step < len(T) else PASS\n    mkt = [list(m) for m in (a.get('market') or [])]\n"
new = ("    T = ROUTES.get(_state['route'], ROUTES[0])\n    a = T[step] if 0 <= step < len(T) else PASS\n    mkt = [list(m) for m in (a.get('market') or [])]\n"
       "    hands_out = [list(h) for h in (a.get('hands') or [])]\n    if TOMBLOCK and step >= 432:\n        try:\n            hands_out, mkt = _tomblock(obs, step, T, a, mkt)\n"
       "        except Exception:\n            hands_out = [list(h) for h in (a.get('hands') or [])]\n")
assert old in s; s = s.replace(old, new)
old2 = "    return {'farmer': list(a.get('farmer') or ['PASS']), 'hands': [list(h) for h in (a.get('hands') or [])], 'market': mkt[:10]}\n"
new2 = "    return {'farmer': list(a.get('farmer') or ['PASS']), 'hands': hands_out, 'market': mkt[:10]}\n"
assert old2 in s; s = s.replace(old2, new2)
ast.parse(s); assert re.findall(r"^def (\w+)", s, re.M)[-1] == 'agent'
open(p, 'w', encoding='utf-8').write(s); print('TOMBLOCK layer added')
q = 'D:/kaggle/kaggriculture/tools/pack_vt7.py'; t = open(q, encoding='utf-8').read()
old3 = "    elif ln.startswith(\"DEAD_STOCK = os.environ.get('VT7_DEAD_STOCK'\"):\n"
new3 = ("    elif ln.startswith(\"TOMBLOCK = os.environ.get('VT7_TOMBLOCK'\"):\n        out.append('TOMBLOCK = %s' % ('True' if flags.get('TOMBLOCK', '0') == '1' else 'False'))\n"
        "    elif ln.startswith(\"TB_MIN_PF = int(os.environ.get('VT7_TB_MIN_PF'\"):\n        out.append('TB_MIN_PF = %d; TB_MIN_MONEY = %.1f' % (int(flags.get('TB_MIN_PF', '3')), float(flags.get('TB_MIN_MONEY', '12000'))))\n" + old3)
assert old3 in t; t = t.replace(old3, new3); ast.parse(t); open(q, 'w', encoding='utf-8').write(t); print('packer: TOMBLOCK flags')
