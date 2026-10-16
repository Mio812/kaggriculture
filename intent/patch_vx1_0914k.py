# -*- coding: utf-8 -*-
# 0914k:仓核四格可以种作物(引擎直证 intent/engine_shed_tile.py:PLANT 在 (4,4) 成功;路线 d6 NW 就是 25 格)。
#   vX1 原来把 CORE 四格整体跳过 = 每象限白扔 1 格(早期 NW 最贵的那一格)。结构(栏舍)仍不放在仓核上。
p = '/mnt/d/kaggle/kaggriculture/dev_vX1.py'
s = open(p, encoding='utf-8').read()
old1 = """            tile = (x, y)
            if tile in CORE or t == 'LOCKED':
                continue
            if t is None:
                free.append(tile)"""
new1 = """            tile = (x, y)
            if t == 'LOCKED':
                continue
            if t is None:
                free.append(tile)"""
assert old1 in s; s = s.replace(old1, new1)
old2 = """    avail_struct = [t for t in avail if _spoke(t)] + [t for t in avail if not _spoke(t)]
    avail_crop = [t for t in avail if not _spoke(t)] + [t for t in avail if _spoke(t)]"""
new2 = """    avail_struct = [t for t in avail if _spoke(t) and t not in CORE] + [t for t in avail if not _spoke(t) and t not in CORE]
    avail_crop = [t for t in avail if not _spoke(t)] + [t for t in avail if _spoke(t)]          # 0914k:仓核格可种(排在最后)"""
assert old2 in s; s = s.replace(old2, new2)
old3 = """            if (x, y) in CORE or t == 'LOCKED':
                continue
            if t is None:
                free += 1"""
new3 = """            if t == 'LOCKED':
                continue
            if t is None:
                free += 1"""
assert old3 in s; s = s.replace(old3, new3)
open(p, 'w', encoding='utf-8').write(s)
print('patched OK')
