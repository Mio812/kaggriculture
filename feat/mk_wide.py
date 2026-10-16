# 放开菜单: vNE3_bc.py -> vNE8_bc.py(老师 dumper + 宽菜单), vNE2_bc.py -> vNE9_bc.py(自克隆 dumper + 宽菜单)
#
# 拆掉的【主观滤网】(vN22a 的估值):
#   1) 发射器的成熟度/龄段/作物窗口 —— 最紧的一道, WATER 只对「vN22a 想浇的格」发
#   2) reach 截断  d > 23 - hour
#   3) 准入过滤    if o[0] <= 0: continue
#   4) pickup 的 unfed_total/due_total 门、plant 的 hour<=20 与 quota 门
# 保留/新增的【引擎物理硬闸】:
#   WATER 只对 PLANT 且 not watered_today · HARVEST 只对 yield_units>0
#   FERTILIZE 只对 fertilized_until_day < day · FEED 只对 not fed_today · CARE 只对 not cared_today
#   COLLECT_FERTILIZER 只对 fertilizer_available
#   ⛔ DIG 只对 WEED / 空结构 / 【已过 max_lifespan_step 的枯萎作物】—— 存活作物一律禁止(上次崩盘点)
# 新增结构缺件: PASS(恒合法, 我们以前从不提供) · pickup 放开到仓内任何物 · plant 去掉时段与配额门
#
# 用 _P['wide_menu'] 开关: 0 = 与父版本逐字节相同(恒等对照), 1 = 宽菜单。
import io, hashlib, ast

T_OLD = '''    def T(kind, tile, act, val, need=None, pool=None):
        val = val * _TK.get(kind, 1.0)
        tasks.append({'kind': kind, 'tile': tile, 'act': act, 'val': float(val), 'need': need, 'pool': pool})'''
T_NEW = '''    def T(kind, tile, act, val, need=None, pool=None, w=0):
        val = val * _TK.get(kind, 1.0)
        tasks.append({'kind': kind, 'tile': tile, 'act': act, 'val': float(val), 'need': need, 'pool': pool, 'w': w})'''

WIDE_PASS = '''
    # ================= 宽菜单第二遍(追加式, 不碰上面的 if-elif 链) =================
    # 修法 A(0907): 分界线不是「主观 vs 物理」, 是【可逆 vs 不可逆】。
    #   可逆(做错只浪费一个工时) -> 全开: WATER / CARE / COLLECT_FERTILIZER / FERTILIZE
    #   不可逆(毁掉已投入的资本) -> 恢复引擎级门槛(用物理量, 不用 vN22a 估值):
    #     HARVEST 必须 yield_units >= max_yield-1 或作物已过 max_lifespan_step
    #     DIG 只对 WEED / 空结构 / 已枯萎作物;  PLANT 恢复 hour<=20(h20 后种下当天浇不上, 种子必废)
    # ⛔ 哨兵坑: 引擎 max_lifespan_step = -1 表示【永不过期】(ongoing 作物: 草莓/番茄),
    #    写成 step >= ml 会把每一株活草莓判成枯萎 -> 必须先要求 ml > 0。
    if _P.get('wide_menu'):
        _MAXY = {'WHEAT': 6, 'CARROT': 4, 'TOMATO': 4, 'STRAWBERRY': 4, 'MELON': 6}
        _MAXA = {'COW': 6, 'SHEEP': 6, 'GOOSE': 4}
        _hv = set()
        for _x in tasks:
            _hv.add((_x['kind'], _x['tile']))
        _WV = 0.01                      # 新增任务给极小正值: wide_menu=0 时不存在, =1 时进菜单但抢不过真任务
        _stp = day * 24 + hour
        _H = len(tiles); _W2 = len(tiles[0])
        for _yy in range(_H):
            for _xx in range(_W2):
                _t = tiles[_yy][_xx]
                if not isinstance(_t, dict): continue
                _tl2 = (_xx, _yy)
                _k2 = _t.get('kind')
                _yu2 = _t.get('yield_units', 0) or 0
                _ml = _t.get('max_lifespan_step', -1)
                _spent = (_ml is not None and _ml > 0 and _stp >= _ml)     # 已过寿命 = 枯萎
                if _k2 == 'PLANT':
                    if not _t.get('watered_today', False) and ('WATER', _tl2) not in _hv:
                        T('WATER', _tl2, ['WATER'], _WV, w=1)                    # 可逆
                    if _t.get('fertilized_until_day', -1) < day and ('FERTILIZE', _tl2) not in _hv:
                        T('FERTILIZE', _tl2, ['FERTILIZE'], _WV, need='FERT', w=1)   # 可逆(最多浪费一件肥)
                    # 不可逆: 早收永久毁掉剩余产出 -> 只在满产或枯萎时开
                    if _yu2 > 0 and (_yu2 >= _MAXY.get(_t.get('crop'), 99) - 1 or _spent)                             and ('HARVEST', _tl2) not in _hv:
                        T('HARVEST', _tl2, ['HARVEST'], _WV, w=1)
                    if _spent and ('DIG', _tl2) not in _hv:
                        T('DIG', _tl2, ['DIG'], _WV, w=1)
                elif _k2 in ('PASTURE', 'COOP'):
                    if _t.get('animal'):
                        if not _t.get('fed_today', False) and ('FEED', _tl2) not in _hv:
                            T('FEED', _tl2, ['FEED'], _WV, need='WHEAT', w=1)   # 可逆
                        if not _t.get('cared_today', False) and ('CARE', _tl2) not in _hv:
                            T('CARE', _tl2, ['CARE'], _WV, w=1)                 # 可逆
                        if _t.get('fertilizer_available', False) and ('COLLECT_FERTILIZER', _tl2) not in _hv:
                            T('COLLECT_FERTILIZER', _tl2, ['COLLECT_FERTILIZER'], _WV, w=1)   # 可逆
                        if _yu2 >= _MAXA.get(_t.get('animal'), 99) - 1 and ('HARVEST', _tl2) not in _hv:
                            T('HARVEST', _tl2, ['HARVEST'], _WV, w=1)           # 不可逆: 同样只在满产时开
                    elif ('DIG', _tl2) not in _hv:
                        T('DIG', _tl2, ['DIG'], _WV, w=1)          # 空畜栏可挖(不毁资本)
'''


