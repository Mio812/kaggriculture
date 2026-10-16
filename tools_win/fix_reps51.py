# REPS51: straw_demand_mode: 莓上限按城镇需求与对手供给定: cap = min(原上限, D_straw*slack/yield_day - opp_straw_k*opp_straw), D_straw = 1 + 6*莓店数; 默认 0 等价
p = '/home/mio/kaggriculture/tools/make_vN12a.py'; s = open(p, encoding='utf-8').read(); NL = chr(10)
old = "    _straw_cap_eff = max(int(_P['straw_cap_floor']), int(round(_P['straw_cap'] - _P['opp_straw_k'] * max(0, _opp_straw - _P['opp_straw_ref']))))"
new = NL.join([old,
               "    if _P['straw_demand_mode']:",
               "        _shp_s = list((obs.get('town', {}) or {}).get('unlocked_shops', []) or [])",
               "        _Dst = 1 + 6 * sum(1 for s_ in _shp_s if s_ in ('BRUNCH_SPOT', 'ICE_CREAM_SHOP', 'SMOOTHIE_SHOP', 'FARMERS_MARKET'))",
               "        _dcap = int(_Dst * _P['straw_demand_slack'] / _P['straw_yield_day'] - _P['straw_demand_oppk'] * _opp_straw)",
               "        _straw_cap_eff = max(int(_P['straw_cap_floor']), min(_straw_cap_eff, _dcap))"])
marker = "# @@KNOB_ASSERT@@"
seg = NL.join(["# ===== REPS51: straw_demand_mode(对源文本替换) =====",
               "OLD51 = " + repr(old), "NEW51 = " + repr(new), "assert s.count(OLD51) == 1, ('ANCHOR51', s.count(OLD51))", "s = s.replace(OLD51, NEW51)",
               "P.update({'straw_demand_mode': 0, 'straw_demand_slack': 2.0, 'straw_yield_day': 0.5, 'straw_demand_oppk': 1.0})", "s = s.replace(m.group(0), '_P = ' + repr(P))", ""])
prev = "P.update({'straw_expire_k': 0.0})" + NL + "s = s.replace(m.group(0), '_P = ' + repr(P))"
assert s.count(prev) == 1; s = s.replace(prev, "P.update({'straw_expire_k': 0.0})")
i = s.index(marker); s = s[:i] + seg + s[i:]
open(p, 'w', encoding='utf-8').write(s); print('REPS51 added')
