# 修法 A2: 宽菜单是【给网络的】, 规则贪心不该看见它。
#
# 0907 实测: 光是第二遍发射器就把规则臂打到 -21,470(8.57σ), 而 reach/admit/extra 三项都在噪声内。
# 真因: _score() 里 bonus = _V['stick'] = 25.8 是【绝对加分】, 只要任务落在单位当前格就白送 25.8,
#       于是我那些 val=0.01 的垫底任务变成 ~25.8 分, 压过远处真任务 -> 单位黏在原地做废活。
# 结论: 不该靠调 _WV 去躲这个 bonus, 而应把加宽的候选【标记出来】:
#   贪心 best 只在 w=0 的候选里取(=> wide_rules 构造上恒等 vN22a), 网络在全部候选里取。
import io, hashlib, ast

p = '/mnt/d/kaggle/kaggriculture/feat/mk_wide.py'
s = io.open(p, encoding='utf-8').read()

# 1) T() 增加 w 字段
a = """    def T(kind, tile, act, val, need=None, pool=None):
        val = val * _TK.get(kind, 1.0)
        tasks.append({'kind': kind, 'tile': tile, 'act': act, 'val': float(val), 'need': need, 'pool': pool})"""
b = """    def T(kind, tile, act, val, need=None, pool=None, w=0):
        val = val * _TK.get(kind, 1.0)
        tasks.append({'kind': kind, 'tile': tile, 'act': act, 'val': float(val), 'need': need, 'pool': pool, 'w': w})"""
assert s.count('T_PATCH') == 0
s = s.replace("import io, hashlib, ast\n",
              "import io, hashlib, ast\n\nT_OLD = '''%s'''\nT_NEW = '''%s'''\n" % (a, b), 1)

# 2) 第二遍发射的任务全部带 w=1
s = s.replace("T('WATER', _tl2, ['WATER'], _WV)", "T('WATER', _tl2, ['WATER'], _WV, w=1)")
s = s.replace("T('FERTILIZE', _tl2, ['FERTILIZE'], _WV, need='FERT')", "T('FERTILIZE', _tl2, ['FERTILIZE'], _WV, need='FERT', w=1)")
s = s.replace("T('HARVEST', _tl2, ['HARVEST'], _WV)", "T('HARVEST', _tl2, ['HARVEST'], _WV, w=1)")
s = s.replace("T('DIG', _tl2, ['DIG'], _WV)", "T('DIG', _tl2, ['DIG'], _WV, w=1)")
s = s.replace("T('FEED', _tl2, ['FEED'], _WV, need='WHEAT')", "T('FEED', _tl2, ['FEED'], _WV, need='WHEAT', w=1)")
s = s.replace("T('CARE', _tl2, ['CARE'], _WV)", "T('CARE', _tl2, ['CARE'], _WV, w=1)")
s = s.replace("T('COLLECT_FERTILIZER', _tl2, ['COLLECT_FERTILIZER'], _WV)", "T('COLLECT_FERTILIZER', _tl2, ['COLLECT_FERTILIZER'], _WV, w=1)")

# 3) wide_extra 的候选也带标记(4 元组第 4 位 = 1)
s = s.replace("opts.append((0.005, 0, ('pass',)))", "opts.append((0.005, 0, ('pass',), 1))")
s = s.replace("opts.append((0.008, ds, ('pickup', _it, min(6, shed.get(_it, 0)), sh)))",
              "opts.append((0.008, ds, ('pickup', _it, min(6, shed.get(_it, 0)), sh), 1))")
s = s.replace("opts.append((0.008, ds, ('pickup_animal', _pk, sh)))",
              "opts.append((0.008, ds, ('pickup_animal', _pk, sh), 1))")
s = s.replace("opts.append((0.008, dist(u, _tt2), ('plant', _cr, _tt2)))",
              "opts.append((0.008, dist(u, _tt2), ('plant', _cr, _tt2), 1))")