# 1) reach 闸: 宽菜单时不截断
REACH_OLD = "                if _P['reach_gate'] and d > 23 - hour: continue   # 今天走不到"
REACH_NEW = ("                if _P['reach_gate'] and d > 23 - hour:\n"
              "                    if not _P.get('wide_reach'): continue   # 今天走不到\n"
              "                    base.append((_score(x, d, tile), d, ti, tile, False, 1)); continue")
REACH_OLD2 = "                if _P['reach_gate'] and d > 23 - hour: continue\n"
REACH_NEW2 = ("                if _P['reach_gate'] and d > 23 - hour:\n"
               "                    if not _P.get('wide_reach'): continue\n"
               "                    _wf = 1\n")

# 2) 准入过滤: 宽菜单时不按估值剪
ADMIT_OLD = "                if o[0] <= 0: continue"
ADMIT_NEW = "                if o[0] <= 0 and not _P.get('wide_admit'): continue"

# 3) unit_options 末尾: 补 PASS / 放开 pickup / 放开 plant
UO_OLD = """        return opts
"""
UO_NEW = """        if _P.get('wide_extra'):
            opts.append((0.005, 0, ('pass',), 1))                       # PASS 恒合法, 以前从不提供
            for _it in ('WHEAT', 'FERTILIZER'):                       # 取物: 去掉 unfed/due 门与 inv==0 门
                if shed.get(_it, 0) > 0 and not any(_o2[2][0] == 'pickup' and _o2[2][1] == _it for _o2 in opts):
                    opts.append((0.008, ds, ('pickup', _it, min(6, shed.get(_it, 0)), sh), 1))
            for _sp2, _emp2 in (('COW', pastures_empty), ('SHEEP', pastures_empty), ('GOOSE', coops_empty)):
                if shed.get(_sp2, 0) > 0 and [c for c in _emp2 if c not in claimed] \\
                        and not any(inv_.get(s3, 0) for s3 in ('COW', 'SHEEP', 'GOOSE')):
                    _pk = 'P' if _sp2 != 'GOOSE' else 'C'
                    if not any(_o2[2][0] == 'pickup_animal' and _o2[2][1] == _pk for _o2 in opts):
                        opts.append((0.008, ds, ('pickup_animal', _pk, sh), 1))
            for _cr in (('STRAWBERRY', 'MELON', 'WHEAT', 'TOMATO') if hour <= 20 else ()):   # 种子不可逆: 保留 h<=20(h20 后种下当天浇不上)
                if pools['PLANT_' + _cr] > 0 and not any(_o2[2][0] == 'plant' and _o2[2][1] == _cr for _o2 in opts):
                    _cf2 = [c for c in crop_free if c not in claimed]
                    if _cf2:
                        _tt2 = min(_cf2, key=lambda c: dist(u, c))
                        opts.append((0.008, dist(u, _tt2), ('plant', _cr, _tt2), 1))
        return [(_o[0], _o[1], _o[2], (_o[3] if len(_o) > 3 else 0)) for _o in opts]
"""

