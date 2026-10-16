# 从 vN41a.py 造 vN41b.py: 加 P5 同格即时补种 (replant_mode), 默认 0 = 与 vN41a/vN22a 逐字等价.
import hashlib
SRC = '/home/mio/kaggriculture/dev/vN41a.py'
DST = '/home/mio/kaggriculture/dev/vN41b.py'
s = open(SRC, encoding='utf-8').read()
assert hashlib.md5(s.encode('utf-8')).hexdigest() == '70b692812256d4df27d4d504ab96ede4', 'vN41a md5 变了, 停'

def rep(old, new, why):
    global s
    assert s.count(old) == 1, '锚点不唯一/缺失: %s (count=%d)' % (why, s.count(old))
    s = s.replace(old, new)

rep("'wheat_flow_buf': 4, 'wheat_flow_d': 2}",
    "'wheat_flow_buf': 4, 'wheat_flow_d': 2, 'replant_mode': 0, 'replant_h_last': 20}", '_P 旋钮')

# 插在竞价(for _round in range(n_units))之前: 所有 pre-pass 之后
OLD = """    for _round in range(n_units):
        best = None
"""
NEW = """    if _P['replant_mode']:
        # P5 同格即时补种. 引擎 OP_HARVEST 对一次性作物同步清空该格(sim.hpp L490-493) ⇒ 下一小时收割者就站在空格上.
        # 直接补种、不进竞价(等价于把这格立刻放进 crop_free 且绕开 R 预留), 作物按「距计划上限的缺口」挑,
        # 保持结构而不是一律种麦; 番茄按手上种子数算缺口(它本来就是按波次买的).
        _rp_add = {'STRAWBERRY': 0, 'MELON': 0, 'WHEAT': 0, 'TOMATO': 0}
        for ui in range(n_units):
            if ops[ui] is not None or hour == 0 or hour > int(_P['replant_h_last']): continue
            u = units[ui]
            if u in claimed or not (0 <= u[0] < 10 and 0 <= u[1] < 10): continue
            if tiles[u[1]][u[0]] is not None: continue          # 必须已是空格(一次性作物刚被收掉)
            _lk = _LAST.get(ui)
            _just_harv = bool(_lk) and _lk[0] == 'HARVEST' and _lk[1] == u
            if not _just_harv and int(_P['replant_mode']) < 2: continue
            _best = None
            for _c, _pl, _cap in (('STRAWBERRY', n_straw, PLAN['straw_cap']), ('MELON', n_melon, PLAN['melon_cap']),
                                  ('WHEAT', n_wheat, PLAN['wheat_cap']), ('TOMATO', 0, pools['PLANT_TOMATO'])):
                if pools['PLANT_' + _c] <= 0: continue
                _gap = float(_cap) - _pl - _rp_add[_c]
                if _gap <= 0: continue
                if _best is None or _gap > _best[0]: _best = (_gap, _c)
            if _best is None: continue
            _c = _best[1]
            pools['PLANT_' + _c] -= 1; _rp_add[_c] += 1
            claimed.add(u); free_units.discard(ui)
            ops[ui] = ['PLANT', _c]; _LAST[ui] = ('PLANT', u)
    for _round in range(n_units):
        best = None
"""
rep(OLD, NEW, 'P5 补种 pre-pass')

open(DST, 'w', encoding='utf-8').write(s)
print('写出 %s (%d 行, md5 %s)' % (DST, s.count(chr(10)) + 1, hashlib.md5(s.encode('utf-8')).hexdigest()))
