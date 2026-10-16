p = '/home/mio/kaggriculture/tools/make_vN12a.py'
s = open(p, encoding='utf-8').read()
anchor = 'ast.parse(s)'
NL = chr(10)
old = "        _capw['SHEEP'] = min(_capw['SHEEP'], int(_P['herd_shop_base_sheep'] + _P['herd_shop_k'] * 2 * _n_yarn))"
new = NL.join([
 "        _capw['SHEEP'] = min(_capw['SHEEP'], int(_P['herd_shop_base_sheep'] + _P['herd_shop_k'] * 2 * _n_yarn))",
 "        # 看对手(USER 0903: 这是双方博弈): 对手农场可见 —— 它的牛羊在同一市场供奶毛, 扣掉 opp_herd_k × 对手数; 对手无鹅而城里有蛋店 → 上鹅(蛋 $50 硬地板)",
 "        if _P['opp_herd_k'] > 0:",
 "            _capw['COW'] = max(int(_P['opp_herd_floor']), int(round(_capw['COW'] - _P['opp_herd_k'] * opp_cnt['COW'])))",
 "            _capw['SHEEP'] = max(int(_P['opp_herd_floor']), int(round(_capw['SHEEP'] - _P['opp_herd_k'] * opp_cnt['SHEEP'])))",
 "        if _P['goose_shop_mode']:",
 "            _capw['GOOSE'] = max(_capw['GOOSE'], int(_P['goose_base'] + 2 * _n_egg - _P['opp_herd_k'] * opp_cnt['GOOSE']))",
])
# 莓规模让路: 对手莓格数超过 opp_straw_ref 时, 我方莓上限按 opp_straw_k 缩
old2 = "    straw_have = n_straw + seeds.get('STRAWBERRY', 0)"
new2 = NL.join([
 "    straw_have = n_straw + seeds.get('STRAWBERRY', 0)",
 "    _opp_straw = 0",
 "    if len(obs['farms']) > 1:",
 "        for row in obs['farms'][1 - p]['tiles']:",
 "            for t in row:",
 "                if isinstance(t, dict) and t.get('kind') == 'PLANT' and t.get('crop') == 'STRAWBERRY': _opp_straw += 1",
 "    _straw_cap_eff = max(int(_P['straw_cap_floor']), int(round(_P['straw_cap'] - _P['opp_straw_k'] * max(0, _opp_straw - _P['opp_straw_ref']))))",
])
old3 = "        tgt = _P['straw_s0'] + (_P['straw_cap'] - _P['straw_s0']) * min(1.0, (day - _P['straw_start']) / float(fd - _P['straw_start']))"
new3 = "        tgt = _P['straw_s0'] + (_straw_cap_eff - _P['straw_s0']) * min(1.0, (day - _P['straw_start']) / float(fd - _P['straw_start']))"
seg = NL.join([
 "# ===== 看对手: 畜群扣对手供给 / 鹅补空车道 / 莓让路(fix_reps27) =====",
 "OLD27 = [" + repr(old) + ", " + repr(old2) + ", " + repr(old3) + "]",
 "NEW27 = [" + repr(new) + ", " + repr(new2) + ", " + repr(new3) + "]",
 "for a_, b_ in zip(OLD27, NEW27):",
 "    assert s.count(a_) == 1, ('ANCHOR27', s.count(a_), a_[:80])",
 "    s = s.replace(a_, b_)",
 "P.update({'opp_herd_k': 0.0, 'opp_herd_floor': 3, 'goose_shop_mode': 0, 'goose_base': 1, 'opp_straw_k': 0.0, 'opp_straw_ref': 30, 'straw_cap_floor': 20})",
 "s = s.replace(m.group(0), '_P = ' + repr(P))",
 "",
])
i = s.index(anchor); s = s[:i] + seg + s[i:]
prev = "P.update({'melon_water_first': 0})" + NL + "s = s.replace(m.group(0), '_P = ' + repr(P))"
assert s.count(prev) == 1, s.count(prev)
s = s.replace(prev, "P.update({'melon_water_first': 0})")
open(p, 'w', encoding='utf-8').write(s); print('REPS27 added')