# 4) 'pass' 这个新 sel 种类要在三处被认识: 执行 / 特征 / 老师匹配
EXEC_OLD = """        u = units[ui]
        kind = sel[0]
        if kind == 'task':"""
EXEC_NEW = """        u = units[ui]
        kind = sel[0]
        if kind == 'pass':
            ops[ui] = ['PASS']; free_units.discard(ui); _LAST[ui] = ('PASS', units[ui])
        elif kind == 'task':"""

CF_OLD = "                        elif _k == 'drop': _tile = _sel[1]"
CF_NEW = "                        elif _k == 'drop': _tile = _sel[1]\n                        elif _k == 'pass': _tile = _u"

TEACH_OLD = "                            elif _k2 == 'drop' and _top[0] in ('DROP','NORTH','SOUTH','EAST','WEST') and _b[1] == _ttg:"
TEACH_NEW = "                            elif _k2 == 'pass' and _top[0] == 'PASS':\n                                _ch = _ii; break\n                            elif _k2 == 'drop' and _top[0] in ('DROP','NORTH','SOUTH','EAST','WEST') and _b[1] == _ttg:"


# 5) opts 统一成 4 元组 (score, dist, sel, is_wide)
NORM_OLD = "        return opts\n"
NORM_NEW = "        return [(_o[0], _o[1], _o[2], (_o[3] if len(_o) > 3 else 0)) for _o in opts]\n"
# task 选项要带上任务自己的 w
TASK_OLD = "            opts.append((_sc, d, ('task', ti, tile)))"
TASK_NEW = "            opts.append((_sc, d, ('task', ti, tile), x.get('w', 0)))"
# 贪心 best 只在 w=0 里取 -> wide_rules 构造上恒等 vN22a; _bc_rows(给网络)仍收全部
SEL_OLD2 = "                if best is None or o[0] > best[0]: best = (o[0], ui, o[2])"
SEL_NEW2 = "                if not o[3] and (best is None or o[0] > best[0]): best = (o[0], ui, o[2])"

# 6) 侧信道: 加宽任务不许进原逻辑的聚合量
DUE_OLD = "    due_total = sum(1 for x in tasks if x['kind'] == 'FERTILIZE')"
DUE_NEW = "    due_total = sum(1 for x in tasks if x['kind'] == 'FERTILIZE' and not x.get('w'))"
ZC_OLD = "        if x.get('tile') is not None: _zcnt[_zone(x['tile'])] = _zcnt.get(_zone(x['tile']), 0) + 1"
ZC_NEW = "        if x.get('tile') is not None and not x.get('w'): _zcnt[_zone(x['tile'])] = _zcnt.get(_zone(x['tile']), 0) + 1"

# 7) base 元组扩成 6 位(末位 = reach 标记); best 额外要求 o[0] > 0(与原版 o[0]<=0 continue 等价)
BASE_OLD = "                base.append((_score(x, d, tile), d, ti, tile, False))"
BASE_NEW = "                base.append((_score(x, d, tile), d, ti, tile, False, 0))"
BASEB_OLD = "                base.append((None, None, ti, None, True)); continue"
BASEB_NEW = "                base.append((None, None, ti, None, True, 0)); continue"
UNPACK_OLD = "        for _sc, d, ti, tile, isb in base:"
UNPACK_NEW = "        for _sc, d, ti, tile, isb, _rw in base:"
TASKW_OLD = "            opts.append((_sc, d, ('task', ti, tile), x.get('w', 0)))"
TASKW_NEW = "            opts.append((_sc, d, ('task', ti, tile), max(x.get('w', 0), _rw)))"
BLD_OLD = "                if _P['reach_gate'] and d > 23 - hour:\n                    if not _P.get('wide_reach'): continue\n                    _wf = 1\n"
BLD_NEW = "                if _P['reach_gate'] and d > 23 - hour:\n                    if not _P.get('wide_reach'): continue\n                    _rw = 1\n"
BEST_OLD = "                if not o[3] and (best is None or o[0] > best[0]): best = (o[0], ui, o[2])"
BEST_NEW = "                if o[0] > 0 and not o[3] and (best is None or o[0] > best[0]): best = (o[0], ui, o[2])"

