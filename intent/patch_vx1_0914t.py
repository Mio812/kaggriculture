# -*- coding: utf-8 -*-
# 0914t:季末萝卜窗口改为 d24-d27(萝卜 fyd 2 / myd 3:d27 种 d29 也能收 2 件), 且季末种植顺序萝卜优先(原来麦先占格, 萝卜只剩 10 件)。
p = '/mnt/d/kaggle/kaggriculture/dev_vX1.py'
s = open(p, encoding='utf-8').read()
old1 = """    if TAIL_CARROT and day + CROPS['CARROT']['fyd'] + 1 <= 29 and day >= 25:
        _free_n = len([t for t in free if t not in CORE or CORE_OK]) + len(dying) + len(weeds)
        deficit['CARROT'] = max(deficit['CARROT'], _free_n)         # 0914p:季末空格全种萝卜
"""
new1 = """    if TAIL_CARROT and day + CROPS['CARROT']['fyd'] <= 29 and day >= 24:
        _free_n = len([t for t in free if t not in CORE or CORE_OK]) + len(dying) + len(weeds)
        deficit['CARROT'] = max(deficit['CARROT'], _free_n)         # 0914p/t:季末(d24-27)空格全种萝卜, 萝卜优先
"""
assert old1 in s; s = s.replace(old1, new1)
old2 = """    for c in CROP_ORDER:
        n = deficit[c]
        if n <= 0 or day + CROPS[c]['fyd'] > 29:
            continue
        if int(PLAN[min(29, day + CROPS[c]['fyd'] - 1)][c]) < count[c] + 1 and not (TAIL_CARROT and c == 'CARROT' and day >= 25):"""
new2 = """    _order = (('CARROT',) + tuple(c for c in CROP_ORDER if c != 'CARROT')) if (TAIL_CARROT and day >= 24) else CROP_ORDER
    for c in _order:
        n = deficit[c]
        if n <= 0 or day + CROPS[c]['fyd'] > 29:
            continue
        if int(PLAN[min(29, day + CROPS[c]['fyd'] - 1)][c]) < count[c] + 1 and not (TAIL_CARROT and c == 'CARROT' and day >= 24):"""
assert old2 in s; s = s.replace(old2, new2)
open(p, 'w', encoding='utf-8').write(s)
print('patched OK')
