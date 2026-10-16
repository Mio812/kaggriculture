# REPS50: straw_expire_k: 莓株第 4 次产出后(龄 >= 16)当天到期消失, 手上存货必须当天收; 原估值 yu*p*(0.9|0.5) 无到期意识 ⇒ 每株 0.35-0.72 件烂在株上。默认 0 = 旧行为。
p = '/home/mio/kaggriculture/tools/make_vN12a.py'; s = open(p, encoding='utf-8').read(); NL = chr(10)
old = "                        T('HARVEST', (x, y), ['HARVEST'], yu * p_straw * (_P['harv_full_k'] if (yu >= 4 or _cap_risk) else _P['harv_part_k']))"
new = "                        T('HARVEST', (x, y), ['HARVEST'], yu * p_straw * (max(_P['harv_full_k'], _P['straw_expire_k']) if (yu >= 4 or _cap_risk or (_P['straw_expire_k'] > 0 and age >= 16)) else _P['harv_part_k']))"
marker = "# @@KNOB_ASSERT@@"
seg = NL.join(["# ===== REPS50: straw_expire_k 到期莓必收(对源文本替换) =====",
               "OLD50 = " + repr(old), "NEW50 = " + repr(new), "assert s.count(OLD50) == 1, ('ANCHOR50', s.count(OLD50))", "s = s.replace(OLD50, NEW50)",
               "P.update({'straw_expire_k': 0.0})", "s = s.replace(m.group(0), '_P = ' + repr(P))", ""])
prev = "P.update({'berry_keeper': 0, 'berry_keeper_unit': 0, 'berry_keeper_h': 20})" + NL + "s = s.replace(m.group(0), '_P = ' + repr(P))"
assert s.count(prev) == 1; s = s.replace(prev, "P.update({'berry_keeper': 0, 'berry_keeper_unit': 0, 'berry_keeper_h': 20})")
i = s.index(marker); s = s[:i] + seg + s[i:]
open(p, 'w', encoding='utf-8').write(s); print('REPS50 added')
