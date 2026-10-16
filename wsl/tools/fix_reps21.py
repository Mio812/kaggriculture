p = '/home/mio/kaggriculture/tools/make_vN12a.py'
s = open(p, encoding='utf-8').read()
anchor = 'ast.parse(s)'
NL = chr(10)
old1 = "        _carried_wheat = sum(x.get('WHEAT', 0) for x in inv_of); _carried_fert = sum(x.get('FERTILIZER', 0) for x in inv_of)"
new1 = "        _carried_wheat = sum(x.get('WHEAT', 0) for x in inv_of) if _P['feed_net_carried'] else 0; _carried_fert = sum(x.get('FERTILIZER', 0) for x in inv_of)   # 天梯回放: 收麦单位手上 20-50 麦, 喂食单位取不到 ⇒ 未喂 9-10/夜"
old2 = "                        T('FEED', (x, y), ['FEED'], (_V['feed'] + (450.0 if t.get('consecutive_unfed', 0) >= 1 else 0.0)) * late, need='WHEAT')"
new2 = "                        T('FEED', (x, y), ['FEED'], (_V['feed'] + _P['feed_bonus_k'] * p_prod[sp] + (450.0 if t.get('consecutive_unfed', 0) >= 1 else 0.0)) * late * (_P['feed_eve_k'] if hour >= _P['feed_eve_h'] else 1.0), need='WHEAT')   # 未喂一天 = 当天照料奖励作废 + 次日逃跑风险"
seg = NL.join([
 "# ===== 喂食洞(天梯回放 104851024/104852702: 手上麦 20-50 而未喂 9-10)(fix_reps21) =====",
 "OLD21 = [" + repr(old1) + ", " + repr(old2) + "]",
 "NEW21 = [" + repr(new1) + ", " + repr(new2) + "]",
 "for a_, b_ in zip(OLD21, NEW21):",
 "    assert s.count(a_) == 1, ('ANCHOR21', s.count(a_), a_[:80])",
 "    s = s.replace(a_, b_)",
 "P.update({'feed_net_carried': 1, 'feed_bonus_k': 0.0, 'feed_eve_k': 1.0, 'feed_eve_h': 16})",
 "s = s.replace(m.group(0), '_P = ' + repr(P))",
 "",
])
i = s.index(anchor); s = s[:i] + seg + s[i:]
prev = "P.update({'sell_every': 1})" + NL + "s = s.replace(m.group(0), '_P = ' + repr(P))"
assert s.count(prev) == 1, s.count(prev)
s = s.replace(prev, "P.update({'sell_every': 1})")
open(p, 'w', encoding='utf-8').write(s); print('REPS21 added')
