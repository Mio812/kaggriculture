# REPS43: fert_chain 旋钮(带肥单位站在今夜产出且未施肥的莓株上先施肥, 硬派工). 该行在生成器里出现 3 处(REPS41 文本 / OLD36 尾 / NEW36 尾), 三处同改保持锚点一致
p = '/home/mio/kaggriculture/tools/make_vN12a.py'; s = open(p, encoding='utf-8').read(); NL = chr(10)
old = "    if _P['end_drop_mode'] == 2 and day >= 29:"
new = NL.join(["    if _P['fert_chain']:",
               "        for ui in range(n_units):",
               "            if ops[ui] is not None or inv_of[ui].get('FERTILIZER', 0) <= 0: continue",
               "            u = units[ui]; t_ = tiles[u[1]][u[0]] if 0 <= u[1] < 10 and 0 <= u[0] < 10 else None",
               "            if isinstance(t_, dict) and t_.get('kind') == 'PLANT' and t_.get('crop') == 'STRAWBERRY' and t_.get('fertilized_until_day', -1) < day and ((day - t_.get('planted_day', day)) in (9, 11, 13, 15) or (_P['fert_chain'] >= 2 and (day - t_.get('planted_day', day)) in (8, 10, 12, 14))):",
               "                ti_ = next((i_ for i_, x_ in enumerate(tasks) if x_.get('tile') == u and x_['kind'] == 'FERTILIZE' and not x_.get('taken')), None)",
               "                if ti_ is not None: tasks[ti_]['taken'] = True",
               "                ops[ui] = ['FERTILIZE']; claimed.add(u); free_units.discard(ui); _LAST[ui] = ('FERT_CHAIN', u)",
               old])
ro, rn = repr(old)[1:-1], repr(new)[1:-1]; c = s.count(ro); assert c == 3, ('anchor43', c); s = s.replace(ro, rn)
marker = "# @@KNOB_ASSERT@@"
seg = NL.join(["# ===== REPS43: fert_chain =====", "P.update({'fert_chain': 0})", "s = s.replace(m.group(0), '_P = ' + repr(P))", ""])
prev = "P.update({'fert_keep_last': 26})" + NL + "s = s.replace(m.group(0), '_P = ' + repr(P))"
assert s.count(prev) == 1; s = s.replace(prev, "P.update({'fert_keep_last': 26})")
i = s.index(marker); s = s[:i] + seg + s[i:]
open(p, 'w', encoding='utf-8').write(s); print('REPS43 added')
