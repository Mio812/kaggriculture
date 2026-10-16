p = '/home/mio/kaggriculture/tools/make_vN12a.py'
s = open(p, encoding='utf-8').read()
anchor = 'ast.parse(s)'
NL = chr(10)
old = "        if _P['opp_herd_k'] > 0:"
new = NL.join([
 "        if _P['herd_shop_mode'] == 2:",
 "            # 需求式(USER 0903: 价格是动态的): 城镇日消费 D = 1 + 6×店(单品店 12) [引擎]; 供给 = 我方 + 对手日产; 上限 = D×松弛/单畜日产 − opp_k×对手数",
 "            _D = {'MILK': 1 + 6 * _n_milk, 'WOOL': 1 + 12 * _n_yarn, 'EGG': 1 + 6 * _n_egg}",
 "            _yd = {'COW': 1.5, 'SHEEP': 4.0 / 3, 'GOOSE': 2.0}",
 "            _capw['COW'] = max(int(_P['opp_herd_floor']), min(int(_P['cap_cow']), int(_D['MILK'] * _P['herd_slack'] / _yd['COW'] - _P['opp_herd_k'] * opp_cnt['COW'])))",
 "            _capw['SHEEP'] = max(int(_P['opp_herd_floor']), min(int(_P['cap_sheep']), int(_D['WOOL'] * _P['herd_slack'] / _yd['SHEEP'] - _P['opp_herd_k'] * opp_cnt['SHEEP'])))",
 "        elif _P['opp_herd_k'] > 0:",
])
seg = NL.join([
 "# ===== 需求式畜群上限(fix_reps28) =====",
 "OLD28 = " + repr(old), "NEW28 = " + repr(new),
 "assert s.count(OLD28) == 1, ('ANCHOR28', s.count(OLD28))",
 "s = s.replace(OLD28, NEW28)",
 "P.update({'herd_slack': 1.5})",
 "s = s.replace(m.group(0), '_P = ' + repr(P))",
 "",
])
i = s.index(anchor); s = s[:i] + seg + s[i:]
prev = "P.update({'opp_herd_k': 0.0, 'opp_herd_floor': 3, 'goose_shop_mode': 0, 'goose_base': 1, 'opp_straw_k': 0.0, 'opp_straw_ref': 30, 'straw_cap_floor': 20})" + NL + "s = s.replace(m.group(0), '_P = ' + repr(P))"
assert s.count(prev) == 1, s.count(prev)
s = s.replace(prev, "P.update({'opp_herd_k': 0.0, 'opp_herd_floor': 3, 'goose_shop_mode': 0, 'goose_base': 1, 'opp_straw_k': 0.0, 'opp_straw_ref': 30, 'straw_cap_floor': 20})")
open(p, 'w', encoding='utf-8').write(s); print('REPS28 added')
