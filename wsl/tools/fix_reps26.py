p = '/home/mio/kaggriculture/tools/make_vN12a.py'
s = open(p, encoding='utf-8').read()
anchor = 'ast.parse(s)'
NL = chr(10)
# 派工: 瓜到收割日先浇再收(浇水 +1 在窗 6-12 内; 天梯回放: 12 株全在 age 10 h3-8 未浇先收 → 5 件, 每株少 1 件 ≈ $200)
old1 = "                    if not t.get('watered_today', False) and not (crop == 'MELON' and age >= _P['melon_harvest_age']) and not (crop == 'WHEAT' and age >= 5):"
new1 = "                    if not t.get('watered_today', False) and not (crop == 'MELON' and (age > _P['melon_harvest_age'] or (age == _P['melon_harvest_age'] and not _P['melon_water_first']) or yu >= 6)) and not (crop == 'WHEAT' and age >= 5):"
old2 = "                    elif crop == 'MELON' and age >= _P['melon_harvest_age']:" + NL + "                        T('HARVEST', (x, y), ['HARVEST'], max(1, yu) * p_melon * 0.9)"
new2 = "                    elif crop == 'MELON' and (age > _P['melon_harvest_age'] or (age == _P['melon_harvest_age'] and (not _P['melon_water_first'] or t.get('watered_today', False) or yu >= 6))):" + NL + "                        T('HARVEST', (x, y), ['HARVEST'], max(1, yu) * p_melon * 0.9)"
# 扫描侧: crops_harvest 同步(用于取肥/统计), 浇水候选允许 age == harvest_age
old3 = "                        if age >= _P['melon_harvest_age']: crops_harvest.append((x, y))" + NL + "                        elif not t.get('watered_today', False):"
new3 = "                        if age > _P['melon_harvest_age'] or (age == _P['melon_harvest_age'] and (not _P['melon_water_first'] or t.get('watered_today', False) or t.get('yield_units', 0) >= 6)): crops_harvest.append((x, y))" + NL + "                        elif not t.get('watered_today', False):"
seg = NL.join([
 "# ===== 瓜: 收割日先浇再收(fix_reps26) =====",
 "OLD26 = [" + repr(old1) + ", " + repr(old2) + ", " + repr(old3) + "]",
 "NEW26 = [" + repr(new1) + ", " + repr(new2) + ", " + repr(new3) + "]",
 "for a_, b_ in zip(OLD26, NEW26):",
 "    assert s.count(a_) == 1, ('ANCHOR26', s.count(a_), a_[:80])",
 "    s = s.replace(a_, b_)",
 "P.update({'melon_water_first': 0})",
 "s = s.replace(m.group(0), '_P = ' + repr(P))",
 "",
])
i = s.index(anchor); s = s[:i] + seg + s[i:]
prev = "P.update({'herd_shop_mode': 0, 'herd_shop_base': 4, 'herd_shop_base_sheep': 2, 'herd_shop_k': 2.0})" + NL + "s = s.replace(m.group(0), '_P = ' + repr(P))"
assert s.count(prev) == 1, s.count(prev)
s = s.replace(prev, "P.update({'herd_shop_mode': 0, 'herd_shop_base': 4, 'herd_shop_base_sheep': 2, 'herd_shop_k': 2.0})")
open(p, 'w', encoding='utf-8').write(s); print('REPS26 added')
