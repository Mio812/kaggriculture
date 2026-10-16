# -*- coding: utf-8 -*-
# 0914v:按需加雇(VX_HIRE_FLEX=1)—— 装箱装不下、且装不下的操作价值 > 下一名雇工的当日工钱、现金也够时, 多雇一人再装(最多到 16 人)。
#   证据:d21-d27 每天 81-101 组, 丢 6-22 组, CARE/COLLECT 被裁 ⇒ 奶 −92 肥 −110;12 人是路线的中位, 不是我们工作量的需要;第 13 人 $144/天 换 ~21 步 ≈ 9 次 CARE(≈ $600+)。
p = '/mnt/d/kaggle/kaggriculture/dev_vX1.py'
s = open(p, encoding='utf-8').read()

# ① 雇工单改到派工之后再拼(n_h 可能被加雇改变)
old1 = """    # P2 雇工(排到最前:每步最多 10 张市场单, 雇工被挤掉 = 当天产能直接少一截)
    orders = [['HIRE']] * n_h + orders
"""
new1 = """    # P2 雇工(排到最前:每步最多 10 张市场单, 雇工被挤掉 = 当天产能直接少一截)—— 0914v:挪到派工之后拼(按需加雇会改 n_h)
"""
assert old1 in s; s = s.replace(old1, new1)

old2 = """    queues, used, pos_u, wheat_u, fert_u, unplaced = pack(line, tot)
    if PACKTRIM and unplaced:                                       # 0914q:装不下的步数 = 真缺口, 按价值裁那么多再装(最多 3 轮)"""
new2 = """    queues, used, pos_u, wheat_u, fert_u, unplaced = pack(line, tot)
    if HIRE_FLEX:
        while unplaced and n_h < 16:
            marg = _fib(n_h)                                        # 第 n_h+1 名雇工的当日工钱
            val = sum(v for g in unplaced for v, m in op_values(g) if v < 1e8) + sum(1e3 for g in unplaced for v, m in op_values(g) if v >= 1e8)
            if budget < marg or val <= marg:
                break
            n_h += 1; budget -= marg; n_units += 1
            cap_u[n_units - 1] = STEP_BUDGET + 1 - SLACK
            queues, used, pos_u, wheat_u, fert_u, unplaced = pack(line, tot)
    if PACKTRIM and unplaced:                                       # 0914q:装不下的步数 = 真缺口, 按价值裁那么多再装(最多 3 轮)"""
assert old2 in s; s = s.replace(old2, new2)

old3 = """    if ANIMALS_FIRST:                                               # 0914u:畜群操作挪到队首"""
new3 = """    orders = [['HIRE']] * n_h + orders                              # 0914v:雇工单在此拼(n_h 已定)
    if ANIMALS_FIRST:                                               # 0914u:畜群操作挪到队首"""
assert old3 in s; s = s.replace(old3, new3)

old4 = """ANIMALS_FIRST = os.environ.get('VX_ANIMALS_FIRST', '0') == '1'   # 畜群操作队首(0914u)"""
new4 = """ANIMALS_FIRST = os.environ.get('VX_ANIMALS_FIRST', '0') == '1'   # 畜群操作队首(0914u)
HIRE_FLEX = os.environ.get('VX_HIRE_FLEX', '0') == '1'           # 按需加雇(0914v)"""
assert old4 in s; s = s.replace(old4, new4)
open(p, 'w', encoding='utf-8').write(s)
print('patched OK')
