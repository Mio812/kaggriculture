p = '/home/mio/kaggriculture/tools/make_vN12a.py'
s = open(p, encoding='utf-8').read()
anchor = 'ast.parse(s)'
NL = chr(10)
# v48 式卖量搜索(按机制重实现, v23.simulator): 候选卖量 {0, q, q/4, q/2, 3q/4}; 目标 = 现在逐件成交收入 + 0.95 × 剩余 × H 步后价(店每 4 步吃 1(单品店 2), 中心每 12/24 步吃 1, 加投影供给); 仓压 ≥ cap 时全卖
old = "        if _sell_now:" + NL + "            for it in ('STRAWBERRY', 'MILK', 'WOOL', 'EGG', 'MELON'):" + NL + "                if not _hold(it): sell_all(it)"
new = NL.join([
 "        def _rollout_qty(it, have):",
 "            # 返回该小时该品应卖件数(v48 v23.simulator 机制): 逐件锁步收入 + 折扣×剩余×滚动后价",
 "            if have <= 0: return 0",
 "            if sum(shed.values()) >= _P['sell_hold_cap'] or hour >= 20 or day >= 28: return have",
 "            _shops_r = list((obs.get('town', {}) or {}).get('unlocked_shops', []) or [])",
 "            _SP = {'BAKERY': ('WHEAT', 'EGG'), 'BRUNCH_SPOT': ('EGG', 'STRAWBERRY'), 'FARMERS_MARKET': ('WHEAT', 'STRAWBERRY', 'MELON'), 'ICE_CREAM_SHOP': ('STRAWBERRY', 'MILK', 'WHEAT'), 'PET_CAFE': ('FERTILIZER',), 'PIZZA_SHOP': ('MILK', 'TOMATO', 'WHEAT'), 'SMOOTHIE_SHOP': ('STRAWBERRY', 'MILK'), 'YARN_STORE': ('WOOL',)}",
 "            tick = sum((2 if len(_SP.get(sh_, ())) == 1 else 1) for sh_ in _shops_r if it in _SP.get(sh_, ()))",
 "            inv0 = int(mkinv.get(it, 10000)); sup_turn = float(_SUP.get(it, 0.0)) / 24.0 if 'SUP' in dir() or True else 0.0",
 "            try: sup_turn = float(_SUP.get(it, 0.0)) / 24.0",
 "            except Exception: sup_turn = 0.0",
 "            step0 = day * 24 + hour; H = int(_P['sell_roll_h'])",
 "            best_q, best_obj = have, -1e18",
 "            for q in sorted({0, have, have // 4, have // 2, (3 * have) // 4}):",
 "                inv = inv0; rev = 0.0",
 "                for _ in range(q):",
 "                    pq = _price(it, inv); rev += pq",
 "                    if pq > 1: inv += 1",
 "                for off in range(H):",
 "                    fs = step0 + off; inv += int(round(sup_turn))",
 "                    if fs % 4 == 0: inv -= tick",
 "                    if fs % 24 == 0: inv -= 1",
 "                obj = rev + _P['sell_roll_disc'] * (have - q) * _price(it, max(0, inv))",
 "                if obj > best_obj + 1e-9: best_obj, best_q = obj, q",
 "            return best_q",
 "        if _sell_now:",
 "            for it in ('STRAWBERRY', 'MILK', 'WOOL', 'EGG', 'MELON'):",
 "                if _P['sell_roll_mode']:",
 "                    q_ = _rollout_qty(it, shed.get(it, 0))",
 "                    if q_ > 0: sell_all(it, shed.get(it, 0) - q_)",
 "                elif not _hold(it): sell_all(it)",
])
seg = NL.join([
 "# ===== v48 式卖量滚动搜索(fix_reps32) =====",
 "OLD32 = " + repr(old), "NEW32 = " + repr(new),
 "assert s.count(OLD32) == 1, ('ANCHOR32', s.count(OLD32))",
 "s = s.replace(OLD32, NEW32)",
 "P.update({'sell_roll_mode': 0, 'sell_roll_h': 24, 'sell_roll_disc': 0.95})",
 "s = s.replace(m.group(0), '_P = ' + repr(P))",
 "",
])
i = s.index(anchor); s = s[:i] + seg + s[i:]
prev = "P.update({'chain_first': 0})" + NL + "s = s.replace(m.group(0), '_P = ' + repr(P))"
assert s.count(prev) == 1, s.count(prev)
s = s.replace(prev, "P.update({'chain_first': 0})")
open(p, 'w', encoding='utf-8').write(s); print('REPS32 added')