JOBS = [('/home/mio/kaggriculture/dev/vNE3_bc.py', '/home/mio/kaggriculture/dev/vNE8_bc.py', True),
        ('/home/mio/kaggriculture/dev/vNE2_bc.py', '/home/mio/kaggriculture/dev/vNE9_bc.py', False)]

for SRC, DST, is_teacher in JOBS:
    s = io.open(SRC, encoding='utf-8').read()
    assert "'wide_menu'" not in s
    s = s.replace("'chain_min': 0.0}", "'chain_min': 0.0, 'wide_menu': 0, 'wide_reach': 0, 'wide_admit': 0, 'wide_extra': 0}", 1)
    assert s.count("'wide_extra': 0}") == 1, ('anchor:knob', SRC)

    n_reach = s.count(REACH_OLD) + s.count(REACH_OLD2)
    s = s.replace(REACH_OLD, REACH_NEW).replace(REACH_OLD2, REACH_NEW2)
    assert n_reach == 2, ('anchor:reach', SRC, n_reach)

    assert s.count(ADMIT_OLD) == 1, ('anchor:admit', SRC)
    s = s.replace(ADMIT_OLD, ADMIT_NEW)

    assert s.count(T_OLD) == 1, ('anchor:T', SRC)
    s = s.replace(T_OLD, T_NEW)
    assert s.count(TASK_OLD) == 1, ('anchor:taskopt', SRC)
    s = s.replace(TASK_OLD, TASK_NEW)
    assert s.count(SEL_OLD2) == 1, ('anchor:sel2', SRC)
    s = s.replace(SEL_OLD2, SEL_NEW2)
    assert s.count(DUE_OLD) == 1, ('anchor:due', SRC)
    s = s.replace(DUE_OLD, DUE_NEW)
    assert s.count(ZC_OLD) == 1, ('anchor:zcnt', SRC)
    s = s.replace(ZC_OLD, ZC_NEW)
    for _o, _n in ((BASE_OLD, BASE_NEW), (BASEB_OLD, BASEB_NEW), (UNPACK_OLD, UNPACK_NEW),
                   (TASKW_OLD, TASKW_NEW), (BLD_OLD, BLD_NEW), (BEST_OLD, BEST_NEW)):
        assert s.count(_o) == 1, ('anchor:base6', SRC, _o[:40])
        s = s.replace(_o, _n)
    assert s.count(UO_OLD) >= 1, ('anchor:uo', SRC)
    i_uo = s.index("        return opts\n")
    s = s[:i_uo] + UO_NEW + s[i_uo + len(UO_OLD):]

    # 宽菜单第二遍插在物流/放置之前(那时 tasks 主体已发完)
    anchor = "    # 物流/放置(仓位任务; tile 取最近仓格由单位决定)\n"
    assert s.count(anchor) == 1, ('anchor:wide', SRC)
    s = s.replace(anchor, WIDE_PASS + anchor, 1)

    assert s.count(EXEC_OLD) == 1, ('anchor:exec', SRC)
    s = s.replace(EXEC_OLD, EXEC_NEW)
    assert s.count(CF_OLD) == 1, ('anchor:cf', SRC)
    s = s.replace(CF_OLD, CF_NEW)
    if is_teacher:
        assert s.count(TEACH_OLD) == 1, ('anchor:teach', SRC)
        s = s.replace(TEACH_OLD, TEACH_NEW)

    ast.parse(s)
    io.open(DST, 'w', encoding='utf-8').write(s)
    print('%s  md5=%s  语法 OK' % (DST, hashlib.md5(io.open(DST, 'rb').read()).hexdigest()[:12]))
