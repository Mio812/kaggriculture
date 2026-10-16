# 碰核心: 例程调度器(routine_mode=1)。同一份任务清单, 换掉「每小时全局拍卖」:
#   每天 h0 把任务按格分成 n_units 个连片组(按 x 排序切分, 畜栏优先均摊), 每个单位固定一组; 每小时单位只在自己组里按固定顺序做:
#   ① 组里有未喂动物且手上无麦 → 去仓取麦(k=组内未喂数);② 逐个动物: FEED→CARE→COLLECT(同格连做);③ 逐块作物按行序: HARVEST→FERTILIZE(有肥)→WATER→PLANT(有种);
#   ④ 组里无事且背着货或 h≥20 → 去仓 DROP;⑤ 否则 PASS。走路 = 朝目标一步。计划层/市场层不动。
# 默认 routine_mode=0(逐位等价旧行为)。
p = '/home/mio/kaggriculture/tools/make_vN12a.py'
s = open(p, encoding='utf-8').read()
anchor = 'ast.parse(s)'
NL = chr(10)
old = "    free_units = set(range(n_units))" + NL + "    if _P['chain_first']:"
new = NL.join([
    "    free_units = set(range(n_units))",
    "    if _P['routine_mode']:",
    "        # ---- 例程调度器(0903 核心测试): 静态分组 + 固定顺序 ----",
    "        _by_tile = {}",
    "        for ti, x in enumerate(tasks):",
    "            if x.get('taken') or x.get('tile') is None: continue",
    "            _by_tile.setdefault(x['tile'], []).append(ti)",
    "        _pri_r = {'FEED': 0, 'CARE': 1, 'COLLECT_FERTILIZER': 2, 'HARVEST': 3, 'FERTILIZE': 4, 'WATER': 5}",
    "        _tiles_all = sorted(_by_tile.keys(), key=lambda c: (c[0], c[1]))",
    "        _anim_tiles = [c for c in _tiles_all if any(tasks[ti]['kind'] in ('FEED', 'CARE', 'COLLECT_FERTILIZER') for ti in _by_tile[c])]",
    "        _crop_tiles = [c for c in _tiles_all if c not in set(_anim_tiles)]",
    "        # 空格(可种)也按行序分给单位",
    "        _plant_free = sorted([c for c in crop_free if c not in claimed], key=lambda c: (c[0], c[1]))",
    "        _groups = [[] for _ in range(n_units)]",
    "        for i_, c in enumerate(_anim_tiles): _groups[i_ % n_units].append(c)",
    "        if n_units > 0:",
    "            _per = max(1, -(-len(_crop_tiles) // n_units))",
    "            for i_ in range(n_units): _groups[i_] += _crop_tiles[i_ * _per:(i_ + 1) * _per]",
    "            _perf = max(1, -(-len(_plant_free) // n_units))",
    "            _pfree = {i_: _plant_free[i_ * _perf:(i_ + 1) * _perf] for i_ in range(n_units)}",
    "        else: _pfree = {}",
    "        def _step_to(u, tgt):",
    "            m_ = _mv(u[0], u[1], tgt[0], tgt[1]); return [m_] if m_ else None",
    "        for ui in range(n_units):",
    "            if ops[ui] is not None: continue",
    "            u = units[ui]; inv_ = inv_of[ui]; grp = _groups[ui] if ui < len(_groups) else []",
    "            sh = shed_near(u); ds = dist(u, sh)",
    "            unfed_g = [c for c in grp if any(tasks[ti]['kind'] == 'FEED' for ti in _by_tile.get(c, []))]",
    "            fert_g = [c for c in grp if any(tasks[ti]['kind'] == 'FERTILIZE' for ti in _by_tile.get(c, []))]",
    "            act = None",
    "            # ① 取麦 / 取肥",
    "            if unfed_g and inv_.get('WHEAT', 0) <= 0 and pools['WHEAT'] > 0:",
    "                if ds == 0: k_ = min(int(_V['wheat_k']), len(unfed_g), pools['WHEAT']); pools['WHEAT'] -= k_; act = ['PICKUP', 'WHEAT', k_]",
    "                else: act = _step_to(u, sh)",
    "            elif fert_g and inv_.get('FERTILIZER', 0) <= 0 and pools['FERT'] > 0 and not unfed_g:",
    "                if ds == 0: k_ = min(int(_V['fert_take']), len(fert_g), pools['FERT']); pools['FERT'] -= k_; act = ['PICKUP', 'FERTILIZER', k_]",
    "                else: act = _step_to(u, sh)",
    "            if act is None:",
    "                # ② 动物 → ③ 作物: 先看当前格能做的, 再按固定顺序找下一个目标",
    "                order_tiles = [c for c in grp if c in _anim_tiles] + [c for c in grp if c not in _anim_tiles]",
    "                target = None; tgt_ti = None",
    "                for c in order_tiles:",
    "                    cand = [ti for ti in _by_tile.get(c, []) if not tasks[ti].get('taken') and tasks[ti]['kind'] in _pri_r",
    "                            and not (tasks[ti]['need'] == 'WHEAT' and inv_.get('WHEAT', 0) <= 0) and not (tasks[ti]['need'] == 'FERT' and inv_.get('FERTILIZER', 0) <= 0)]",
    "                    if cand:",
    "                        cand.sort(key=lambda ti: _pri_r[tasks[ti]['kind']]); target = c; tgt_ti = cand[0]; break",
    "                if target is None:",
    "                    # 种植: 组内空格 + 有种子",
    "                    for crop_, base_ in (('STRAWBERRY', 0), ('MELON', 0), ('WHEAT', 0)):",
    "                        if hour <= 20 and pools.get('PLANT_' + crop_, 0) > 0:",
    "                            cf = [c for c in _pfree.get(ui, []) if c not in claimed]",
    "                            if cf: target = min(cf, key=lambda c: dist(u, c)); tgt_ti = ('plant', crop_); break",
    "                if target is not None:",
    "                    if u == target:",
    "                        if isinstance(tgt_ti, tuple):",
    "                            claimed.add(target); pools['PLANT_' + tgt_ti[1]] -= 1; act = ['PLANT', tgt_ti[1]]",
    "                        else:",
    "                            x = tasks[tgt_ti]; x['taken'] = True; claimed.add(target); act = x['act']; _LAST[ui] = (x['kind'], target)",
    "                    else:",
    "                        act = _step_to(u, target)",
    "            if act is None:",
    "                # ④ 送货 / ⑤ 空转",
    "                carried = sum(v for k_, v in inv_.items() if k_ not in ('COW', 'SHEEP', 'GOOSE'))",
    "                if carried > 0 and (hour >= 20 or carried >= int(_P['drop_full_n'])):",
    "                    act = ['DROP'] if ds == 0 else _step_to(u, sh)",
    "                if act is None: act = ['PASS']",
    "            ops[ui] = act; free_units.discard(ui)",
    "    if _P['chain_first']:",
])
seg = NL.join([
    "# ===== 例程调度器(fix_reps36, 碰核心) =====",
    "OLD36 = " + repr(old), "NEW36 = " + repr(new),
    "assert s.count(OLD36) == 1, ('ANCHOR36', s.count(OLD36))",
    "s = s.replace(OLD36, NEW36)",
    "P.update({'routine_mode': 0})",
    "s = s.replace(m.group(0), '_P = ' + repr(P))",
    "",
])
i = s.index(anchor); s = s[:i] + seg + s[i:]
prev_line = "P.update({'h0_sell_max': 99})"
prev = prev_line + NL + "s = s.replace(m.group(0), '_P = ' + repr(P))"
assert s.count(prev) == 1, s.count(prev)
s = s.replace(prev, prev_line)
open(p, 'w', encoding='utf-8').write(s)
print('REPS36 added')
