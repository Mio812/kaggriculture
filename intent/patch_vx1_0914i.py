# -*- coding: utf-8 -*-
# 0914i:局中重解传 滚动承诺天数(VX_LP_COMMIT, 默认 3)与现金垫(VX_LP_FLOOR, 默认 0)。
p = '/mnt/d/kaggle/kaggriculture/dev_vX1.py'
s = open(p, encoding='utf-8').read()
old = """                                   eff=float(os.environ.get('VX_LP_EFF', '1.0')), max_hands=int(os.environ.get('VX_LP_HANDS', '12')))
"""
new = """                                   eff=float(os.environ.get('VX_LP_EFF', '1.0')), max_hands=int(os.environ.get('VX_LP_HANDS', '12')),
                                   commit_h=int(os.environ.get('VX_LP_COMMIT', '3')), cash_floor=float(os.environ.get('VX_LP_FLOOR', '0')))
"""
assert old in s; s = s.replace(old, new)
open(p, 'w', encoding='utf-8').write(s)
print('patched OK')
