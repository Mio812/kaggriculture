# REPS52: 需求高的城延长莓季: 当 D_straw = 1+6×莓店数 >= straw_late_dem 时, plant_last_straw = plant_last_straw_hi, straw_cap = straw_cap_hi(叠加在 straw_cap_eff 上)。默认 straw_late_dem 99 = 关。
p = '/home/mio/kaggriculture/tools/make_vN12a.py'; s = open(p, encoding='utf-8').read(); NL = chr(10)
old = "    _straw_cap_eff = max(int(_P['straw_cap_floor']), int(round(_P['straw_cap'] - _P['opp_straw_k'] * max(0, _opp_straw - _P['opp_straw_ref']))))"
new = NL.join([old,
               "    _shp_hi = list((obs.get('town', {}) or {}).get('unlocked_shops', []) or [])",
               "    _Dst_hi = 1 + 6 * sum(1 for s_ in _shp_hi if s_ in ('BRUNCH_SPOT', 'ICE_CREAM_SHOP', 'SMOOTHIE_SHOP', 'FARMERS_MARKET'))",
               "    _pls_eff = int(_P['plant_last_straw_hi']) if _Dst_hi >= _P['straw_late_dem'] else int(_P['plant_last_straw'])",
               "    if _Dst_hi >= _P['straw_late_dem']: _straw_cap_eff = max(_straw_cap_eff, int(_P['straw_cap_hi']))"])
old2 = "             'ANIMAL_C': shed.get('GOOSE', 0), 'PLANT_STRAWBERRY': seeds.get('STRAWBERRY', 0) if day <= _P['plant_last_straw'] else 0,"
new2 = "             'ANIMAL_C': shed.get('GOOSE', 0), 'PLANT_STRAWBERRY': seeds.get('STRAWBERRY', 0) if day <= _pls_eff else 0,"
old3 = "    if _P['straw_start'] <= day <= _P['straw_end_day']:"
new3 = "    if _P['straw_start'] <= day <= max(_P['straw_end_day'], _pls_eff):"
marker = "# @@KNOB_ASSERT@@"
seg = NL.join(["# ===== REPS52: 需求高城延长莓季(对源文本替换) =====",
               "OLD52 = " + repr(old), "NEW52 = " + repr(new), "assert s.count(OLD52) == 1, ('ANCHOR52', s.count(OLD52))", "s = s.replace(OLD52, NEW52)",
               "OLD52B = " + repr(old2), "NEW52B = " + repr(new2), "assert s.count(OLD52B) == 1, ('ANCHOR52B', s.count(OLD52B))", "s = s.replace(OLD52B, NEW52B)",
               "OLD52C = " + repr(old3), "NEW52C = " + repr(new3), "assert s.count(OLD52C) == 1, ('ANCHOR52C', s.count(OLD52C))", "s = s.replace(OLD52C, NEW52C)",
               "P.update({'straw_late_dem': 99, 'plant_last_straw_hi': 17, 'straw_cap_hi': 40})", "s = s.replace(m.group(0), '_P = ' + repr(P))", ""])
prev = "P.update({'straw_demand_mode': 0, 'straw_demand_slack': 2.0, 'straw_yield_day': 0.5, 'straw_demand_oppk': 1.0})" + NL + "s = s.replace(m.group(0), '_P = ' + repr(P))"
assert s.count(prev) == 1; s = s.replace(prev, "P.update({'straw_demand_mode': 0, 'straw_demand_slack': 2.0, 'straw_yield_day': 0.5, 'straw_demand_oppk': 1.0})")
i = s.index(marker); s = s[:i] + seg + s[i:]
open(p, 'w', encoding='utf-8').write(s); print('REPS52 added')
