p = '/home/mio/kaggriculture/tools/make_vN12a.py'
s = open(p, encoding='utf-8').read()
anchor = 'ast.parse(s)'
NL = chr(10)
# (c) h0 雇工优先: 自审 每局 78 次雇工落在 h1(h0 的 10 条单被卖单+饲料占满) ⇒ 每天 ~7 个单位小时白丢. 现金够时把雇工排在卖单前(引擎按下标顺序结算)
old1 = "    if day == 0 and hour == 0:" + NL + "        market = (buys + hire_o)[:10]" + NL + "    else:" + NL + "        market = (sells + feed_o + hire_o + rest_o)[:10]"
new1 = NL.join([
 "    if day == 0 and hour == 0:",
 "        market = (buys + hire_o)[:10]",
 "    elif _P['hire_first_h0'] and hour == 0 and hire_o and money >= sum(float(fib[min(k, 19)]) for k in range(hired, hired + len(hire_o))) + reserve:",
 "        market = (hire_o + sells + feed_o + rest_o)[:10]   # 雇工先于卖单: h0 现金本就够付工钱时, 不让卖单挤掉雇工(自审: 78 次/局落到 h1)",
 "    else:",
 "        market = (sells + feed_o + hire_o + rest_o)[:10]",
])
# (g) 便宜肥买入: 现金闲置 $29-47k(自审); 待施莓 + 明日 age 9/13 的莓 > 仓肥 且 肥价 < fert_buy_px 时买缺口(对手每局买 62 件肥)
old2 = "    # 明日口粮(排最后: 种子之后; 夜里背上麦入仓)"
new2 = NL.join([
 "    if _P['fert_buy_mode'] and float(mkpx.get('FERTILIZER', 100)) < _P['fert_buy_px'] and 8 <= day <= 25:",
 "        _need_f = len(crops_fert) + _tmrw_fert - shed.get('FERTILIZER', 0) - sum(iv.get('FERTILIZER', 0) for iv in invs)",
 "        if _need_f > 0: Q.append((['BUY_PRODUCT', 'FERTILIZER', int(_need_f)], float(mkpx.get('FERTILIZER', 100)) * 1.1 + 1.0))",
 "    # 明日口粮(排最后: 种子之后; 夜里背上麦入仓)",
])
seg = NL.join([
 "# ===== h0 雇工优先 + 便宜肥买入(fix_reps30, 自审) =====",
 "OLD30 = [" + repr(old1) + ", " + repr(old2) + "]",
 "NEW30 = [" + repr(new1) + ", " + repr(new2) + "]",
 "for a_, b_ in zip(OLD30, NEW30):",
 "    assert s.count(a_) == 1, ('ANCHOR30', s.count(a_), a_[:80])",
 "    s = s.replace(a_, b_)",
 "P.update({'hire_first_h0': 0, 'fert_buy_mode': 0, 'fert_buy_px': 40.0})",
 "s = s.replace(m.group(0), '_P = ' + repr(P))",
 "",
])
i = s.index(anchor); s = s[:i] + seg + s[i:]
prev = "P.update({'px_forecast': 0, 'px_horizon': 1.0, 'sell_hold_mode': 0, 'sell_hold_ratio': 0.8, 'sell_hold_cap': 60})" + NL + "s = s.replace(m.group(0), '_P = ' + repr(P))"
assert s.count(prev) == 1, s.count(prev)
s = s.replace(prev, "P.update({'px_forecast': 0, 'px_horizon': 1.0, 'sell_hold_mode': 0, 'sell_hold_ratio': 0.8, 'sell_hold_cap': 60})")
open(p, 'w', encoding='utf-8').write(s); print('REPS30 added')
