p = '/home/mio/kaggriculture/tools/make_vN12a.py'
s = open(p, encoding='utf-8').read()
anchor = 'ast.parse(s)'
NL = chr(10)
reps = [
 # 种植池截止日(写死 13/17/24 → 旋钮; 麦 d25-27 买了不种: 每局剩 30.6 袋, d24 后麦格 20→0 而对手 30-40 格到 d28)
 ("'PLANT_STRAWBERRY': seeds.get('STRAWBERRY', 0) if day <= 13 else 0,", "'PLANT_STRAWBERRY': seeds.get('STRAWBERRY', 0) if day <= _P['plant_last_straw'] else 0,"),
 ("'PLANT_MELON': seeds.get('MELON', 0) if day <= 17 else 0, 'PLANT_WHEAT': seeds.get('WHEAT', 0) if day <= 24 else 0}", "'PLANT_MELON': seeds.get('MELON', 0) if day <= _P['plant_last_melon'] else 0, 'PLANT_WHEAT': seeds.get('WHEAT', 0) if day <= _P['plant_last_wheat'] else 0}"),
 # 麦买种截止日
 ("    if 1 <= day <= 27 and n_wheat + seeds.get('WHEAT', 0) < _wcap + _ahead:", "    if 1 <= day <= _P['wheat_buy_last'] and n_wheat + seeds.get('WHEAT', 0) < _wcap + _ahead:"),
 # 雇工下限 / 圈存 / 麦卖出小时 / 买价系数
 ("    want = int(max(min(top, need), 3 if day < 10 else 4))", "    want = int(max(min(top, need), _P['hands_min_early'] if day < 10 else _P['hands_min_late']))"),
 ("    reserve = (20 if hour >= 18 else 0) + 30                                   # 明日首 6 工 $20 + 零头", "    reserve = (_P['reserve_eve'] if hour >= 18 else 0) + _P['reserve_base']   # 明日首 6 工 $20 + 零头(可搜)"),
 ("        if sw > 0 and hour in (6, 18): sell_all('WHEAT', shed.get('WHEAT', 0) - sw)", "        if sw > 0 and hour % int(_P['wheat_sell_every']) == 6 % int(_P['wheat_sell_every']): sell_all('WHEAT', shed.get('WHEAT', 0) - sw)"),
 ("    p_wheat_buy = float(mkpx.get('WHEAT', 25)) * 1.1 + 1.0", "    p_wheat_buy = float(mkpx.get('WHEAT', 25)) * _P['buy_px_mult'] + 1.0"),
]
seg_lines = ["# ===== 写死常数 → 旋钮(fix_reps33, USER: 参数有遗漏导致搜索不全面) =====", "REPS33 = ["]
for a_, b_ in reps: seg_lines.append("    (" + repr(a_) + ", " + repr(b_) + "),")
seg_lines += ["]", "for a_, b_ in REPS33:", "    assert s.count(a_) == 1, ('ANCHOR33', s.count(a_), a_[:80])", "    s = s.replace(a_, b_)",
 "P.update({'plant_last_straw': 13, 'plant_last_melon': 17, 'plant_last_wheat': 24, 'wheat_buy_last': 27, 'hands_min_early': 3, 'hands_min_late': 4, 'reserve_eve': 20, 'reserve_base': 30, 'wheat_sell_every': 12, 'buy_px_mult': 1.1})",
 "s = s.replace(m.group(0), '_P = ' + repr(P))", ""]
seg = NL.join(seg_lines)
i = s.index(anchor); s = s[:i] + seg + s[i:]
prev = "P.update({'sell_roll_mode': 0, 'sell_roll_h': 24, 'sell_roll_disc': 0.95})" + NL + "s = s.replace(m.group(0), '_P = ' + repr(P))"
assert s.count(prev) == 1, s.count(prev)
s = s.replace(prev, "P.update({'sell_roll_mode': 0, 'sell_roll_h': 24, 'sell_roll_disc': 0.95})")
open(p, 'w', encoding='utf-8').write(s); print('REPS33 added')
