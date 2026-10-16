# -*- coding: utf-8 -*-
# 0914 番茄块修订③:我方雇佣单必须排在路线当步雇佣单【之后】(否则路线后雇的人出生格变了, 整天动作错位 ⇒ −20k);
#   h1 放不下(>10 单)就推迟到 h2;下标 = 路线到雇佣步为止的雇佣数;动作从雇佣步 +1 开始。
import ast, re
p = 'D:/kaggle/kaggriculture/dev_vT7.py'; s = open(p, encoding='utf-8').read()
old = "    d0 = (step // 24) * 24; n = 0\n    for t in range(d0, d0 + 1):                                       # 只数 h0(我方 h1 雇佣单排在路线 h1 单之前)\n"
new = "    d0 = (step // 24) * 24; n = 0\n    for t in range(d0, step + 1):                                     # 路线到本步(含)的雇佣数;我方单排在路线单之后\n"
assert old in s; s = s.replace(old, new)
old = ("    if h == 1 and kind:\n        pre = [['HIRE'], ['HIRE']]\n        if day == 18: pre = [['BUY_LAND'], ['BUY_SEED', 'TOMATO', 10]] + pre\n"
       "        if kind in ('fert', 'fert_harv'):\n            shed_f = int(shed.get('FERTILIZER', 0) or 0)\n"
       "            if shed_f < 10 and len(pre) + len(mkt) < 10: pre = pre + [['BUY_PRODUCT', 'FERTILIZER', 10 - shed_f]]\n"
       "        mkt = (pre + mkt)[:10]\n"
       "        tb['idx'] = _tb_route_hires(T, step); tb['day'] = day\n        for u in tb['units']: u['ti'] = 0; u['picked'] = False\n")
new = ("    if kind and h in (1, 2) and tb.get('day') != day:\n        pre = [['HIRE'], ['HIRE']]\n        if day == 18: pre = [['BUY_LAND'], ['BUY_SEED', 'TOMATO', 10]] + pre\n"
       "        if kind in ('fert', 'fert_harv'):\n            shed_f = int(shed.get('FERTILIZER', 0) or 0)\n"
       "            if shed_f < 10: pre = [['BUY_PRODUCT', 'FERTILIZER', 10 - shed_f]] + pre\n"
       "        if len(mkt) + len(pre) <= 10 or h == 2:                        # 放得下才在 h1 雇, 否则 h2(h2 仍放不下就截自己的采购单)\n"
       "            room = 10 - len(mkt)\n            mkt = mkt + pre[-room:] if room > 0 else mkt\n"
       "            tb['idx'] = _tb_route_hires(T, step); tb['day'] = day; tb['hire_h'] = h\n            for u in tb['units']: u['ti'] = 0; u['picked'] = False\n")
assert old in s; s = s.replace(old, new)
old = "    if kind and tb.get('day') == day and h >= 2 and tb.get('idx') is not None:\n"
new = "    if kind and tb.get('day') == day and h > tb.get('hire_h', 1) and tb.get('idx') is not None:\n"
assert old in s; s = s.replace(old, new)
ast.parse(s); assert re.findall(r"^def (\w+)", s, re.M)[-1] == 'agent'
open(p, 'w', encoding='utf-8').write(s); print('tomblock v3 patched')
