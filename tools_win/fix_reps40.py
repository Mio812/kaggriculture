# REPS40: 终局按距离回仓(d29): drop_eve_mode=0 时 _last_chance = hour>=18 与距离无关, 远单位 h20 才动身 → h22-23 到仓, 最后一次 SELL 已过
p = '/home/mio/kaggriculture/tools/make_vN12a.py'; s = open(p, encoding='utf-8').read(); NL = chr(10)
old = "            _reachable = (hour + ds + 1 <= _dl_) if _P['drop_eve_mode'] else True"
new = NL.join([old,
               "            if _P['end_drop_mode'] and day >= 29:",
               "                _last_chance = (hour + ds + 1 >= _dl_ - _P['drop_eve_margin']); _reachable = (hour + ds + 1 <= _dl_)"])
ro, rn = repr(old)[1:-1], repr(new)[1:-1]; assert s.count(ro) == 1, ('anchor40', s.count(ro)); s = s.replace(ro, rn)
anchor = 'ast.parse(s)'
seg = NL.join(["# ===== REPS40: 终局按距离回仓 =====", "P.update({'end_drop_mode': 0})", "s = s.replace(m.group(0), '_P = ' + repr(P))", ""])
prev = "P.update({'end_drop_dl': 23})" + NL + "s = s.replace(m.group(0), '_P = ' + repr(P))"
assert s.count(prev) == 1; s = s.replace(prev, "P.update({'end_drop_dl': 23})")
i = s.index(anchor); s = s[:i] + seg + s[i:]
open(p, 'w', encoding='utf-8').write(s); print('REPS40 added')
