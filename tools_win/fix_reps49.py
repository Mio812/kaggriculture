# REPS49: berry_keeper 硬派工: 每天 h0 起, 指定单位(默认 0=农场主, 每晨在仓边)承包「今夜产出且未施肥/未浇」的莓株: 先取肥(数量=需肥株数), 再最近邻扫施肥+浇水; 做完释放给拍卖。默认 0 等价。
p = '/home/mio/kaggriculture/tools/make_vN12a.py'; s = open(p, encoding='utf-8').read(); NL = chr(10)
a_old = "_ZONES = {}"; a_new = "_ZONES = {}" + NL + "_KEEP = {}"
c_old = "    if _P['zone_mode'] and n_units >= 3:"
c_new = NL.join(["    if _P['berry_keeper'] and n_units >= 2 and day >= 8:",
                 "        _ku = int(_P['berry_keeper_unit'])",
                 "        if _ku < n_units and ops[_ku] is None:",
                 "            if _KEEP.get('day') != day: _KEEP.clear(); _KEEP['day'] = day; _KEEP['picked'] = 0",
                 "            _due = []",
                 "            for _y in range(10):",
                 "                for _x in range(10):",
                 "                    _t = tiles[_y][_x]",
                 "                    if isinstance(_t, dict) and _t.get('kind') == 'PLANT' and _t.get('crop') == 'STRAWBERRY' and (day - _t.get('planted_day', day)) in (9, 11, 13, 15):",
                 "                        _nf = _t.get('fertilized_until_day', -1) < day; _nw = not _t.get('watered_today', False)",
                 "                        if (_nf or _nw) and (_x, _y) not in claimed: _due.append(((_x, _y), _nf, _nw))",
                 "            if _due and hour <= int(_P['berry_keeper_h']):",
                 "                u = units[_ku]; inv_ = inv_of[_ku]; _need_f = sum(1 for _c, _nf, _nw in _due if _nf)",
                 "                sh = shed_near(u)",
                 "                if _need_f > inv_.get('FERTILIZER', 0) and pools['FERT'] > 0 and not _KEEP['picked']:",
                 "                    if dist(u, sh) == 0: k_ = min(_need_f - inv_.get('FERTILIZER', 0), pools['FERT'], int(_V['fert_take'])); pools['FERT'] -= k_; ops[_ku] = ['PICKUP', 'FERTILIZER', k_]; _KEEP['picked'] = 1",
                 "                    else: ops[_ku] = [_mv(u[0], u[1], sh[0], sh[1])]",
                 "                    free_units.discard(_ku); _LAST[_ku] = ('KEEP_FETCH', sh)",
                 "                else:",
                 "                    _cands = [(_c, _nf, _nw) for _c, _nf, _nw in _due if (_nf and inv_.get('FERTILIZER', 0) > 0) or _nw]",
                 "                    if _cands:",
                 "                        _c, _nf, _nw = min(_cands, key=lambda z: dist(u, z[0]))",
                 "                        if u == _c:",
                 "                            _act = ['FERTILIZE'] if (_nf and inv_.get('FERTILIZER', 0) > 0) else ['WATER']",
                 "                            for x_ in tasks:",
                 "                                if x_.get('tile') == _c and x_['kind'] == _act[0]: x_['taken'] = True",
                 "                            ops[_ku] = _act; claimed.add(_c)",
                 "                        else: ops[_ku] = [_mv(u[0], u[1], _c[0], _c[1])]",
                 "                        free_units.discard(_ku); _LAST[_ku] = ('KEEP', _c)",
                 c_old])
marker = "# @@KNOB_ASSERT@@"
seg = NL.join(["# ===== REPS49: berry_keeper(对源文本替换) =====",
               "OLD49A = " + repr(a_old), "NEW49A = " + repr(a_new), "assert s.count(OLD49A) == 1, ('ANCHOR49A', s.count(OLD49A))", "s = s.replace(OLD49A, NEW49A)",
               "OLD49C = " + repr(c_old), "NEW49C = " + repr(c_new), "assert s.count(OLD49C) == 1, ('ANCHOR49C', s.count(OLD49C))", "s = s.replace(OLD49C, NEW49C)",
               "P.update({'berry_keeper': 0, 'berry_keeper_unit': 0, 'berry_keeper_h': 20})", "s = s.replace(m.group(0), '_P = ' + repr(P))", ""])
prev = "P.update({'water_anticipate': 0})" + NL + "s = s.replace(m.group(0), '_P = ' + repr(P))"
assert s.count(prev) == 1; s = s.replace(prev, "P.update({'water_anticipate': 0})")
i = s.index(marker); s = s[:i] + seg + s[i:]
open(p, 'w', encoding='utf-8').write(s); print('REPS49 added')
