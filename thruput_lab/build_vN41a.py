# 从 vN22a.py 造 vN41a.py: 三处改动, 每处一个旋钮, 默认全 0 = 与 vN22a 逐字等价.
import hashlib, sys
SRC = '/home/mio/kaggriculture/dev/vN22a.py'
DST = '/home/mio/kaggriculture/dev/vN41a.py'
s = open(SRC, encoding='utf-8').read()
assert hashlib.md5(s.encode('utf-8')).hexdigest() == 'a7356c543a72b9022ef2365c84a598a3', 'vN22a md5 变了, 停'

def rep(old, new, why):
    global s
    assert s.count(old) == 1, '锚点不唯一/缺失: %s (count=%d)' % (why, s.count(old))
    s = s.replace(old, new)

# ---- ① 旋钮 ----
rep("'chain_lock': 0, 'chain_min': 0.0}",
    "'chain_lock': 0, 'chain_min': 0.0, "
    "'seed_room_mode': 0, 'dig_val_mode': 0, 'dig_val_k': 0.965, 'dig_val_cap_d': 5.0, "
    "'wheat_flow_buf': 4, 'wheat_flow_d': 2}", '_P 旋钮')

# ---- ② P1: 种子不跟空地抢预算 (seed_room_mode) ----
OLD_W = """    if 1 <= day <= _P['wheat_buy_last'] and n_wheat + seeds.get('WHEAT', 0) < _wcap + _ahead:
        k = min(int(_wcap) + _ahead - n_wheat - seeds.get('WHEAT', 0), room + _ahead)
        if k > 0: Q.append((['BUY_SEED', 'WHEAT', k], 10.0)); room -= k
"""
NEW_W = """    # P1 seed_room_mode: 种子是玩家级免费池(不占仓/无上限, MECHANICS ⑧) ⇒ 不该与空地抢同一个 room 预算.
    #   0 = 原样; 1 = 麦的 room 不再扣「已持种子数」; 2 = 再把买量从存量帽(wheat_cap)换成流量帽
    #   (未来 wheat_flow_d 天内会腾出的麦格数 + 缓冲), room 也把这些「就要腾出的格」算进去.
    _srm = int(_P['seed_room_mode'])
    _room_w = (room + sum(seeds.values())) if _srm >= 1 else room
    if _srm >= 2:
        _wflow = 0
        for _row in tiles:
            for _t in _row:
                if isinstance(_t, dict) and _t.get('kind') == 'PLANT' and _t.get('crop') == 'WHEAT':
                    _a = day - _t.get('planted_day', day)
                    if _a + int(_P['wheat_flow_d']) >= 5 or _t.get('yield_units', 0) >= _P['wheat_yu_cut']: _wflow += 1
        _wtgt = _wflow + int(_P['wheat_flow_buf'])
        if 1 <= day <= _P['wheat_buy_last'] and seeds.get('WHEAT', 0) < _wtgt:
            k = min(_wtgt - seeds.get('WHEAT', 0), _room_w + _wflow)
            if k > 0: Q.append((['BUY_SEED', 'WHEAT', k], 10.0)); room -= k
    elif 1 <= day <= _P['wheat_buy_last'] and n_wheat + seeds.get('WHEAT', 0) < _wcap + _ahead:
        k = min(int(_wcap) + _ahead - n_wheat - seeds.get('WHEAT', 0), _room_w + _ahead)
        if k > 0: Q.append((['BUY_SEED', 'WHEAT', k], 10.0)); room -= k
"""
rep(OLD_W, NEW_W, 'P1 麦种买入')

# ---- ③ P4: DIG 估值随「被挡住的地」定 (dig_val_mode) ----
OLD_D = """                elif k == 'WEED':
                    T('DIG', (x, y), ['DIG'], _V['dig'])
"""
NEW_D = """                elif k == 'WEED':
                    if _P['dig_val_mode']:
                        # P4: 杂草格 = 被占住的可耕地(WEED 不进 frees ⇒ 永久扣掉 room 与 crop_free).
                        # 估值 = 腾出后能种的最好作物每 tile-日产值 x 还能用几天:
                        # 麦 3.04 件 / 3.15 tile-日 = 0.965 件/tile-日; 天数以麦的种植截止日为界(过了腾出也没用).
                        _dg_rem = max(0, min(int(PLAN['cut_wheat']), 29) - day)
                        T('DIG', (x, y), ['DIG'], max(_V['dig'], _P['dig_val_k'] * p_wheat * min(_dg_rem, _P['dig_val_cap_d'])))
                    else:
                        T('DIG', (x, y), ['DIG'], _V['dig'])
"""
rep(OLD_D, NEW_D, 'P4 DIG 估值')

open(DST, 'w', encoding='utf-8').write(s)
print('写出 %s  (%d 行, md5 %s)' % (DST, s.count(chr(10)) + 1, hashlib.md5(s.encode('utf-8')).hexdigest()))
