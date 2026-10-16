# REPS37: 晚期麦引擎旋钮 wheat_cap_late / wheat_late_from(默认等价: late_from 99)
p = '/home/mio/kaggriculture/tools/make_vN12a.py'
s = open(p, encoding='utf-8').read()
NL = chr(10)
old = "    _wcap = _P['wheat_cap_early'] if day < _P['land_day2'] else _P['wheat_cap']"
new = "    _wcap = _P['wheat_cap_early'] if day < _P['land_day2'] else (_P['wheat_cap_late'] if day >= _P['wheat_late_from'] else _P['wheat_cap'])"
ro, rn = repr(old)[1:-1], repr(new)[1:-1]
assert s.count(ro) == 1, ('anchor37', s.count(ro))
s = s.replace(ro, rn)
anchor = 'ast.parse(s)'
seg = NL.join(["# ===== REPS37: 晚期麦引擎(0903 天梯时段切分: d27-29 对手 25 麦格 vs 我 2) =====",
               "P.update({'wheat_cap_late': P.get('wheat_cap', 26), 'wheat_late_from': 99})",
               "s = s.replace(m.group(0), '_P = ' + repr(P))", ""])
i = s.index(anchor); s = s[:i] + seg + s[i:]
open(p, 'w', encoding='utf-8').write(s); print('REPS37 added')
