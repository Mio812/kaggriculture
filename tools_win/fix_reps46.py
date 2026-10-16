# REPS46: zone_mode 分区作物承包 —— 每天 h0 把有作物任务(WATER/HARVEST/FERTILIZE)的格按蛇形行带切成 n_z 个连片区, 后 n_z 个单位各承包一区:
#   区内有 FERTILIZE 且手上无肥 → 先去仓取肥(区内需肥数); 否则做区内最近的作物任务; 区内无事 → 交回拍卖(动物/放回/种植不变)。默认 0 等价。
p = '/home/mio/kaggriculture/tools/make_vN12a.py'; s = open(p, encoding='utf-8').read(); NL = chr(10)
a_old = "_ROUTE = {}"; a_new = "_ROUTE = {}" + NL + "_ZONES = {}"
c_old = "    if _P['route_mode']:" + NL + "        for ui in range(n_units):" + NL + "            if ops[ui] is not None or not _ROUTE.get(ui): continue"
c_new = NL.join(["    if _P['zone_mode'] and n_units >= 3:",
                 "        _ck = ('WATER', 'HARVEST', 'FERTILIZE')",
                 "        if _ZONES.get('day') != day or hour == 0:",
                 "            _ct = sorted({x['tile'] for x in tasks if x.get('tile') is not None and x['kind'] in _ck}, key=lambda c: (c[1] // 2, c[0] if (c[1] // 2) % 2 == 0 else -c[0]))",
                 "            _nz = max(0, min(n_units - int(_P['zone_keep']), -(-len(_ct) // int(_P['zone_size']))))",
                 "            _per = -(-len(_ct) // _nz) if _nz else 0",
                 "            _ZONES.clear(); _ZONES['day'] = day; _ZONES['zones'] = [set(_ct[i_ * _per:(i_ + 1) * _per]) for i_ in range(_nz)]; _ZONES['units'] = list(range(n_units - _nz, n_units))",
                 "        for zi_, ui in enumerate(_ZONES.get('units', [])):",
                 "            if ui >= n_units or ops[ui] is not None or zi_ >= len(_ZONES['zones']): continue",
                 "            z_ = _ZONES['zones'][zi_]; u = units[ui]; inv_ = inv_of[ui]",
                 "            due_ = [x for x in tasks if not x.get('taken') and x['kind'] == 'FERTILIZE' and x['tile'] in z_ and x['val'] > 0]",
                 "            if due_ and inv_.get('FERTILIZER', 0) <= 0 and pools['FERT'] > 0 and hour <= int(_P['zone_fert_h']):",
                 "                sh = shed_near(u)",
                 "                if dist(u, sh) == 0: k_ = min(len(due_), pools['FERT'], int(_V['fert_take'])); pools['FERT'] -= k_; ops[ui] = ['PICKUP', 'FERTILIZER', k_]",
                 "                else: ops[ui] = [_mv(u[0], u[1], sh[0], sh[1])]",
                 "                free_units.discard(ui); _LAST[ui] = ('ZONE_FERT', sh); continue",
                 "            cand_ = [(ti_, x) for ti_, x in enumerate(tasks) if not x.get('taken') and x['kind'] in _ck and x['tile'] in z_ and x['val'] > 0 and not (x['need'] == 'FERT' and inv_.get('FERTILIZER', 0) <= 0)]",
                 "            if not cand_: continue",
                 "            ti_, x = min(cand_, key=lambda p_: (dist(u, p_[1]['tile']), -p_[1]['val'])); tl = x['tile']",
                 "            x['taken'] = True; claimed.add(tl); m_ = _mv(u[0], u[1], tl[0], tl[1]); ops[ui] = [m_] if m_ else x['act']; _LAST[ui] = (x['kind'], tl); free_units.discard(ui)",
                 c_old])
marker = "# @@KNOB_ASSERT@@"
seg = NL.join(["# ===== REPS46: zone_mode 分区作物承包(对源文本替换) =====",
               "OLD46A = " + repr(a_old), "NEW46A = " + repr(a_new), "assert s.count(OLD46A) == 1, ('ANCHOR46A', s.count(OLD46A))", "s = s.replace(OLD46A, NEW46A)",
               "OLD46C = " + repr(c_old), "NEW46C = " + repr(c_new), "assert s.count(OLD46C) == 1, ('ANCHOR46C', s.count(OLD46C))", "s = s.replace(OLD46C, NEW46C)",
               "P.update({'zone_mode': 0, 'zone_keep': 2, 'zone_size': 20, 'zone_fert_h': 18})", "s = s.replace(m.group(0), '_P = ' + repr(P))", ""])
prev = "P.update({'adj_k': 1.0})" + NL + "s = s.replace(m.group(0), '_P = ' + repr(P))"
assert s.count(prev) == 1; s = s.replace(prev, "P.update({'adj_k': 1.0})")
i = s.index(marker); s = s[:i] + seg + s[i:]
open(p, 'w', encoding='utf-8').write(s); print('REPS46 added')
