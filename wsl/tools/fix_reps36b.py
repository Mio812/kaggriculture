# 例程调度器补 ⓪: 建棚 / 取畜 / 放畜(否则动物永远留在仓里 → 无喂无照料 → 崩)
p = '/home/mio/kaggriculture/tools/make_vN12a.py'
s = open(p, encoding='utf-8').read()
NL = chr(10)
old = "            act = None" + NL + "            # ① 取麦 / 取肥"
new = NL.join([
    "            act = None",
    "            # ⓪ 放畜 / 取畜 / 建棚(离仓最近的单位负责; 背着动物的先去放)",
    "            _carry_an = next((sp_ for sp_ in ('COW', 'SHEEP', 'GOOSE') if inv_.get(sp_, 0) > 0), None)",
    "            if _carry_an is not None:",
    "                _emp = coops_empty if _carry_an == 'GOOSE' else pastures_empty",
    "                _targs = [c for c in _emp if c not in claimed]",
    "                if _targs:",
    "                    tt = min(_targs, key=lambda c: dist(u, c))",
    "                    if u == tt: claimed.add(tt); act = ['PLACE', _carry_an]",
    "                    else: act = _step_to(u, tt)",
    "            if act is None and ui == _near_shed_unit:",
    "                _bt = [ti for ti, x in enumerate(tasks) if not x.get('taken') and x['kind'] == 'BUILD']",
    "                if _bt:",
    "                    x = tasks[_bt[0]]; cands_ = [c for c in free_slots[x['pool']] if c not in claimed]",
    "                    if cands_:",
    "                        tt = cands_[0]",
    "                        if u == tt: x['taken'] = True; claimed.add(tt); act = x['act']",
    "                        else: act = _step_to(u, tt)",
    "                if act is None and not any(inv_.get(sp_, 0) for sp_ in ('COW', 'SHEEP', 'GOOSE')):",
    "                    if pools['ANIMAL_P'] > 0 and [c for c in pastures_empty if c not in claimed]:",
    "                        if ds == 0: sp_ = 'COW' if shed_left.get('COW', 0) > 0 else 'SHEEP'; shed_left[sp_] = shed_left.get(sp_, 0) - 1; pools['ANIMAL_P'] -= 1; act = ['PICKUP', sp_, 1]",
    "                        else: act = _step_to(u, sh)",
    "                    elif pools['ANIMAL_C'] > 0 and [c for c in coops_empty if c not in claimed]:",
    "                        if ds == 0: shed_left['GOOSE'] = shed_left.get('GOOSE', 0) - 1; pools['ANIMAL_C'] -= 1; act = ['PICKUP', 'GOOSE', 1]",
    "                        else: act = _step_to(u, sh)",
    "            # ① 取麦 / 取肥",
])
old2 = "        for ui in range(n_units):" + NL + "            if ops[ui] is not None: continue" + NL + "            u = units[ui]; inv_ = inv_of[ui]; grp = _groups[ui] if ui < len(_groups) else []"
new2 = "        _near_shed_unit = min(range(n_units), key=lambda i_: dist(units[i_], shed_near(units[i_]))) if n_units else -1" + NL + old2
# 生成器里 NEW36 是 repr 形式
ro, rn, ro2, rn2 = repr(old)[1:-1], repr(new)[1:-1], repr(old2)[1:-1], repr(new2)[1:-1]
assert s.count(ro) == 1, ('anchor0', s.count(ro))
assert s.count(ro2) == 1, ('anchor2', s.count(ro2))
s = s.replace(ro, rn).replace(ro2, rn2)
# ① 的取麦条件里 act is None 已在前; 但 ① 用 if/elif 结构: 改成只在 act is None 时进入
s = s.replace(repr("            if unfed_g and inv_.get('WHEAT', 0) <= 0 and pools['WHEAT'] > 0:")[1:-1], repr("            if act is None and unfed_g and inv_.get('WHEAT', 0) <= 0 and pools['WHEAT'] > 0:")[1:-1])
open(p, 'w', encoding='utf-8').write(s)
print('REPS36b applied')
