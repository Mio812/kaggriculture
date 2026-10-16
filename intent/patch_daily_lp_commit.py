# -*- coding: utf-8 -*-
# ceiling_lab/daily_lp.py:① fix_days —— fix_plan 只固定给定天(其余自由;原实现把没列出的 (L,d) 全钉成 0);② cash_floor —— 逐日现金 ≥ floor(计划对早期收入偏差的鲁棒垫)。
p = '/mnt/d/kaggle/kaggriculture/ceiling_lab/daily_lp.py'
s = open(p, encoding='utf-8').read()
old_sig = """                viol_only=False, safe=False, verbose=False, land_fix=None):"""
new_sig = """                viol_only=False, safe=False, verbose=False, land_fix=None, fix_days=None, cash_floor=0.0):"""
assert old_sig in s; s = s.replace(old_sig, new_sig)
old_fix = """    if fix_plan:
        for L in lines:
            a = idx[("n", L)]
            for di, d in enumerate(days):
                v = float(fix_plan.get("n", {}).get((L, d), 0.0))
                lb[a + di] = v; ub[a + di] = max(v, 0.0)
        for A in ANI:
            a = idx[("m", A)]
            for di, d in enumerate(days):
                v = float(fix_plan.get("m", {}).get((A, d), 0.0))
                lb[a + di] = v; ub[a + di] = max(v, 0.0)
"""
new_fix = """    if fix_plan:
        for L in lines:
            a = idx[("n", L)]
            for di, d in enumerate(days):
                if fix_days is not None and d not in fix_days:
                    continue
                v = float(fix_plan.get("n", {}).get((L, d), 0.0))
                lb[a + di] = v; ub[a + di] = max(v, 0.0)
        for A in ANI:
            a = idx[("m", A)]
            for di, d in enumerate(days):
                if fix_days is not None and d not in fix_days:
                    continue
                v = float(fix_plan.get("m", {}).get((A, d), 0.0))
                lb[a + di] = v; ub[a + di] = max(v, 0.0)
"""
assert old_fix in s; s = s.replace(old_fix, new_fix)
old_cash = """        rhs[_ti['cash_d%d' % t]] += float(cash0)
"""
new_cash = """        rhs[_ti['cash_d%d' % t]] += float(cash0) - float(cash_floor)
"""
assert old_cash in s; s = s.replace(old_cash, new_cash)
old_rec = """                      start_stock=start_stock, start_state=start_state, land_fix=land_fix,"""
new_rec = """                      start_stock=start_stock, start_state=start_state, land_fix=land_fix, fix_days=fix_days, cash_floor=cash_floor,"""
assert old_rec in s; s = s.replace(old_rec, new_rec)
open(p, 'w', encoding='utf-8').write(s)
print('patched daily_lp: fix_days + cash_floor')
