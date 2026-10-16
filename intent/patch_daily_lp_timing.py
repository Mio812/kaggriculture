# -*- coding: utf-8 -*-
# ceiling_lab/daily_lp.py animal_profile 的到货时点按引擎对齐(0914):
#   肥:夜里必产, 次日 h0 可收、上午入仓即可当天卖 ⇒ 记入前一天末(prod[d-1]), 原 prod[d] 晚一天;
#   奶/毛/蛋:日终结算到 yield_units, 次日收获当天可卖 ⇒ 记入 prod[d](原 prod[d+1] 晚一天)。HARVEST 动作仍记在 d+1。
#   证据:固定路线开局(瓜 12 麦 7 牛 2 羊 2)在原模型下 d1 现金不可行(sellavail_FERTILIZER_d1 缺 0.37), 真实路线 d1 就靠卖 3 肥买饲料。
p = '/mnt/d/kaggle/kaggriculture/ceiling_lab/daily_lp.py'
s = open(p, encoding='utf-8').read()
old1 = """        if d >= place_day + 1:
            prod.setdefault(d, {})["FERTILIZER"] = 1
"""
new1 = """        if d >= place_day + 1:
            prod.setdefault(d - 1, {})["FERTILIZER"] = prod.get(d - 1, {}).get("FERTILIZER", 0) + 1   # 0914:夜产次日可卖(上午入仓)
"""
assert old1 in s; s = s.replace(old1, new1)
old2 = """            if d + 1 < NDAY:
                prod.setdefault(d + 1, {})[item] = prod.get(d + 1, {}).get(item, 0) + y
                hours[d + 1] = hours.get(d + 1, 0) + 1.0   # the HARVEST action
                total += y
"""
new2 = """            if d + 1 < NDAY:
                prod.setdefault(d, {})[item] = prod.get(d, {}).get(item, 0) + y      # 0914:日终结算, 次日收获当天可卖 ⇒ 记入 d 末
                hours[d + 1] = hours.get(d + 1, 0) + 1.0   # the HARVEST action
                total += y
"""
assert old2 in s; s = s.replace(old2, new2)
open(p, 'w', encoding='utf-8').write(s)
print('patched daily_lp timing')
