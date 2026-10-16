# REPS44(改为对源文本的 OLD/NEW 替换段): route_mode 路线队列
p = '/home/mio/kaggriculture/tools/make_vN12a.py'; s = open(p, encoding='utf-8').read(); NL = chr(10)
a_old = "_LAST = {}"; a_new = "_LAST = {}" + NL + "_ROUTE = {}"
b_old = "            ops[ui] = [m] if m else x['act']" + NL + "            _LAST[ui] = (x['kind'], tile)"
b_new = NL.join([b_old,
                 "            if _P['route_mode']:",
                 "                _cands = [(ti2, x2) for ti2, x2 in enumerate(tasks) if not x2.get('taken') and x2.get('tile') is not None and x2['val'] >= _P['route_minval'] and x2['tile'] != tile and dist(x2['tile'], tile) <= int(_P['route_r'])",
                 "                          and not (x2['need'] == 'WHEAT' and inv_of[ui].get('WHEAT', 0) <= 0) and not (x2['need'] == 'FERT' and inv_of[ui].get('FERTILIZER', 0) <= 0)]",
                 "                _q = []; _cur = tile",
                 "                while _cands and len(_q) < int(_P['route_n']):",
                 "                    _j = min(range(len(_cands)), key=lambda i2: (dist(_cands[i2][1]['tile'], _cur), -_cands[i2][1]['val'])); ti2, x2 = _cands.pop(_j); _q.append((x2['kind'], x2['tile'])); _cur = x2['tile']",
                 "                _ROUTE[ui] = _q"])
c_old = "    for _round in range(n_units):" + NL + "        best = None"
c_new = NL.join(["    if _P['route_mode']:",
                 "        for ui in range(n_units):",
                 "            if ops[ui] is not None or not _ROUTE.get(ui): continue",
                 "            u = units[ui]; q = _ROUTE[ui]",
                 "            while q:",
                 "                kd, tl = q[0]",
                 "                ti2 = next((i2 for i2, x2 in enumerate(tasks) if x2['kind'] == kd and x2.get('tile') == tl and not x2.get('taken') and x2['val'] > 0",
                 "                            and not (x2['need'] == 'WHEAT' and inv_of[ui].get('WHEAT', 0) <= 0) and not (x2['need'] == 'FERT' and inv_of[ui].get('FERTILIZER', 0) <= 0)), None)",
                 "                if ti2 is None or dist(u, tl) > int(_P['route_r']) + 2: q.pop(0); continue",
                 "                x2 = tasks[ti2]; x2['taken'] = True; claimed.add(tl); m2 = _mv(u[0], u[1], tl[0], tl[1]); ops[ui] = [m2] if m2 else x2['act']; _LAST[ui] = (x2['kind'], tl); free_units.discard(ui)",
                 "                if not m2: q.pop(0)",
                 "                break",
                 c_old])
marker = "# @@KNOB_ASSERT@@"
seg = NL.join(["# ===== REPS44: route_mode 路线队列(对源文本替换) =====",
               "OLD44A = " + repr(a_old), "NEW44A = " + repr(a_new), "assert s.count(OLD44A) == 1, ('ANCHOR44A', s.count(OLD44A))", "s = s.replace(OLD44A, NEW44A)",
               "OLD44B = " + repr(b_old), "NEW44B = " + repr(b_new), "assert s.count(OLD44B) == 1, ('ANCHOR44B', s.count(OLD44B))", "s = s.replace(OLD44B, NEW44B)",
               "OLD44C = " + repr(c_old), "NEW44C = " + repr(c_new), "assert s.count(OLD44C) == 1, ('ANCHOR44C', s.count(OLD44C))", "s = s.replace(OLD44C, NEW44C)",
               "P.update({'route_mode': 0, 'route_r': 2, 'route_n': 3, 'route_minval': 30.0})", "s = s.replace(m.group(0), '_P = ' + repr(P))", ""])
prev = "P.update({'fert_chain': 0})" + NL + "s = s.replace(m.group(0), '_P = ' + repr(P))"
assert s.count(prev) == 1; s = s.replace(prev, "P.update({'fert_chain': 0})")
i = s.index(marker); s = s[:i] + seg + s[i:]
open(p, 'w', encoding='utf-8').write(s); print('REPS44 added (source-replace form)')
