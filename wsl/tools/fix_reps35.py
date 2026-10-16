p = '/home/mio/kaggriculture/tools/make_vN12a.py'
s = open(p, encoding='utf-8').read()
anchor = 'ast.parse(s)'
NL = chr(10)
# ③ h0 卖单条数上限(默认 99 = 不限): 让雇工进前 10 条
old_a = "    sells.sort(key=lambda o: -o[2])"
new_a = "    sells.sort(key=lambda o: -o[2])" + NL + "    if hour == 0 and len(sells) > int(_P['h0_sell_max']): sells = sells[:int(_P['h0_sell_max'])]   # h0 给雇工腾位(自审: 78 次/局雇工落 h1)"
# ④ 喂食净需求模式 2: 只扣「离任一未喂动物 ≤2 格」的单位手上的麦
old_b = "        _carried_wheat = sum(x.get('WHEAT', 0) for x in inv_of) if _P['feed_net_carried'] else 0; _carried_fert = sum(x.get('FERTILIZER', 0) for x in inv_of)   # 天梯回放: 收麦单位手上 20-50 麦, 喂食单位取不到 ⇒ 未喂 9-10/夜"
new_b = NL.join([
 "        if _P['feed_net_carried'] == 2:",
 "            _unfed_tiles = [(a_[0], a_[1]) for a_ in animals if not a_[3]]",
 "            _carried_wheat = sum(inv_of[i_].get('WHEAT', 0) for i_ in range(n_units) if any(abs(units[i_][0] - tx) + abs(units[i_][1] - ty) <= 2 for tx, ty in _unfed_tiles))   # 只算离未喂动物 2 格内单位的麦(物流计数: 站畜栏无麦 1405/2 局而仓有麦)",
 "        else:",
 "            _carried_wheat = sum(x.get('WHEAT', 0) for x in inv_of) if _P['feed_net_carried'] else 0",
 "        _carried_fert = sum(x.get('FERTILIZER', 0) for x in inv_of)",
])
seg = NL.join([
 "# ===== h0 卖单上限 + 喂食净需求模式 2(fix_reps35, 本地小修) =====",
 "OLD35 = [" + repr(old_a) + ", " + repr(old_b) + "]",
 "NEW35 = [" + repr(new_a) + ", " + repr(new_b) + "]",
 "for a_, b_ in zip(OLD35, NEW35):",
 "    assert s.count(a_) == 1, ('ANCHOR35', s.count(a_), a_[:80])",
 "    s = s.replace(a_, b_)",
 "P.update({'h0_sell_max': 99})",
 "s = s.replace(m.group(0), '_P = ' + repr(P))",
 "",
])
i = s.index(anchor); s = s[:i] + seg + s[i:]
prev_line = "P.update({'bo_mode': 0, 'bo_feed': 0.0, 'bo_land': 1.0, 'bo_herd': 2.0, 'bo_straw': 3.0, 'bo_melon': 4.0, 'bo_wheat': 5.0, 'bo_feed_tmrw': 6.0, 'bo_fert': 5.5, 'wheat_bulk_days': 0, 'wheat_bulk_px': 30.0, 'hands_late_from': 99, 'hands_late2': 10})"
prev = prev_line + NL + "s = s.replace(m.group(0), '_P = ' + repr(P))"
assert s.count(prev) == 1, s.count(prev)
s = s.replace(prev, prev_line)
open(p, 'w', encoding='utf-8').write(s); print('REPS35 added')
