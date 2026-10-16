p = '/home/mio/kaggriculture/tools/make_vN12a.py'
s = open(p, encoding='utf-8').read()
anchor = 'ast.parse(s)'
NL = chr(10)
# (i) 莓施肥模式 3: 恰在 age 9/13 施(各覆盖两个产出夜 9,11 / 13,15), 10/14 只作补漏; 估值 = 2 夜 × 莓价 − 肥价
old_a = "                    if crop == 'STRAWBERRY' and fu < day and ((8 <= age <= 15) if _P['straw_fert_mode'] == 0 else (9 <= age <= 10 or 13 <= age <= 14)):" + NL + "                        T('FERTILIZE', (x, y), ['FERTILIZE'], _V['fert_k'] * p_straw * 2.0 - p_fert, need='FERT')"
new_a = NL.join([
 "                    _sfm = _P['straw_fert_mode']",
 "                    _sf_ok = (8 <= age <= 15) if _sfm == 0 else ((9 <= age <= 10 or 13 <= age <= 14) if _sfm == 1 else (age in (9, 13) or (age in (10, 14) and fu < day - 1)))",
 "                    if crop == 'STRAWBERRY' and fu < day and _sf_ok:",
 "                        # v48 同城对照: 产出夜 浇+肥 覆盖 97% → 8 件/株; 我们 62% → 6.35 件/株. 每次施肥覆盖两个产出夜 = +2 件",
 "                        T('FERTILIZE', (x, y), ['FERTILIZE'], (_V['fert_k'] * p_straw * 2.0 * (_P['straw_fert_val_k'] if _sfm == 2 else 1.0)) - p_fert, need='FERT')",
])
old_b = "                        if fu < day and ((8 <= age <= 15) if _P['straw_fert_mode'] == 0 else (9 <= age <= 10 or 13 <= age <= 14)): crops_fert.append((x, y))"
new_b = "                        _sfm2 = _P['straw_fert_mode']" + NL + "                        if fu < day and ((8 <= age <= 15) if _sfm2 == 0 else ((9 <= age <= 10 or 13 <= age <= 14) if _sfm2 == 1 else (age in (9, 13) or (age in (10, 14) and fu < day - 1)))): crops_fert.append((x, y))"
# (ii) 第四象限 SE($4000): day >= land_day3 且现金够 (v48 用 100 格: 40 莓 + 46 麦 + 15 畜)
old_c = "    elif day >= _P['land_day2'] and 'NE' in uq and 'SW' not in uq: Q.append((['BUY_LAND', 'SW'], 2000.0))"
new_c = old_c + NL + "    elif day >= _P['land_day3'] and 'SW' in uq and 'SE' not in uq: Q.append((['BUY_LAND', 'SE'], 4000.0))   # 第四象限: 多 25 格 = 麦/莓的格·天"
seg = NL.join([
 "# ===== 莓施肥精确到 age 9/13 + 第四象限(fix_reps22, v48 同城对照) =====",
 "OLD22 = [" + repr(old_a) + ", " + repr(old_b) + ", " + repr(old_c) + "]",
 "NEW22 = [" + repr(new_a) + ", " + repr(new_b) + ", " + repr(new_c) + "]",
 "for a_, b_ in zip(OLD22, NEW22):",
 "    assert s.count(a_) == 1, ('ANCHOR22', s.count(a_), a_[:80])",
 "    s = s.replace(a_, b_)",
 "P.update({'land_day3': 99, 'straw_fert_val_k': 1.0})",
 "s = s.replace(m.group(0), '_P = ' + repr(P))",
 "",
])
i = s.index(anchor); s = s[:i] + seg + s[i:]
prev = "P.update({'feed_net_carried': 1, 'feed_bonus_k': 0.0, 'feed_eve_k': 1.0, 'feed_eve_h': 16})" + NL + "s = s.replace(m.group(0), '_P = ' + repr(P))"
assert s.count(prev) == 1, s.count(prev)
s = s.replace(prev, "P.update({'feed_net_carried': 1, 'feed_bonus_k': 0.0, 'feed_eve_k': 1.0, 'feed_eve_h': 16})")
open(p, 'w', encoding='utf-8').write(s); print('REPS22 added')
