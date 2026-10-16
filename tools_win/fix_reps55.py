# REPS55: 番茄执行修补(默认全关=等价): tomato_fert_plan(番茄龄7-10未肥计入买肥需求+明日龄7/10前瞻) · tomato_roll(买种窗 tomato_day..tomato_last 滚动补到 n) · tomato_wheat_cut(番茄店>=tomato_wheat_shops 时自 tomato_day-4 起削麦上限腾地)
p = '/home/mio/kaggriculture/tools/make_vN12a.py'; s = open(p, encoding='utf-8').read(); NL = chr(10)
R = []
R.append(("                        if crop == 'WHEAT' and 1 <= age <= 3 and fu < day and _P['wheat_fert_k'] > 0 and day >= _P['wheat_fert_from']: wheat_fert.append((x, y))",
          NL.join(["                        if crop == 'WHEAT' and 1 <= age <= 3 and fu < day and _P['wheat_fert_k'] > 0 and day >= _P['wheat_fert_from']: wheat_fert.append((x, y))",
                   "                        if crop == 'TOMATO' and _P['tomato_fert_plan'] and 7 <= age <= 10 and fu < day: crops_fert.append((x, y))"])))
R.append(("    _tmrw_fert = sum(1 for row in tiles for t in row if isinstance(t, dict) and t.get('kind') == 'PLANT' and t.get('crop') == 'STRAWBERRY' and (day + 1 - t.get('planted_day', day)) in (9, 13)) if _P['fert_lookahead'] else 0",
          "    _tmrw_fert = (sum(1 for row in tiles for t in row if isinstance(t, dict) and t.get('kind') == 'PLANT' and t.get('crop') == 'STRAWBERRY' and (day + 1 - t.get('planted_day', day)) in (9, 13)) if _P['fert_lookahead'] else 0) + (sum(1 for row in tiles for t in row if isinstance(t, dict) and t.get('kind') == 'PLANT' and t.get('crop') == 'TOMATO' and (day + 1 - t.get('planted_day', day)) in (7, 10)) if _P['tomato_fert_plan'] else 0)"))
R.append(("    if _P['tomato_mode'] and day == int(_P['tomato_day']):",
          "    if _P['tomato_mode'] and (day == int(_P['tomato_day']) or (_P['tomato_roll'] and int(_P['tomato_day']) <= day <= int(_P['tomato_last']))):"))
R.append(("            k = min(int(_P['tomato_n']), room)",
          "            k = min(int(_P['tomato_n']) - ((sum(1 for row in tiles for t in row if isinstance(t, dict) and t.get('kind') == 'PLANT' and t.get('crop') == 'TOMATO') + seeds.get('TOMATO', 0)) if _P['tomato_roll'] else 0), room)"))
R.append(("    _wcap = _P['wheat_cap_early'] if day < _P['land_day2'] else (_P['wheat_cap_late'] if day >= _P['wheat_late_from'] else _P['wheat_cap'])",
          "    _wcap = (_P['wheat_cap_early'] if day < _P['land_day2'] else (_P['wheat_cap_late'] if day >= _P['wheat_late_from'] else _P['wheat_cap'])) - (int(_P['tomato_wheat_cut']) if (_P['tomato_mode'] and int(_P['tomato_wheat_cut']) > 0 and day >= int(_P['tomato_day']) - 4 and sum(1 for s_ in ((obs.get('town', {}) or {}).get('unlocked_shops', []) or []) if s_ in ('PIZZA_SHOP', 'FARMERS_MARKET')) >= int(_P['tomato_wheat_shops'])) else 0)"))
marker = "# @@KNOB_ASSERT@@"
lines = ["# ===== REPS55: 番茄执行修补(对源文本替换, 默认关) ====="]
for i, (old, new) in enumerate(R):
    lines += ["OLD55_%d = %r" % (i, old), "NEW55_%d = %r" % (i, new), "assert s.count(OLD55_%d) == 1, ('ANCHOR55_%d', s.count(OLD55_%d))" % (i, i, i), "s = s.replace(OLD55_%d, NEW55_%d)" % (i, i)]
lines += ["P.update({'tomato_fert_plan': 0, 'tomato_roll': 0, 'tomato_wheat_cut': 0, 'tomato_wheat_shops': 2})", "s = s.replace(m.group(0), '_P = ' + repr(P))", ""]
prev = "P.update({'tomato_mode': 0, 'tomato_shops_min': 2, 'tomato_n': 8, 'tomato_day': 14, 'tomato_last': 18, 'plant_tomato_v': 300.0})" + NL + "s = s.replace(m.group(0), '_P = ' + repr(P))"
assert s.count(prev) == 1, ('prev54', s.count(prev)); s = s.replace(prev, "P.update({'tomato_mode': 0, 'tomato_shops_min': 2, 'tomato_n': 8, 'tomato_day': 14, 'tomato_last': 18, 'plant_tomato_v': 300.0})")
assert s.count(marker) == 1; i = s.index(marker); s = s[:i] + NL.join(lines) + NL + s[i:]
open(p, 'w', encoding='utf-8').write(s); print('REPS55 added (%d replacements)' % len(R))
