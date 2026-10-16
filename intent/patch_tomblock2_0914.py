# -*- coding: utf-8 -*-
# 0914 番茄块修订②:h1 我方单先于路线 h1 雇佣(下标 = 路线 h0 雇佣数);市场单绝不超 10(超了就推迟我方卖单/肥采购);
#   收割日末回仓(5,5)并 PLACE(当日就能卖, d29 必须);日程:d25 施肥+浇, d26-28 收+浇, d29 收+回仓+放。
import ast, re
p = 'D:/kaggle/kaggriculture/dev_vT7.py'; s = open(p, encoding='utf-8').read()
# 1) 日程
old = "TB_DAYS = {18: 'plant', 20: 'water', 22: 'water', 24: 'water', 25: 'fert', 26: 'harv', 27: 'harv', 28: 'fert_harv', 29: 'final'}\n"
new = "TB_DAYS = {18: 'plant', 20: 'water', 22: 'water', 24: 'water', 25: 'fert', 26: 'harv', 27: 'harv', 28: 'harv', 29: 'final'}\n"
assert old in s; s = s.replace(old, new)
# 2) 下标 = 路线本日 h0 的雇佣数(我方 h1 单排在路线 h1 单之前)
old = "    d0 = (step // 24) * 24; n = 0\n    for t in range(d0, step + 1):\n"
new = "    d0 = (step // 24) * 24; n = 0\n    for t in range(d0, d0 + 1):                                       # 只数 h0(我方 h1 雇佣单排在路线 h1 单之前)\n"
assert old in s; s = s.replace(old, new)
# 3) 单位动作:行做完后回仓 (5,5);到仓且带番茄 ⇒ PLACE
old = "        ti_state['ti'] += 1\n    return ['PASS']\n"
new = ("        ti_state['ti'] += 1\n"
       "    # 行做完:回仓 (5,5)(shed-adjacent), 带番茄就 PLACE(当日可卖;d29 不放就没了)\n"
       "    tom = int(inv.get('TOMATO', 0) or 0)\n"
       "    if pos[0] != 5: return ['EAST' if pos[0] < 5 else 'WEST']\n"
       "    if pos[1] != 5: return ['SOUTH' if pos[1] < 5 else 'NORTH']\n"
       "    if tom > 0: return ['PLACE', 'TOMATO', tom]\n"
       "    return ['PASS']\n")
assert old in s; s = s.replace(old, new)
# 4) 市场单:h1 我方单放最前;总数不超 10;番茄卖单只在有空位时加
old = ("    if h == 1 and kind:\n        if day == 18: mkt = mkt + [['BUY_LAND'], ['BUY_SEED', 'TOMATO', 10]]\n"
       "        if kind in ('fert', 'fert_harv'):\n            shed_f = int(((obs.get('private') or {}).get('shed') or {}).get('FERTILIZER', 0) or 0)\n"
       "            if shed_f < 10: mkt = mkt + [['BUY_PRODUCT', 'FERTILIZER', 10 - shed_f]]\n        mkt = mkt + [['HIRE'], ['HIRE']]\n"
       "        tb['idx'] = _tb_route_hires(T, step); tb['day'] = day\n        for u in tb['units']: u['ti'] = 0; u['picked'] = False\n"
       "    shed = (obs.get('private') or {}).get('shed') or {}\n"
       "    if int(shed.get('TOMATO', 0) or 0) > 0 and not any(m and len(m) > 2 and m[0] == 'SELL' and m[1] == 'TOMATO' for m in mkt):\n"
       "        mkt = [['SELL', 'TOMATO', int(shed['TOMATO'])]] + mkt\n")
new = ("    shed = (obs.get('private') or {}).get('shed') or {}\n"
       "    if h == 1 and kind:\n        pre = [['HIRE'], ['HIRE']]\n        if day == 18: pre = [['BUY_LAND'], ['BUY_SEED', 'TOMATO', 10]] + pre\n"
       "        if kind in ('fert', 'fert_harv'):\n            shed_f = int(shed.get('FERTILIZER', 0) or 0)\n"
       "            if shed_f < 10 and len(pre) + len(mkt) < 10: pre = pre + [['BUY_PRODUCT', 'FERTILIZER', 10 - shed_f]]\n"
       "        mkt = (pre + mkt)[:10]\n"
       "        tb['idx'] = _tb_route_hires(T, step); tb['day'] = day\n        for u in tb['units']: u['ti'] = 0; u['picked'] = False\n"
       "    if int(shed.get('TOMATO', 0) or 0) > 0 and len(mkt) < 10 and not any(m and len(m) > 2 and m[0] == 'SELL' and m[1] == 'TOMATO' for m in mkt):\n"
       "        mkt = [['SELL', 'TOMATO', int(shed['TOMATO'])]] + mkt\n")
assert old in s; s = s.replace(old, new)
ast.parse(s); assert re.findall(r"^def (\w+)", s, re.M)[-1] == 'agent'
open(p, 'w', encoding='utf-8').write(s); print('tomblock v2 patched')
