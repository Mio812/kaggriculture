# -*- coding: utf-8 -*-
# 0914n:局中重解模式 VX_LP_MODE(full | skeleton)传给 lp_replan。
p = '/mnt/d/kaggle/kaggriculture/dev_vX1.py'
s = open(p, encoding='utf-8').read()
old = """                                   commit_h=int(os.environ.get('VX_LP_COMMIT', '3')), cash_floor=float(os.environ.get('VX_LP_FLOOR', '0')))
"""
new = """                                   commit_h=int(os.environ.get('VX_LP_COMMIT', '3')), cash_floor=float(os.environ.get('VX_LP_FLOOR', '0')),
                                   mode=os.environ.get('VX_LP_MODE', 'full'))
"""
assert old in s; s = s.replace(old, new)
open(p, 'w', encoding='utf-8').write(s)
print('patched OK')
