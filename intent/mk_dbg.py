# -*- coding: utf-8 -*-
# 给 vN22c 的派工流水线插桩(只统计, 不改行为)。
# 目的:重构前先画出「单位在哪一环被分掉、每环产生多少移动」——
#   vN22r 失败正是因为我不知道这个(钩子挂在主拍卖前, 而单位多被更早的通道分掉)。
import io, ast, hashlib

S = '/home/mio/kaggriculture/dev/vN22c.py'
D = '/home/mio/kaggriculture/dev/vN22dbg.py'
s = io.open(S, encoding='utf-8').read()

HDR = '''
# ===== 派工通道插桩(只统计, 不改行为) =====
_DCH = {}
_DST = {'prev': None, 'name': 'start'}
_MOVES4 = ('NORTH', 'SOUTH', 'EAST', 'WEST')


def _dck(name, free_units, ops):
    prev = _DST['prev']
    if prev is not None:
        d = _DCH.setdefault(_DST['name'], {'n': 0, 'mv': 0, 'act': 0})
        for i in prev:
            if i in free_units:
                continue
            o = ops[i] if i < len(ops) else None
            d['n'] += 1
            if o and o[0] in _MOVES4:
                d['mv'] += 1
            elif o and o[0] != 'PASS':
                d['act'] += 1
    _DST['prev'] = set(free_units)
    _DST['name'] = name

'''
s = s.replace('\ndef agent(obs):', HDR + '\ndef agent(obs):', 1)

# 在每条通道之前插检查点(锚点取自 L819-1060 的实际结构)
ANCH = [
    ("    if _P['routine_mode']:", 'routine'),
    ("        for ui in range(n_units):\n            u = units[ui]\n            if not _P['fert_chain']", 'fert_chain'),
    ("        for ui in range(n_units):\n            if ui not in free_units: continue\n            u = units[ui]\n            if _P['end_drop_mode']", 'end_drop'),
    ("    for _round in range(n_units):\n        best = None", 'MAIN'),
]
ok = []
for a, nm in ANCH:
    i = s.find(a)
    if i < 0:
        ok.append((nm, False)); continue
    s = s[:i] + ("    _dck(%r, free_units, ops)\n" % nm) + s[i:]
    ok.append((nm, True))

# 结尾
i = s.rindex('\n    return {')
s = s[:i] + "\n    _dck('END', free_units, ops)" + s[i:]

ast.parse(s)
io.open(D, 'w', encoding='utf-8').write(s)
print('%s md5=%s' % (D, hashlib.md5(io.open(D, 'rb').read()).hexdigest()[:12]))
print('锚点命中: ' + ' '.join('%s=%s' % (n, v) for n, v in ok))
