# REPS41: end_drop_mode=2 → d29 硬派工: 背着可售货物且 hour+ds+1 >= end_drop_dl 的单位直接回仓 DROP(绕过拍卖; 拍卖里收割估值按全价, 但 d29 晚收的货永远卖不掉)
p = '/home/mio/kaggriculture/tools/make_vN12a.py'; s = open(p, encoding='utf-8').read(); NL = chr(10)
old = "    if _P['chain_first']:" + NL + "        _pri = {'FEED': 0, 'CARE': 1, 'COLLECT_FERTILIZER': 2, 'HARVEST': 3, 'FERTILIZE': 4, 'WATER': 5}"
new = NL.join(["    if _P['end_drop_mode'] == 2 and day >= 29:",
               "        for ui in range(n_units):",
               "            if ops[ui] is not None: continue",
               "            u = units[ui]; sh = shed_near(u); ds = dist(u, sh); cv, n_car = carried_value(inv_of[ui])",
               "            if cv > 0 and hour + ds + 1 >= int(_P['end_drop_dl']) - _P['drop_eve_margin']:",
               "                m_ = _mv(u[0], u[1], sh[0], sh[1]); ops[ui] = [m_] if m_ else ['DROP']; free_units.discard(ui); _LAST[ui] = ('END_DROP', sh)",
               old])
ro, rn = repr(old)[1:-1], repr(new)[1:-1]; assert s.count(ro) == 1, ('anchor41', s.count(ro)); s = s.replace(ro, rn)
open(p, 'w', encoding='utf-8').write(s); print('REPS41 added (no new knob; end_drop_mode gains value 2)')
