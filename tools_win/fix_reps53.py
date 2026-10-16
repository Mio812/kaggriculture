# REPS53: 第三波瓜(melon_wave3_day/melon_wave3): F1 家族只在 d0 种瓜, d12 后瓜价回升到 $99-118; 我方二波 d7 收 d17-19 已赚; 三波 d13-14 收 d23-25。默认 0 关。
p = '/home/mio/kaggriculture/tools/make_vN12a.py'; s = open(p, encoding='utf-8').read(); NL = chr(10)
old = "    if day == _P['melon_wave2_day'] and _P['melon_wave2'] > 0:"
new = NL.join(["    if _P['melon_wave3'] > 0 and day == _P['melon_wave3_day']:",
               "        k = min(int(_P['melon_wave3']), room)",
               "        if k > 0: Q.append((['BUY_SEED', 'MELON', k], 80.0)); room -= k",
               old])
old2 = "'PLANT_MELON': seeds.get('MELON', 0) if day <= _P['plant_last_melon'] else 0,"
new2 = "'PLANT_MELON': seeds.get('MELON', 0) if day <= max(_P['plant_last_melon'], _P['melon_wave3_day'] + 2) else 0,"
marker = "# @@KNOB_ASSERT@@"
seg = NL.join(["# ===== REPS53: 第三波瓜(对源文本替换) =====",
               "OLD53 = " + repr(old), "NEW53 = " + repr(new), "assert s.count(OLD53) == 1, ('ANCHOR53', s.count(OLD53))", "s = s.replace(OLD53, NEW53)",
               "OLD53B = " + repr(old2), "NEW53B = " + repr(new2), "assert s.count(OLD53B) == 1, ('ANCHOR53B', s.count(OLD53B))", "s = s.replace(OLD53B, NEW53B)",
               "P.update({'melon_wave3': 0, 'melon_wave3_day': 13})", "s = s.replace(m.group(0), '_P = ' + repr(P))", ""])
prev = "P.update({'straw_late_dem': 99, 'plant_last_straw_hi': 17, 'straw_cap_hi': 40})" + NL + "s = s.replace(m.group(0), '_P = ' + repr(P))"
assert s.count(prev) == 1; s = s.replace(prev, "P.update({'straw_late_dem': 99, 'plant_last_straw_hi': 17, 'straw_cap_hi': 40})")
i = s.index(marker); s = s[:i] + seg + s[i:]
open(p, 'w', encoding='utf-8').write(s); print('REPS53 added')
