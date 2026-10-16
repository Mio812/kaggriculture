# -*- coding: utf-8 -*-
# 0914 J1b:把引擎加载与候选编码摊到 step 100-143(每步 2 条), step 144 的预算全给 rollout(可用 K4S4 ≈ 1,000 次 ≈ 0.5 s)。
import ast, re
p = 'D:/kaggle/kaggriculture/dev_vT7.py'; s = open(p, encoding='utf-8').read()
assert '_j1_warm' not in s
old = "def _j1_pick(obs, step, shops):\n"
new = '''def _j1_warm(step):
    """step 100 加载引擎, 之后每步编码 2 条候选, 到 144 前全部就绪"""
    m, c = _j1_engine()
    if m is None: return
    if 'cand' not in _J1: _J1['cand'] = {}
    todo = [r for r in sorted(ROUTES) if r not in _J1['cand']][:2]
    for rid in todo: _J1['cand'][rid] = m.encode_tape(_j1_full_route(rid), 719, c)


def _j1_pick(obs, step, shops):
'''
assert old in s; s = s.replace(old, new, 1)
old2 = "    if step >= 144 and not _state.get('day6'):\n"
new2 = "    if J1 and 100 <= step < 144 and not _state.get('day6'):\n        try: _j1_warm(step)\n        except Exception: pass\n    if step >= 144 and not _state.get('day6'):\n"
assert old2 in s; s = s.replace(old2, new2, 1)
ast.parse(s); assert re.findall(r"^def (\w+)", s, re.M)[-1] == 'agent'
open(p, 'w', encoding='utf-8').write(s); print('dev_vT7: J1 warm-up added')
