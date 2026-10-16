# REPS48: water_anticipate: 产出夜浇水估值时, 若该株今天有待施肥任务(将被施肥), 视同已施肥(否则浇水值≈0 被跳过, 傍晚施了肥却没浇 ⇒ 白施)。默认 0 等价。
p = '/home/mio/kaggriculture/tools/make_vN12a.py'; s = open(p, encoding='utf-8').read(); NL = chr(10)
old = "                        elif crop == 'STRAWBERRY': wv = (p_straw if (age >= 9 and (age - 9) % 2 == 0 and fu >= day) else 0.0) + _V['water'] * _P['water_idle_k']   # 只有施肥产出夜浇水才 +1"
new = "                        elif crop == 'STRAWBERRY': wv = (p_straw if (age >= 9 and (age - 9) % 2 == 0 and (fu >= day or (_P['water_anticipate'] and (t.get('fertilized_until_day', -1) < day) and ((9 <= age <= 10 or 13 <= age <= 14) if _P['straw_fert_mode'] == 1 else 8 <= age <= 15) and (shed.get('FERTILIZER', 0) + sum(iv.get('FERTILIZER', 0) for iv in invs)) > 0))) else 0.0) + _V['water'] * _P['water_idle_k']   # 只有施肥产出夜浇水才 +1; water_anticipate: 今日待施肥且有肥 ⇒ 视同已施"
marker = "# @@KNOB_ASSERT@@"
seg = NL.join(["# ===== REPS48: water_anticipate(对源文本替换) =====",
               "OLD48 = " + repr(old), "NEW48 = " + repr(new), "assert s.count(OLD48) == 1, ('ANCHOR48', s.count(OLD48))", "s = s.replace(OLD48, NEW48)",
               "P.update({'water_anticipate': 0})", "s = s.replace(m.group(0), '_P = ' + repr(P))", ""])
prev = "P.update({'zone_mode': 0, 'zone_keep': 2, 'zone_size': 20, 'zone_fert_h': 18})" + NL + "s = s.replace(m.group(0), '_P = ' + repr(P))"
assert s.count(prev) == 1; s = s.replace(prev, "P.update({'zone_mode': 0, 'zone_keep': 2, 'zone_size': 20, 'zone_fert_h': 18})")
i = s.index(marker); s = s[:i] + seg + s[i:]
open(p, 'w', encoding='utf-8').write(s); print('REPS48 added')
