# REPS45: adj_k 邻格任务加权(距离 1 的任务 ×adj_k): 让单位顺着相邻格连做(扫行浇水), 减少跨田跳跃; 默认 1.0 等价
p = '/home/mio/kaggriculture/tools/make_vN12a.py'; s = open(p, encoding='utf-8').read(); NL = chr(10)
old = "            opts.append(((x['val'] + bonus) * (_P['stick_mult'] if _same else 1.0) * _zf(ui, tile) / (1.0 + cwk * d), d, ('task', ti, tile)))"
new = "            opts.append(((x['val'] + bonus) * (_P['stick_mult'] if _same else 1.0) * (_P['adj_k'] if d == 1 else 1.0) * _zf(ui, tile) / (1.0 + cwk * d), d, ('task', ti, tile)))"
marker = "# @@KNOB_ASSERT@@"
seg = NL.join(["# ===== REPS45: adj_k 邻格加权(对源文本替换) =====",
               "OLD45 = " + repr(old), "NEW45 = " + repr(new), "assert s.count(OLD45) == 1, ('ANCHOR45', s.count(OLD45))", "s = s.replace(OLD45, NEW45)",
               "P.update({'adj_k': 1.0})", "s = s.replace(m.group(0), '_P = ' + repr(P))", ""])
prev = "P.update({'route_mode': 0, 'route_r': 2, 'route_n': 3, 'route_minval': 30.0})" + NL + "s = s.replace(m.group(0), '_P = ' + repr(P))"
assert s.count(prev) == 1; s = s.replace(prev, "P.update({'route_mode': 0, 'route_r': 2, 'route_n': 3, 'route_minval': 30.0})")
i = s.index(marker); s = s[:i] + seg + s[i:]
open(p, 'w', encoding='utf-8').write(s); print('REPS45 added')
