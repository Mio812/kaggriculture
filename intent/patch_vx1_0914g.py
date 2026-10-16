# -*- coding: utf-8 -*-
# 0914g:VX_LP_EFF(LP 劳动可用系数, 校准旋钮)传给局中重解。
p = '/mnt/d/kaggle/kaggriculture/dev_vX1.py'
s = open(p, encoding='utf-8').read()
old = """        new_plan, _S = _LPR.replan(obs, day, _PRIOR, PLAN, fert_flags, S.get('opp_cum', {}), shops, objective=REPLAN_OBJ, verbose=DEBUG)
"""
new = """        new_plan, _S = _LPR.replan(obs, day, _PRIOR, PLAN, fert_flags, S.get('opp_cum', {}), shops, objective=REPLAN_OBJ, verbose=DEBUG,
                                   eff=float(os.environ.get('VX_LP_EFF', '1.0')), max_hands=int(os.environ.get('VX_LP_HANDS', '12')))
"""
assert old in s; s = s.replace(old, new)
open(p, 'w', encoding='utf-8').write(s)
print('patched OK')
