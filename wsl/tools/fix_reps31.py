p = '/home/mio/kaggriculture/tools/make_vN12a.py'
s = open(p, encoding='utf-8').read()
anchor = 'ast.parse(s)'
NL = chr(10)
# 同格先做完: 拍卖前, 站在有未做任务的格上的单位先把本格任务做了(FEED→CARE→COLLECT→HARVEST→FERTILIZE→WATER), 不参与全局竞争.
# kenjo 磁带 d15: 'n FE CA CO n FE CA CO ...' 3 动/1 步; 我们 'FE WA e w n FE WA' 喂完就被隔壁浇水拉走, 照料/收肥另派人回来
old = "    free_units = set(range(n_units))" + NL + "    for _round in range(n_units):"
new = NL.join([
 "    free_units = set(range(n_units))",
 "    if _P['chain_first']:",
 "        _pri = {'FEED': 0, 'CARE': 1, 'COLLECT_FERTILIZER': 2, 'HARVEST': 3, 'FERTILIZE': 4, 'WATER': 5}",
 "        for ui in range(n_units):",
 "            u = units[ui]; here = [(_pri.get(x['kind'], 9), ti) for ti, x in enumerate(tasks) if not x.get('taken') and x.get('tile') == u and x['kind'] in _pri and x['val'] > 0",
 "                    and not (x['need'] == 'WHEAT' and inv_of[ui].get('WHEAT', 0) <= 0) and not (x['need'] == 'FERT' and inv_of[ui].get('FERTILIZER', 0) <= 0)]",
 "            if here:",
 "                here.sort(); ti = here[0][1]; x = tasks[ti]; x['taken'] = True; claimed.add(u)",
 "                ops[ui] = x['act']; _LAST[ui] = (x['kind'], u); free_units.discard(ui)",
 "    for _round in range(n_units):",
])
seg = NL.join([
 "# ===== 同格先做完(fix_reps31, kenjo 磁带 FE CA CO 链) =====",
 "OLD31 = " + repr(old), "NEW31 = " + repr(new),
 "assert s.count(OLD31) == 1, ('ANCHOR31', s.count(OLD31))",
 "s = s.replace(OLD31, NEW31)",
 "P.update({'chain_first': 0})",
 "s = s.replace(m.group(0), '_P = ' + repr(P))",
 "",
])
i = s.index(anchor); s = s[:i] + seg + s[i:]
prev = "P.update({'hire_first_h0': 0, 'fert_buy_mode': 0, 'fert_buy_px': 40.0})" + NL + "s = s.replace(m.group(0), '_P = ' + repr(P))"
assert s.count(prev) == 1, s.count(prev)
s = s.replace(prev, "P.update({'hire_first_h0': 0, 'fert_buy_mode': 0, 'fert_buy_px': 40.0})")
open(p, 'w', encoding='utf-8').write(s); print('REPS31 added')
