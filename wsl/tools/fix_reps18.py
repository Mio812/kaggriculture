p = '/home/mio/kaggriculture/tools/make_vN12a.py'
s = open(p, encoding='utf-8').read()
anchor = 'ast.parse(s)'
NL = chr(10)
old = "                    elif crop == 'MELON' and 5 <= age <= 9 and fu < day and yu < 6:"
new = "                    elif crop == 'MELON' and 5 <= age <= 9 and fu < day and yu < 6 and day >= _P['fert_melon_from'] and yu + (10 - age) < 6:   # 派工侧同样受日期门与「靠浇水到不了 6」约束(早期真账: d5-7 12 件 $95 的肥进了瓜)"
seg = NL.join([
 "# ===== 瓜施肥派工侧门(fix_reps18) =====",
 "OLD18 = " + repr(old),
 "NEW18 = " + repr(new),
 "assert s.count(OLD18) == 1, ('ANCHOR18', s.count(OLD18))",
 "s = s.replace(OLD18, NEW18)",
 "",
])
i = s.index(anchor); s = s[:i] + seg + s[i:]
open(p, 'w', encoding='utf-8').write(s); print('REPS18 added')
