# REPS38: herd_shift 旋钮(畜群参照坡整体提前 N 天; 默认 0 等价) —— _HERD_TOT 是写死的 F1 中位表, 搜索只能用 herd_scale 缩放不能改时机
p = '/home/mio/kaggriculture/tools/make_vN12a.py'; s = open(p, encoding='utf-8').read(); NL = chr(10)
reps = [("_HERD_TOT[max(k for k in _HERD_TOT if k <= day)]", "_HERD_TOT[max(k for k in _HERD_TOT if k <= day + _P['herd_shift'])]"),
        ("_HERD_TOT[max(k for k in _HERD_TOT if k <= day + _P['reserve_days'])]", "_HERD_TOT[max(k for k in _HERD_TOT if k <= day + _P['reserve_days'] + _P['herd_shift'])]")]
for old, new in reps:
    ro, rn = repr(old)[1:-1], repr(new)[1:-1]
    c = s.count(ro); assert c >= 1, ('anchor38', old, c); s = s.replace(ro, rn); print('replaced', c, old[:40])
anchor = 'ast.parse(s)'
seg = NL.join(["# ===== REPS38: herd_shift(0903 时段切分: d9-14 kenjo 牛奶/羊毛领先 = 畜群更早) =====",
               "P.update({'herd_shift': 0})",
               "s = s.replace(m.group(0), '_P = ' + repr(P))", ""])
prev = "P.update({'wheat_cap_late': P.get('wheat_cap', 26), 'wheat_late_from': 99})" + NL + "s = s.replace(m.group(0), '_P = ' + repr(P))"
assert s.count(prev) == 1; s = s.replace(prev, "P.update({'wheat_cap_late': P.get('wheat_cap', 26), 'wheat_late_from': 99})")
i = s.index(anchor); s = s[:i] + seg + s[i:]
open(p, 'w', encoding='utf-8').write(s); print('REPS38 added')