# 4) 新增补丁: unit_options 出口把 opts 统一成 4 元组, task 的第 4 位取 tasks[ti]['w']
EXTRA = '''
# 5) opts 统一成 4 元组 (score, dist, sel, is_wide)
NORM_OLD = "        return opts\\n"
NORM_NEW = "        return [(_o[0], _o[1], _o[2], (_o[3] if len(_o) > 3 else 0)) for _o in opts]\\n"
# task 选项要带上任务自己的 w
TASK_OLD = "            opts.append((_sc, d, ('task', ti, tile)))"
TASK_NEW = "            opts.append((_sc, d, ('task', ti, tile), x.get('w', 0)))"
# 贪心 best 只在 w=0 里取 -> wide_rules 构造上恒等 vN22a; _bc_rows(给网络)仍收全部
SEL_OLD2 = "                if best is None or o[0] > best[0]: best = (o[0], ui, o[2])"
SEL_NEW2 = "                if not o[3] and (best is None or o[0] > best[0]): best = (o[0], ui, o[2])"
'''
s = s.replace("JOBS = [(", EXTRA + "\nJOBS = [(", 1)

# 5) 在生成循环里应用这四处
loop_anchor = "    assert s.count(UO_OLD) >= 1, ('anchor:uo', SRC)"
add = """    assert s.count(T_OLD) == 1, ('anchor:T', SRC)
    s = s.replace(T_OLD, T_NEW)
    assert s.count(TASK_OLD) == 1, ('anchor:taskopt', SRC)
    s = s.replace(TASK_OLD, TASK_NEW)
    assert s.count(SEL_OLD2) == 1, ('anchor:sel2', SRC)
    s = s.replace(SEL_OLD2, SEL_NEW2)
"""
assert s.count(loop_anchor) == 1
s = s.replace(loop_anchor, add + loop_anchor)

# UO_NEW 末尾的 return 也要换成归一化版本
s = s.replace('''            for _cr in (('STRAWBERRY', 'MELON', 'WHEAT', 'TOMATO') if hour <= 20 else ()):   # 种子不可逆: 保留 h<=20(h20 后种下当天浇不上)
                if pools['PLANT_' + _cr] > 0 and not any(s2[0] == 'plant' and s2[1] == _cr for _, _, s2 in opts):''',
'''            for _cr in (('STRAWBERRY', 'MELON', 'WHEAT', 'TOMATO') if hour <= 20 else ()):   # 种子不可逆: 保留 h<=20(h20 后种下当天浇不上)
                if pools['PLANT_' + _cr] > 0 and not any(_o2[2][0] == 'plant' and _o2[2][1] == _cr for _o2 in opts):''')
s = s.replace("if shed.get(_it, 0) > 0 and not any(s2[0] == 'pickup' and s2[1] == _it for _, _, s2 in opts):",
              "if shed.get(_it, 0) > 0 and not any(_o2[2][0] == 'pickup' and _o2[2][1] == _it for _o2 in opts):")
s = s.replace("if not any(s2[0] == 'pickup_animal' and s2[1] == _pk for _, _, s2 in opts):",
              "if not any(_o2[2][0] == 'pickup_animal' and _o2[2][1] == _pk for _o2 in opts):")
s = s.replace('UO_NEW = """        if', 'UO_NEW = """        if', 1)
s = s.replace('''                        opts.append((0.008, dist(u, _tt2), ('plant', _cr, _tt2), 1))
        return opts
"""''', '''                        opts.append((0.008, dist(u, _tt2), ('plant', _cr, _tt2), 1))
        return [(_o[0], _o[1], _o[2], (_o[3] if len(_o) > 3 else 0)) for _o in opts]
"""''')

io.open(p, 'w', encoding='utf-8').write(s)
print('mk_wide.py: 加宽候选打 w=1 标记, 贪心只取 w=0 -> wide_rules 构造上恒等 vN22a')
