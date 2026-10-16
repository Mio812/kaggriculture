# -*- coding: utf-8 -*-
# 0914l:① j/k 两项改动加 env 开关(VX_PACKFB / VX_CORE, 默认开)以便单变量对照(strong3 计划 41 局 57.2k → 49.6k, LP 计划 65.1k → 69.4k, 方向相反);
#        ② 买地当天就能种:h0 下了 BUY_LAND 后, 新象限的 25 格 h1 解锁, 当天的种植任务应当把它们算进空格(原来整天空转:d7 107 步 PASS)。
p = '/mnt/d/kaggle/kaggriculture/dev_vX1.py'
s = open(p, encoding='utf-8').read()
old1 = """            tile = (x, y)
            if t == 'LOCKED':
                continue
            if t is None:
                free.append(tile)"""
new1 = """            tile = (x, y)
            if t == 'LOCKED' or (not CORE_OK and tile in CORE):
                continue
            if t is None:
                free.append(tile)"""
assert old1 in s; s = s.replace(old1, new1)
old2 = """            if t == 'LOCKED':
                continue
            if t is None:
                free += 1"""
new2 = """            if t == 'LOCKED' or (not CORE_OK and (x, y) in CORE):
                continue
            if t is None:
                free += 1"""
assert old2 in s; s = s.replace(old2, new2)
old3 = """    if int(p['quads']) > nq and nq - 1 < len(LAND) and budget >= LAND[nq - 1]:
        orders.append(['BUY_LAND'])
        budget -= LAND[nq - 1]
"""
new3 = """    if int(p['quads']) > nq and nq - 1 < len(LAND) and budget >= LAND[nq - 1]:
        orders.append(['BUY_LAND'])
        budget -= LAND[nq - 1]
        if LAND_SAMEDAY:                                          # 0914l:新象限 h1 解锁, 今天就种
            qx, qy = ((5, 0), (0, 5), (5, 5))[nq - 1]
            for yy in range(qy, qy + 5):
                for xx in range(qx, qx + 5):
                    if (xx, yy) not in CORE or CORE_OK:
                        free.append((xx, yy))
            nq += 1
"""
assert old3 in s; s = s.replace(old3, new3)
old4 = """        if not placed:                                              # ② 份额都满:放进剩余硬容量最大的单位(0914j:原实现在此直接丢组)
            best = None"""
new4 = """        if not placed and PACKFB:                                   # ② 份额都满:放进剩余硬容量最大的单位(0914j:原实现在此直接丢组)
            best = None"""
assert old4 in s; s = s.replace(old4, new4)
old5 = """CASH_NEED_FULL = os.environ.get('VX_NEEDFULL', '0') == '1'   # 现金缺口不封顶(0914j)"""
new5 = """CASH_NEED_FULL = os.environ.get('VX_NEEDFULL', '0') == '1'   # 现金缺口不封顶(0914j)
CORE_OK = os.environ.get('VX_CORE', '1') == '1'              # 仓核格可种(0914k)
PACKFB = os.environ.get('VX_PACKFB', '1') == '1'             # 装箱兜底(0914j)
LAND_SAMEDAY = os.environ.get('VX_LANDDAY', '1') == '1'      # 买地当天种(0914l)"""
assert old5 in s; s = s.replace(old5, new5)
open(p, 'w', encoding='utf-8').write(s)
print('patched OK')
