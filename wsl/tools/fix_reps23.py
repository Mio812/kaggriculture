p = '/home/mio/kaggriculture/tools/make_vN12a.py'
s = open(p, encoding='utf-8').read()
anchor = 'ast.parse(s)'
NL = chr(10)
old = "    fert_keep = (len(crops_fert) + _P['fert_res']) if 8 <= day <= 26 else 0"
new = NL.join([
 "    # 肥料留仓 = 今日待施 + 明日将到 age 9/13 的莓(fert_lookahead) + 常数; 产出夜分类(1560000 vs v48): 28 夜「浇了未施肥」且当日有肥, 施肥动作 17/52 晚了一天",
 "    _tmrw_fert = sum(1 for row in tiles for t in row if isinstance(t, dict) and t.get('kind') == 'PLANT' and t.get('crop') == 'STRAWBERRY' and (day + 1 - t.get('planted_day', day)) in (9, 13)) if _P['fert_lookahead'] else 0",
 "    fert_keep = (len(crops_fert) + _tmrw_fert + _P['fert_res']) if 8 <= day <= 26 else 0",
])
seg = NL.join([
 "# ===== 肥料留仓前瞻(fix_reps23) =====",
 "OLD23 = " + repr(old), "NEW23 = " + repr(new),
 "assert s.count(OLD23) == 1, ('ANCHOR23', s.count(OLD23))",
 "s = s.replace(OLD23, NEW23)",
 "P.update({'fert_lookahead': 0})",
 "s = s.replace(m.group(0), '_P = ' + repr(P))",
 "",
])
i = s.index(anchor); s = s[:i] + seg + s[i:]
prev = "P.update({'land_day3': 99, 'straw_fert_val_k': 1.0})" + NL + "s = s.replace(m.group(0), '_P = ' + repr(P))"
assert s.count(prev) == 1, s.count(prev)
s = s.replace(prev, "P.update({'land_day3': 99, 'straw_fert_val_k': 1.0})")
open(p, 'w', encoding='utf-8').write(s); print('REPS23 added')
