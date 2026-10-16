# -*- coding: utf-8 -*-
# ceiling_lab/daily_lp.py:cash_floor 只对前 cash_floor_days 天生效(开局现金卡在 $3000 边缘时给执行器留出口粮/圈存的余量, 后期不占用现金)。
p = '/mnt/d/kaggle/kaggriculture/ceiling_lab/daily_lp.py'
s = open(p, encoding='utf-8').read()
old_sig = """                viol_only=False, safe=False, verbose=False, land_fix=None, fix_days=None, cash_floor=0.0):"""
new_sig = """                viol_only=False, safe=False, verbose=False, land_fix=None, fix_days=None, cash_floor=0.0, cash_floor_days=99):"""
assert old_sig in s; s = s.replace(old_sig, new_sig)
old_cash = """        rhs[_ti['cash_d%d' % t]] += float(cash0) - float(cash_floor)
"""
new_cash = """        rhs[_ti['cash_d%d' % t]] += float(cash0) - (float(cash_floor) if t <= cash_floor_days else 0.0)
"""
assert old_cash in s; s = s.replace(old_cash, new_cash)
old_rec = """land_fix=land_fix, fix_days=fix_days, cash_floor=cash_floor,"""
new_rec = """land_fix=land_fix, fix_days=fix_days, cash_floor=cash_floor, cash_floor_days=cash_floor_days,"""
assert old_rec in s; s = s.replace(old_rec, new_rec)
open(p, 'w', encoding='utf-8').write(s)
print('patched daily_lp: cash_floor_days')
