# REPS54: 番茄模块(视商店而定): tomato_mode=1 时, 若番茄店(PIZZA/FARMERS)数 >= tomato_shops_min, 在 tomato_day 买 tomato_n 粒种子并种下;
# 引擎: 番茄 ongoing, first 8, interval 1, 4 次产出(我们日计龄 7,8,9,10 的夜), 浇+肥 +2; 龄 >= 11 到期衰减成草。默认关(等价)。
p = '/home/mio/kaggriculture/tools/make_vN12a.py'; s = open(p, encoding='utf-8').read(); NL = chr(10)
R = []
# (a) 终局清仓 + (b) 每小时卖出 加 TOMATO
R.append(("        for it in ('MILK', 'WOOL', 'EGG', 'MELON', 'STRAWBERRY', 'FERTILIZER', 'WHEAT'): sell_all(it)",
          "        for it in ('MILK', 'WOOL', 'EGG', 'MELON', 'STRAWBERRY', 'TOMATO', 'CARROT', 'FERTILIZER', 'WHEAT'): sell_all(it)"))
R.append(("            for it in ('STRAWBERRY', 'MILK', 'WOOL', 'EGG', 'MELON'):",
          "            for it in ('STRAWBERRY', 'MILK', 'WOOL', 'EGG', 'MELON', 'TOMATO'):"))
# (c) 买种: 插在 mel_have 之前
R.append(("    mel_have = n_melon + seeds.get('MELON', 0)",
          NL.join(["    if _P['tomato_mode'] and day == int(_P['tomato_day']):",
                   "        _shp_t = list((obs.get('town', {}) or {}).get('unlocked_shops', []) or [])",
                   "        _nts = sum(1 for s_ in _shp_t if s_ in ('PIZZA_SHOP', 'FARMERS_MARKET'))",
                   "        if _nts >= int(_P['tomato_shops_min']):",
                   "            k = min(int(_P['tomato_n']), room)",
                   "            if k > 0: Q.append((['BUY_SEED', 'TOMATO', k], 50.0)); room -= k",
                   "    mel_have = n_melon + seeds.get('MELON', 0)"])))
# (d) 价格
R.append(("    p_straw, p_melon, p_wheat = px('STRAWBERRY', 120), px('MELON', 250), px('WHEAT', 25)",
          "    p_straw, p_melon, p_wheat = px('STRAWBERRY', 120), px('MELON', 250), px('WHEAT', 25); p_tomato = px('TOMATO', 60)"))
# (e) pv
R.append(("                    pv = {'STRAWBERRY': p_straw, 'MELON': p_melon, 'WHEAT': p_wheat}.get(crop, 20)",
          "                    pv = {'STRAWBERRY': p_straw, 'MELON': p_melon, 'WHEAT': p_wheat, 'TOMATO': p_tomato}.get(crop, 20)"))
# (f) 浇水估值: 番茄产出夜(龄 7-10)且已施肥 → p_tomato
R.append(("                        elif crop == 'MELON': wv = ((2.0 if fu >= day else 1.0) * p_melon if 6 <= age <= 12 and yu < 6 else 0.0) + _V['water'] * _P['water_idle_k']",
          NL.join(["                        elif crop == 'MELON': wv = ((2.0 if fu >= day else 1.0) * p_melon if 6 <= age <= 12 and yu < 6 else 0.0) + _V['water'] * _P['water_idle_k']",
                   "                        elif crop == 'TOMATO': wv = (p_tomato if (7 <= age <= 10 and fu >= day) else 0.0) + _V['water'] * _P['water_idle_k']"])))
# (g) 收割 + (h) 施肥: 插在瓜收割分支之前
R.append(("                    elif crop == 'MELON' and (age > _P['melon_harvest_age'] or (age == _P['melon_harvest_age'] and (not _P['melon_water_first'] or t.get('watered_today', False) or yu >= 6))):",
          NL.join(["                    elif crop == 'TOMATO' and yu > 0:",
                   "                        T('HARVEST', (x, y), ['HARVEST'], yu * p_tomato * (0.95 if (yu >= 3 or age >= 11) else 0.6))",
                   "                    elif crop == 'MELON' and (age > _P['melon_harvest_age'] or (age == _P['melon_harvest_age'] and (not _P['melon_water_first'] or t.get('watered_today', False) or yu >= 6))):"])))
R.append(("                    elif crop == 'MELON' and 5 <= age <= 9 and fu < day and yu < 6 and day >= _P['fert_melon_from'] and yu + (10 - age) < 6:",
          NL.join(["                    elif crop == 'TOMATO' and 7 <= age <= 10 and fu < day:",
                   "                        T('FERTILIZE', (x, y), ['FERTILIZE'], _V['fert_k'] * p_tomato * 2.0 - p_fert, need='FERT')",
                   "                    elif crop == 'MELON' and 5 <= age <= 9 and fu < day and yu < 6 and day >= _P['fert_melon_from'] and yu + (10 - age) < 6:"])))
# (i) pools
R.append(("'PLANT_WHEAT': seeds.get('WHEAT', 0) if day <= _P['plant_last_wheat'] else 0}",
          "'PLANT_WHEAT': seeds.get('WHEAT', 0) if day <= _P['plant_last_wheat'] else 0, 'PLANT_TOMATO': seeds.get('TOMATO', 0) if day <= int(_P['tomato_last']) else 0}"))
# (j) carried value
R.append(("        pv_ = {'MILK': p_prod['COW'], 'WOOL': p_prod['SHEEP'], 'EGG': p_prod['GOOSE'], 'STRAWBERRY': p_straw, 'MELON': p_melon}",
          "        pv_ = {'MILK': p_prod['COW'], 'WOOL': p_prod['SHEEP'], 'EGG': p_prod['GOOSE'], 'STRAWBERRY': p_straw, 'MELON': p_melon, 'TOMATO': p_tomato}"))
# (k) 种植选项
R.append(("        for crop, base in (('STRAWBERRY', _V['plant_straw']), ('MELON', _V['plant_melon']), ('WHEAT', _V['plant_wheat'])):",
          "        for crop, base in (('STRAWBERRY', _V['plant_straw']), ('MELON', _V['plant_melon']), ('WHEAT', _V['plant_wheat']), ('TOMATO', _P['plant_tomato_v'])):"))
marker = "# @@KNOB_ASSERT@@"
lines = ["# ===== REPS54: 番茄模块(对源文本替换, 默认关) ====="]
for i, (old, new) in enumerate(R):
    lines += ["OLD54_%d = %r" % (i, old), "NEW54_%d = %r" % (i, new), "assert s.count(OLD54_%d) == 1, ('ANCHOR54_%d', s.count(OLD54_%d))" % (i, i, i), "s = s.replace(OLD54_%d, NEW54_%d)" % (i, i)]
lines += ["P.update({'tomato_mode': 0, 'tomato_shops_min': 2, 'tomato_n': 8, 'tomato_day': 14, 'tomato_last': 18, 'plant_tomato_v': 300.0})", "s = s.replace(m.group(0), '_P = ' + repr(P))", ""]
prev = "P.update({'melon_wave3': 0, 'melon_wave3_day': 13})" + NL + "s = s.replace(m.group(0), '_P = ' + repr(P))"
assert s.count(prev) == 1; s = s.replace(prev, "P.update({'melon_wave3': 0, 'melon_wave3_day': 13})")
i = s.index(marker); s = s[:i] + NL.join(lines) + NL + s[i:]
open(p, 'w', encoding='utf-8').write(s); print('REPS54 added (%d replacements)' % len(R))
