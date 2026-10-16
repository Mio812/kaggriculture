# -*- coding: utf-8 -*-
# 卫星农场修订②:每次评估都记 sat_log(校准用);VT7_SAT_FORCE="CROP@day" 强制承诺;投影加「未来店的期望排水」与可选「路线自身(及镜像对手)卖量」。
import ast, re
p = 'D:/kaggle/kaggriculture/dev_vT7.py'; s = open(p, encoding='utf-8').read()
old = "SAT_EFF = float(os.environ.get('VT7_SAT_EFF', '0.85'))            # 劳动实现率(块控制器漏收/漏浇折扣)\n"
new = ("SAT_EFF = float(os.environ.get('VT7_SAT_EFF', '0.85'))            # 劳动实现率(块控制器漏收/漏浇折扣)\n"
       "SAT_FORCE = os.environ.get('VT7_SAT_FORCE', '')                   # 校准用:\"STRAWBERRY@14\" 强制承诺\n"
       "SAT_ROUTE_SELLS = os.environ.get('VT7_SAT_ROUTE_SELLS', '1') == '1'   # 投影里计入路线自身(×2, 含镜像对手)的该作物卖量\n"
       "SAT_FUTURE_SHOPS = os.environ.get('VT7_SAT_FUTURE_SHOPS', '1') == '1' # 投影里计入未来开店的期望排水(均匀先验)\n")
assert old in s; s = s.replace(old, new)
# 投影:加路线卖量与未来店期望
old = ("        rate = sum(6 * _SAT_MULT.get(sh, 1) for sh in shops if crop in _SAT_SHOPS.get(sh, ())) + 1     # 件/天(已知店 + 中心)\n"
       "        I = float(inv.get(crop, 10000) or 10000); rev = 0.0; cur = I; last = day\n"
       "        for hd in sorted(harv):\n            cur -= rate * (hd - last); last = hd\n")
new = ("        rate = sum(6 * _SAT_MULT.get(sh, 1) for sh in shops if crop in _SAT_SHOPS.get(sh, ())) + 1     # 件/天(已知店 + 中心)\n"
       "        avg_new = 6.0 * sum(_SAT_MULT.get(sh, 1) for sh in _SAT_SHOPS if crop in _SAT_SHOPS[sh]) / 8.0   # 一家未来店对该作物的期望排水/天\n"
       "        route_sell = {}\n"
       "        if SAT_ROUTE_SELLS:\n            for t in range(day * 24, 719):\n                for m in (T[t].get('market') or []):\n"
       "                    if m and len(m) > 2 and m[0] == 'SELL' and m[1] == crop and int(m[2]) < 500: route_sell[t // 24] = route_sell.get(t // 24, 0) + int(m[2])\n"
       "        I = float(inv.get(crop, 10000) or 10000); rev = 0.0; cur = I; last = day\n"
       "        for hd in sorted(harv):\n"
       "            for dd in range(last, hd):\n"
       "                n_open = len(shops) + (max(0, dd // 3 - len(shops)) if SAT_FUTURE_SHOPS else 0)   # 到 dd 日已开店数(含未来店)\n"
       "                cur -= rate + (avg_new * max(0, n_open - len(shops)) if SAT_FUTURE_SHOPS else 0)\n"
       "                cur += 2 * route_sell.get(dd, 0)\n"
       "            last = hd\n")
assert old in s; s = s.replace(old, new)
# 每次评估记 log;强制承诺
old = ("        cands = _sat_eval(obs, day, T) if not own_block else []\n"
       "        if cands and cands[0][0] >= SAT_MIN_NET and money >= cands[0][3] + SAT_RESERVE:\n"
       "            net, crop, rev, cost, rate = cands[0]\n")
new = ("        cands = _sat_eval(obs, day, T) if not own_block else []\n"
       "        st.setdefault('sat_evals', {})[day] = [(round(c[0]), c[1], round(c[2]), round(c[3]), c[4]) for c in cands]\n"
       "        pick = None\n"
       "        if SAT_FORCE:\n"
       "            fc, fd = SAT_FORCE.split('@')\n"
       "            if int(fd) == day:\n"
       "                pick = next((c for c in cands if c[1] == fc), None)\n"
       "        elif cands and cands[0][0] >= SAT_MIN_NET and money >= cands[0][3] + SAT_RESERVE:\n"
       "            pick = cands[0]\n"
       "        if pick is not None:\n"
       "            net, crop, rev, cost, rate = pick\n")
assert old in s; s = s.replace(old, new)
old = "        elif day == max(SAT_STARTS):\n            st['sat'] = False\n"
new = "        elif day == max(SAT_STARTS) and not SAT_FORCE:\n            st['sat'] = False\n"
assert old in s; s = s.replace(old, new)
ast.parse(s); assert re.findall(r"^def (\w+)", s, re.M)[-1] == 'agent'
open(p, 'w', encoding='utf-8').write(s); print('satellite v2 patched')
q = 'D:/kaggle/kaggriculture/tools/pack_vt7.py'; t = open(q, encoding='utf-8').read()
old3 = "    elif ln.startswith(\"SAT_EFF = float(os.environ.get('VT7_SAT_EFF'\"):\n"
new3 = ("    elif ln.startswith(\"SAT_FORCE = os.environ.get('VT7_SAT_FORCE'\"):\n        out.append(\"SAT_FORCE = ''\")\n"
        "    elif ln.startswith(\"SAT_ROUTE_SELLS = os.environ.get('VT7_SAT_ROUTE_SELLS'\"):\n        out.append('SAT_ROUTE_SELLS = %s' % ('True' if flags.get('SAT_ROUTE_SELLS', '1') == '1' else 'False'))\n"
        "    elif ln.startswith(\"SAT_FUTURE_SHOPS = os.environ.get('VT7_SAT_FUTURE_SHOPS'\"):\n        out.append('SAT_FUTURE_SHOPS = %s' % ('True' if flags.get('SAT_FUTURE_SHOPS', '1') == '1' else 'False'))\n" + old3)
assert old3 in t; t = t.replace(old3, new3); ast.parse(t); open(q, 'w', encoding='utf-8').write(t); print('packer: SAT v2 flags')
