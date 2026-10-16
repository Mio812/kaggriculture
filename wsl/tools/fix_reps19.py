p = '/home/mio/kaggriculture/tools/make_vN12a.py'
s = open(p, encoding='utf-8').read()
anchor = 'ast.parse(s)'
NL = chr(10)
old = "                    if crop == 'STRAWBERRY' and yu > 0:" + NL + "                        T('HARVEST', (x, y), ['HARVEST'], yu * p_straw * (_P['harv_full_k'] if yu >= 4 else _P['harv_part_k']))"
new = NL.join([
 "                    if crop == 'STRAWBERRY' and yu > 0:",
 "                        # 莓持有上限 4 [引擎 max_yield]: 今夜产出(age-9 偶数, 前 4 次)会把 yu+1/+2 截断 ⇒ 产出夜前满值收(可搜: straw_cap_harvest)",
 "                        _prod_tonight = (age >= 9 and (age - 9) % 2 == 0 and (age - 9) // 2 < 4)",
 "                        _cap_risk = _P['straw_cap_harvest'] and _prod_tonight and yu + (2 if fu >= day else 1) > 4",
 "                        T('HARVEST', (x, y), ['HARVEST'], yu * p_straw * (_P['harv_full_k'] if (yu >= 4 or _cap_risk) else _P['harv_part_k']))",
])
seg = NL.join([
 "# ===== 莓产出夜前满值收(fix_reps19) =====",
 "OLD19 = " + repr(old),
 "NEW19 = " + repr(new),
 "assert s.count(OLD19) == 1, ('ANCHOR19', s.count(OLD19))",
 "s = s.replace(OLD19, NEW19)",
 "P.update({'straw_cap_harvest': 0})",
 "s = s.replace(m.group(0), '_P = ' + repr(P))",
 "",
])
i = s.index(anchor); s = s[:i] + seg + s[i:]
prev = "P.update({'reach_gate': 0, 'wheat_water_k': 1.0})" + NL + "s = s.replace(m.group(0), '_P = ' + repr(P))"
assert s.count(prev) == 1, s.count(prev)
s = s.replace(prev, "P.update({'reach_gate': 0, 'wheat_water_k': 1.0})")
open(p, 'w', encoding='utf-8').write(s); print('REPS19 added')
