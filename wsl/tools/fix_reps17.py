p = '/home/mio/kaggriculture/tools/make_vN12a.py'
s = open(p, encoding='utf-8').read()
anchor = 'ast.parse(s)'
NL = chr(10)
old_task = "            d = dist(u, tile)" + NL + "            _same = bool(_LAST.get(ui) and _LAST[ui][1] == tile)"
new_task = "            d = dist(u, tile)" + NL + "            if _P['reach_gate'] and d > 23 - hour: continue   # 今天走不到(单位每天 h0 回仓位; 整局 647 步走到半路天黑)" + NL + "            _same = bool(_LAST.get(ui) and _LAST[ui][1] == tile)"
old_ww = "                        elif crop == 'WHEAT': wv = ((2.0 if fu >= day else 1.0) * p_wheat if 2 <= age <= 4 else 0.0) + _V['water'] * _P['water_idle_k']"
new_ww = "                        elif crop == 'WHEAT': wv = ((2.0 if fu >= day else 1.0) * p_wheat * _P['wheat_water_k'] if 2 <= age <= 4 else 0.0) + _V['water'] * _P['water_idle_k']   # 种下即 1 件, 窗内每浇 +1; 早一天凑够 3 件 = 早一天换轮 [探针 0903]"
seg = NL.join([
 "# ===== 够不着不派 + 麦窗浇水系数(探针: 麦种下即 yu=1, age3 收 3 件; 农夫每天 h0 回 (4,4)) =====",
 "OLD17 = [" + repr(old_task) + ", " + repr(old_ww) + "]",
 "NEW17 = [" + repr(new_task) + ", " + repr(new_ww) + "]",
 "for a_, b_ in zip(OLD17, NEW17):",
 "    assert s.count(a_) == 1, ('ANCHOR17', s.count(a_), a_[:80])",
 "    s = s.replace(a_, b_)",
 "P.update({'reach_gate': 0, 'wheat_water_k': 1.0})",
 "s = s.replace(m.group(0), '_P = ' + repr(P))",
 "",
])
i = s.index(anchor); s = s[:i] + seg + s[i:]
prev = "P.update({'ref_px_mode': 0, 'collect_perish_k': 0.0})" + NL + "s = s.replace(m.group(0), '_P = ' + repr(P))"
assert s.count(prev) == 1, s.count(prev)
s = s.replace(prev, "P.update({'ref_px_mode': 0, 'collect_perish_k': 0.0})")
open(p, 'w', encoding='utf-8').write(s); print('REPS17 added')
