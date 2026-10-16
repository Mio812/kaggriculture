# -*- coding: utf-8 -*-
# ceiling_lab/daily_lp.py:加 land_fix 参数(只动 bounds, 不动缓存矩阵):{q: 'no'} 禁买;{q: day} 强制在 day 整数购买。
#   动机(0914):连续松弛让 LP 买 0.3 个象限换 7.5 格($300), d0 计划 32 格塞进 24 格;执行器按整象限买不起 ⇒ 计划不可执行。
p = '/mnt/d/kaggle/kaggriculture/ceiling_lab/daily_lp.py'
s = open(p, encoding='utf-8').read()
old_sig = """                move_alpha=None, move_fixed=None, _cache_only=False,
                viol_only=False, safe=False, verbose=False):"""
new_sig = """                move_alpha=None, move_fixed=None, _cache_only=False,
                viol_only=False, safe=False, verbose=False, land_fix=None):"""
assert old_sig in s; s = s.replace(old_sig, new_sig)
old_b = """        for q in range(3):
            c[idx["land"] + di * 3 + q] += LAND_PRICES[q]
            if q < land_done:
                ub[idx["land"] + di * 3 + q] = 0.0
"""
new_b = """        for q in range(3):
            c[idx["land"] + di * 3 + q] += LAND_PRICES[q]
            if q < land_done:
                ub[idx["land"] + di * 3 + q] = 0.0
            elif land_fix is not None and q in land_fix:
                v = land_fix[q]
                if v == 'no' or days[di] != v:
                    ub[idx["land"] + di * 3 + q] = 0.0
                else:
                    lb[idx["land"] + di * 3 + q] = 1.0
                    ub[idx["land"] + di * 3 + q] = 1.0
"""
assert old_b in s; s = s.replace(old_b, new_b)
# 递归调用(safe/elastic 分支)也要把 land_fix 传下去
old_rec = """                      start_stock=start_stock, start_state=start_state,"""
new_rec = """                      start_stock=start_stock, start_state=start_state, land_fix=land_fix,"""
assert s.count(old_rec) >= 1; s = s.replace(old_rec, new_rec)
open(p, 'w', encoding='utf-8').write(s)
print('patched daily_lp: land_fix; recursive passes:', s.count('land_fix=land_fix'))
