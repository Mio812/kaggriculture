# -*- coding: utf-8 -*-
# ceiling_lab/daily_lp.py:fix_plan 加 fix_lines / fix_animals 过滤 —— 只钉骨架线(麦/莓/瓜 + 牛羊), 放开店依赖线(萝卜/番茄/鹅)与雇工, 供「修计划」式重解。
p = '/mnt/d/kaggle/kaggriculture/ceiling_lab/daily_lp.py'
s = open(p, encoding='utf-8').read()
old_sig = """                viol_only=False, safe=False, verbose=False, land_fix=None, fix_days=None, cash_floor=0.0, cash_floor_days=99):"""
new_sig = """                viol_only=False, safe=False, verbose=False, land_fix=None, fix_days=None, cash_floor=0.0, cash_floor_days=99,
                fix_lines=None, fix_animals=None):"""
assert old_sig in s; s = s.replace(old_sig, new_sig)
old_fix = """    if fix_plan:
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
new_fix = """    if fix_plan:
        for L in lines:
            if fix_lines is not None and L not in fix_lines:
                continue
            a = idx[("n", L)]
            for di, d in enumerate(days):
                if fix_days is not None and d not in fix_days:
                    continue
                v = float(fix_plan.get("n", {}).get((L, d), 0.0))
                lb[a + di] = v; ub[a + di] = max(v, 0.0)
        for A in ANI:
            if fix_animals is not None and A not in fix_animals:
                continue
            a = idx[("m", A)]
            for di, d in enumerate(days):
                if fix_days is not None and d not in fix_days:
                    continue
                v = float(fix_plan.get("m", {}).get((A, d), 0.0))
                lb[a + di] = v; ub[a + di] = max(v, 0.0)
"""
assert old_fix in s; s = s.replace(old_fix, new_fix)
old_rec = """land_fix=land_fix, fix_days=fix_days, cash_floor=cash_floor, cash_floor_days=cash_floor_days,"""
new_rec = """land_fix=land_fix, fix_days=fix_days, cash_floor=cash_floor, cash_floor_days=cash_floor_days, fix_lines=fix_lines, fix_animals=fix_animals,"""
assert old_rec in s; s = s.replace(old_rec, new_rec)
open(p, 'w', encoding='utf-8').write(s)
print('patched daily_lp: fix_lines/fix_animals')
