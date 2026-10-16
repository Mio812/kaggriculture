# REPS39: 终局放回截止(d29 手上货物必须在最后一次 SELL 之前入仓: sell_all 用的是本小时观测到的仓, DROP 要早一小时)+ d29 够不着仓的收割不计值
p = '/home/mio/kaggriculture/tools/make_vN12a.py'; s = open(p, encoding='utf-8').read(); NL = chr(10)
reps = [("            _last_chance = (hour + ds + 1 >= 23 - _P['drop_eve_margin']) if _P['drop_eve_mode'] else (hour >= _P['drop_eve_h'])",
         "            _dl_ = int(_P['end_drop_dl']) if day >= 29 else 23" + NL + "            _last_chance = (hour + ds + 1 >= _dl_ - _P['drop_eve_margin']) if _P['drop_eve_mode'] else (hour >= _P['drop_eve_h'])"),
        ("            _reachable = (hour + ds + 1 <= 23) if _P['drop_eve_mode'] else True",
         "            _reachable = (hour + ds + 1 <= _dl_) if _P['drop_eve_mode'] else True")]
for old, new in reps:
    ro, rn = repr(old)[1:-1], repr(new)[1:-1]; c = s.count(ro); assert c == 1, ('anchor39', old[:50], c); s = s.replace(ro, rn)
anchor = 'ast.parse(s)'
seg = NL.join(["# ===== REPS39: 终局放回截止(0903 实测: vN12p 终局手上残留麦 24-34 单位 + 蛋/莓, kenjo 0) =====",
               "P.update({'end_drop_dl': 23})",
               "s = s.replace(m.group(0), '_P = ' + repr(P))",
               "# 旋钮落地断言(坑 75): 生成文件里的 _P 必须含全部旋钮",
               "_mP = re.search(r'^_P = (\{.*\})$', s, flags=re.M); _land = eval(_mP.group(1)); _miss = [k for k in P if k not in _land]; assert not _miss, ('knobs not landed', _miss)",
               ""])
prev = "P.update({'herd_shift': 0})" + NL + "s = s.replace(m.group(0), '_P = ' + repr(P))"
assert s.count(prev) == 1; s = s.replace(prev, "P.update({'herd_shift': 0})")
i = s.index(anchor); s = s[:i] + seg + s[i:]
assert 'import re' in s or 're.search' in s.split(anchor)[0]
open(p, 'w', encoding='utf-8').write(s); print('REPS39 added')
