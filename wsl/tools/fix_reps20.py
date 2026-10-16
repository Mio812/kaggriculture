p = '/home/mio/kaggriculture/tools/make_vN12a.py'
s = open(p, encoding='utf-8').read()
anchor = 'ast.parse(s)'
NL = chr(10)
old = "        for it in ('STRAWBERRY', 'MILK', 'WOOL', 'EGG', 'MELON'): sell_all(it)" + NL + "        sell_all('FERTILIZER', fert_keep)"
new = NL.join([
 "        # 卖出节拍(可搜): sell_every=1 每小时全卖(现行); 否则只在 hour % sell_every == sell_every-1 或 h23 卖成品(磁带 = h23 成批; 价格在白天由城镇消费恢复)",
 "        _sell_now = (_P['sell_every'] <= 1) or (hour % int(_P['sell_every']) == int(_P['sell_every']) - 1) or hour >= 23",
 "        if _sell_now:",
 "            for it in ('STRAWBERRY', 'MILK', 'WOOL', 'EGG', 'MELON'): sell_all(it)",
 "            sell_all('FERTILIZER', fert_keep)",
])
seg = NL.join([
 "# ===== 卖出节拍旋钮(fix_reps20) =====",
 "OLD20 = " + repr(old),
 "NEW20 = " + repr(new),
 "assert s.count(OLD20) == 1, ('ANCHOR20', s.count(OLD20))",
 "s = s.replace(OLD20, NEW20)",
 "P.update({'sell_every': 1})",
 "s = s.replace(m.group(0), '_P = ' + repr(P))",
 "",
])
i = s.index(anchor); s = s[:i] + seg + s[i:]
prev = "P.update({'straw_cap_harvest': 0})" + NL + "s = s.replace(m.group(0), '_P = ' + repr(P))"
assert s.count(prev) == 1, s.count(prev)
s = s.replace(prev, "P.update({'straw_cap_harvest': 0})")
open(p, 'w', encoding='utf-8').write(s); print('REPS20 added')
