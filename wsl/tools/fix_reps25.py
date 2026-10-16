p = '/home/mio/kaggriculture/tools/make_vN12a.py'
s = open(p, encoding='utf-8').read()
anchor = 'ast.parse(s)'
NL = chr(10)
old = "    tot_now = int(round(_P['herd_scale'] * _HERD_TOT[max(k for k in _HERD_TOT if k <= day)]))"
new = NL.join([
 "    # 店感知畜群上限(可搜, 默认关): 我方奶 22%/毛 26% 的件数卖在 $15 以下(边际≈0), 而每头畜吃麦+占劬力. 上限 = base + k × 已开该品店数(d3/6/9 抽店后才可见)",
 "    _capw = {'COW': int(_P['cap_cow']), 'SHEEP': int(_P['cap_sheep']), 'GOOSE': int(_P['cap_goose'])}",
 "    if _P['herd_shop_mode']:",
 "        _shops_now = list((obs.get('town', {}) or {}).get('unlocked_shops', []) or [])",
 "        _n_milk = sum(1 for s_ in _shops_now if s_ in ('PIZZA_SHOP', 'ICE_CREAM_SHOP', 'SMOOTHIE_SHOP')); _n_yarn = sum(1 for s_ in _shops_now if s_ == 'YARN_STORE'); _n_egg = sum(1 for s_ in _shops_now if s_ in ('BAKERY', 'BRUNCH_SPOT'))",
 "        _capw['COW'] = min(_capw['COW'], int(_P['herd_shop_base'] + _P['herd_shop_k'] * _n_milk))",
 "        _capw['SHEEP'] = min(_capw['SHEEP'], int(_P['herd_shop_base_sheep'] + _P['herd_shop_k'] * 2 * _n_yarn))",
 "    tot_now = int(round(_P['herd_scale'] * _HERD_TOT[max(k for k in _HERD_TOT if k <= day)]))",
])
old2 = "            for sp, cost in _order:" + NL + "                if slots <= 0: break" + NL + "                if own[sp] < int(_P['cap_' + sp.lower()]): Q.append((['BUY_ANIMAL', sp, 1], cost)); slots -= 1"
new2 = "            for sp, cost in _order:" + NL + "                if slots <= 0: break" + NL + "                if own[sp] < _capw[sp]: Q.append((['BUY_ANIMAL', sp, 1], cost)); slots -= 1"
old3 = "        for sp, cost in _order:" + NL + "            k = min(slots, max(0, int(_P['cap_' + sp.lower()]) - own[sp]))"
new3 = "        for sp, cost in _order:" + NL + "            k = min(slots, max(0, _capw[sp] - own[sp]))"
old4 = "            _order = sorted(_order, key=lambda sc: (own[sc[0]] / max(1.0, float(_P['cap_' + sc[0].lower()])) if _P['cap_' + sc[0].lower()] > 0 else 9.0))"
new4 = "            _order = sorted(_order, key=lambda sc: (own[sc[0]] / max(1.0, float(_capw[sc[0]])) if _capw[sc[0]] > 0 else 9.0))"
seg = NL.join([
 "# ===== 店感知畜群上限(fix_reps25) =====",
 "OLD25 = [" + repr(old) + ", " + repr(old2) + ", " + repr(old3) + ", " + repr(old4) + "]",
 "NEW25 = [" + repr(new) + ", " + repr(new2) + ", " + repr(new3) + ", " + repr(new4) + "]",
 "for a_, b_ in zip(OLD25, NEW25):",
 "    assert s.count(a_) == 1, ('ANCHOR25', s.count(a_), a_[:80])",
 "    s = s.replace(a_, b_)",
 "P.update({'herd_shop_mode': 0, 'herd_shop_base': 4, 'herd_shop_base_sheep': 2, 'herd_shop_k': 2.0})",
 "s = s.replace(m.group(0), '_P = ' + repr(P))",
 "",
])
i = s.index(anchor); s = s[:i] + seg + s[i:]
prev = "P.update({'drop_eve_mode': 0, 'drop_eve_margin': 0})" + NL + "s = s.replace(m.group(0), '_P = ' + repr(P))"
assert s.count(prev) == 1, s.count(prev)
s = s.replace(prev, "P.update({'drop_eve_mode': 0, 'drop_eve_margin': 0})")
open(p, 'w', encoding='utf-8').write(s); print('REPS25 added')
