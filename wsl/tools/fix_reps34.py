p = '/home/mio/kaggriculture/tools/make_vN12a.py'
s = open(p, encoding='utf-8').read()
anchor = 'ast.parse(s)'
NL = chr(10)
# (a) 采购顺序权重: Q 里每项按类别权重排序(稳定排序, 默认权重 = 现顺序: 饲 0 → 地 1 → 畜 2 → 莓 3 → 瓜 4 → 麦 5 → 明日口粮 6); 雇工另列(hire_o 先于 Q, 不动)
old_a = "    # 4. 现金贪心: 按顺序尽量成交(整单买不起就买得起的件数; 地/雇工整笔)"
new_a = NL.join([
 "    # 4a. 采购顺序权重(可搜; 默认复现原顺序): 饲料缺口/地/畜/莓/瓜/麦/明日口粮",
 "    def _cat_w(o):",
 "        k = o[0]",
 "        if k == 'BUY_PRODUCT' and o[1] == 'WHEAT': return _P['bo_feed'] if o is Q[0] and feed_today > 0 else _P['bo_feed_tmrw']",
 "        if k == 'BUY_PRODUCT': return _P['bo_fert']",
 "        if k == 'BUY_LAND': return _P['bo_land']",
 "        if k == 'BUY_ANIMAL': return _P['bo_herd']",
 "        if k == 'BUY_SEED': return {'STRAWBERRY': _P['bo_straw'], 'MELON': _P['bo_melon'], 'WHEAT': _P['bo_wheat']}.get(o[1], 5.0)",
 "        return 9.0",
 "    if _P['bo_mode']: Q.sort(key=lambda oc: _cat_w(oc[0]))",
 "    # 4. 现金贪心: 按顺序尽量成交(整单买不起就买得起的件数; 地/雇工整笔)",
])
# (b) 麦口粮成批买: 麦价 < wheat_bulk_px 时把口粮留仓抬到 wheat_bulk_days 天(磁带 d10-11 囤麦 40-55)
old_b = "    _bufk = _P['feed_buf_k'] if money >= _P['rich_cash'] else 1.0       # 口粮留仓: 穷时 1 天, 富时 feed_buf_k 天(F1 磁带: d6-8 麦 12-13, 瓜钱到账后 40-55)"
new_b = old_b + NL + "    if _P['wheat_bulk_days'] > 0 and money >= _P['rich_cash'] and float(mkpx.get('WHEAT', 25)) < _P['wheat_bulk_px']: _bufk = max(_bufk, float(_P['wheat_bulk_days']))   # 便宜时囤口粮"
# (c) 晚期雇工: day >= hands_late_from 时上限换成 hands_late2(F1 d12-14 降到 8-10)
old_c = "    top = _P['hands_early'] if day < _P['hands_mid_day'] else (_P['hands_mid'] if day < 10 else _P['hands_late'])"
new_c = "    top = _P['hands_early'] if day < _P['hands_mid_day'] else (_P['hands_mid'] if day < 10 else (_P['hands_late2'] if day >= _P['hands_late_from'] else _P['hands_late']))"
seg = NL.join([
 "# ===== 采购顺序权重 / 囤口粮 / 晚期雇工(fix_reps34, SEARCH_SPACE §六 A 类) =====",
 "OLD34 = [" + repr(old_a) + ", " + repr(old_b) + ", " + repr(old_c) + "]",
 "NEW34 = [" + repr(new_a) + ", " + repr(new_b) + ", " + repr(new_c) + "]",
 "for a_, b_ in zip(OLD34, NEW34):",
 "    assert s.count(a_) == 1, ('ANCHOR34', s.count(a_), a_[:80])",
 "    s = s.replace(a_, b_)",
 "P.update({'bo_mode': 0, 'bo_feed': 0.0, 'bo_land': 1.0, 'bo_herd': 2.0, 'bo_straw': 3.0, 'bo_melon': 4.0, 'bo_wheat': 5.0, 'bo_feed_tmrw': 6.0, 'bo_fert': 5.5, 'wheat_bulk_days': 0, 'wheat_bulk_px': 30.0, 'hands_late_from': 99, 'hands_late2': 10})",
 "s = s.replace(m.group(0), '_P = ' + repr(P))",
 "",
])
i = s.index(anchor); s = s[:i] + seg + s[i:]
prev_line = "P.update({'plant_last_straw': 13, 'plant_last_melon': 17, 'plant_last_wheat': 24, 'wheat_buy_last': 27, 'hands_min_early': 3, 'hands_min_late': 4, 'reserve_eve': 20, 'reserve_base': 30, 'wheat_sell_every': 12, 'buy_px_mult': 1.1})"
prev = prev_line + NL + "s = s.replace(m.group(0), '_P = ' + repr(P))"
assert s.count(prev) == 1, s.count(prev)
s = s.replace(prev, prev_line)
open(p, 'w', encoding='utf-8').write(s); print('REPS34 added')
