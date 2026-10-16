# -*- coding: utf-8 -*-
# 0914m:价值裁剪(0914f)加开关 VX_VALTRIM(默认 1);0 = 旧的固定优先级丢组(畜 > 浇 > 收 > 种)。strong3 计划 57.2k(f 前)→ 49.6k(f+j+k)需要拆出 f。
p = '/mnt/d/kaggle/kaggriculture/dev_vX1.py'
s = open(p, encoding='utf-8').read()
old = """    keep = [g for g in groups]
    dropped = 0
    line, tot = line_cost(keep)
    capacity = sum(cap_u.values()) - 2 * n_units          # 每单位取料步(麦/肥)上限 2
    if tot > capacity:
        vals = {}"""
new = """    keep = [g for g in groups]
    dropped = 0
    line, tot = line_cost(keep)
    capacity = sum(cap_u.values()) - 2 * n_units          # 每单位取料步(麦/肥)上限 2
    if tot > capacity and not VALTRIM:                    # 旧法:按固定优先级整组丢
        keep = sorted(keep, key=prio)
        while keep and tot > capacity:
            keep.pop(); dropped += 1
            line, tot = line_cost(keep)
    if tot > capacity:
        vals = {}"""
assert old in s; s = s.replace(old, new)
old2 = """LAND_SAMEDAY = os.environ.get('VX_LANDDAY', '1') == '1'      # 买地当天种(0914l)"""
new2 = """LAND_SAMEDAY = os.environ.get('VX_LANDDAY', '1') == '1'      # 买地当天种(0914l)
VALTRIM = os.environ.get('VX_VALTRIM', '1') == '1'           # 价值裁剪(0914f);0 = 固定优先级"""
assert old2 in s; s = s.replace(old2, new2)
open(p, 'w', encoding='utf-8').write(s)
print('patched OK')
