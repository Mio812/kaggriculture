p = '/home/mio/kaggriculture/tools/make_vN12a.py'
s = open(p, encoding='utf-8').read()
anchor = 'ast.parse(s)'
NL = chr(10)
old = "            _risk = (_load >= _P['drop_risk_frac'] * 100.0 and hour >= _P['drop_risk_h']) or hour >= _P['drop_eve_h']"
new = NL.join([
 "            # 傍晚放回按「最后出发时刻」个体化: 到仓 ds 步 + 1 步放, 必须在 h23 前完成; 够不着今天就不再奔仓(自审: h20 后走步 596/局, 夜丢 108 件 $9.5k/局)",
 "            _last_chance = (hour + ds + 1 >= 23 - _P['drop_eve_margin']) if _P['drop_eve_mode'] else (hour >= _P['drop_eve_h'])",
 "            _reachable = (hour + ds + 1 <= 23) if _P['drop_eve_mode'] else True",
 "            _risk = ((_load >= _P['drop_risk_frac'] * 100.0 and hour >= _P['drop_risk_h']) or _last_chance) and _reachable",
])
old2 = "            liq = max(_V['drop_k'] * (6.0 if (day >= 29 and hour >= 15) else 1.0), (min(1.0, n_car / float(_P['drop_full_n'])) if _risk else 0.0), 1.0 if hour >= _P['drop_eve_h'] else 0.0)"
new2 = "            liq = max(_V['drop_k'] * (6.0 if (day >= 29 and hour >= 15) else 1.0), (min(1.0, n_car / float(_P['drop_full_n'])) if _risk else 0.0), 1.0 if (_last_chance and _reachable) else 0.0)"
seg = NL.join([
 "# ===== 放回: 个体化最后出发时刻 + 够不着门(fix_reps24) =====",
 "OLD24 = [" + repr(old) + ", " + repr(old2) + "]",
 "NEW24 = [" + repr(new) + ", " + repr(new2) + "]",
 "for a_, b_ in zip(OLD24, NEW24):",
 "    assert s.count(a_) == 1, ('ANCHOR24', s.count(a_), a_[:80])",
 "    s = s.replace(a_, b_)",
 "P.update({'drop_eve_mode': 0, 'drop_eve_margin': 0})",
 "s = s.replace(m.group(0), '_P = ' + repr(P))",
 "",
])
i = s.index(anchor); s = s[:i] + seg + s[i:]
prev = "P.update({'fert_lookahead': 0})" + NL + "s = s.replace(m.group(0), '_P = ' + repr(P))"
assert s.count(prev) == 1, s.count(prev)
s = s.replace(prev, "P.update({'fert_lookahead': 0})")
open(p, 'w', encoding='utf-8').write(s); print('REPS24 added')
