# REPS42: fert_keep_last 旋钮(肥料保留窗口末日, 原写死 26 ⇒ d27-29 的莓产出夜全部缺肥: 本地缺率 79%, 天梯 55%)
p = '/home/mio/kaggriculture/tools/make_vN12a.py'; s = open(p, encoding='utf-8').read(); NL = chr(10)
old = "    fert_keep = (len(crops_fert) + _tmrw_fert + _P['fert_res']) if 8 <= day <= 26 else 0"
new = "    fert_keep = (len(crops_fert) + _tmrw_fert + _P['fert_res']) if 8 <= day <= _P['fert_keep_last'] else 0"
ro, rn = repr(old)[1:-1], repr(new)[1:-1]; c = s.count(ro)
if c == 0: c = s.count(old); assert c == 1, ('anchor42', c); s = s.replace(old, new)
else: assert c == 1, ('anchor42r', c); s = s.replace(ro, rn)
marker = "# @@KNOB_ASSERT@@"
seg = NL.join(["# ===== REPS42: fert_keep_last =====", "P.update({'fert_keep_last': 26})", "s = s.replace(m.group(0), '_P = ' + repr(P))", ""])
prev = "P.update({'end_drop_mode': 0})" + NL + "s = s.replace(m.group(0), '_P = ' + repr(P))"
assert s.count(prev) == 1; s = s.replace(prev, "P.update({'end_drop_mode': 0})")
i = s.index(marker); s = s[:i] + seg + s[i:]
open(p, 'w', encoding='utf-8').write(s); print('REPS42 added')
