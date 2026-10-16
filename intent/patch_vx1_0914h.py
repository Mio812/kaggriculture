# -*- coding: utf-8 -*-
# 0914h:上午入仓(VX_MDROP=1)—— 单位在队列中途携带 ≥ MDROP_K 件(肥/收获)且离仓核 ≤ 2 环、后面还有活时, 插一次 DROP 回仓再继续。
#   证据(Zhongyi 局 d1-d3 逐时账):肥在 h3-h12 收, 队尾 h18-h23 才 DROP ⇒ 当天的钱晚上才到, h0-h3 的采购(种子/畜)用不上 ⇒ 计划整体晚一天;Majkel 179 次入仓集中上午。
p = '/mnt/d/kaggle/kaggriculture/dev_vX1.py'
s = open(p, encoding='utf-8').read()
old = """        if any(op in ('HARVEST', 'COLLECT_FERTILIZER') for op, _t in q) and budget_u[i] >= _ring(pos_u[i]) + 1:
            q.append(('DROP', None))                                 # 日内回仓, 当天就能卖(0914b:携肥也回仓 —— 肥次日才上市 = h0 雇工钱不在手里)
"""
new = """        if MDROP and budget_u[i] >= 4:
            carry = 0; ins = None
            for k, (op, t) in enumerate(q):
                if op in ('HARVEST', 'COLLECT_FERTILIZER'):
                    carry += 1
                if carry >= MDROP_K and t is not None and _ring(t) <= 2 and (len(q) - 1 - k) >= 4 and not any(o2 == 'DROP' for o2, _ in q[:k]):
                    ins = k
                    break
            if ins is not None:
                q.insert(ins + 1, ('DROP', None))                    # 0914h:上午入仓, 钱中午到账
                budget_u[i] -= 2 * _ring(q[ins][1]) + 1
        if any(op in ('HARVEST', 'COLLECT_FERTILIZER') for op, _t in q) and budget_u[i] >= _ring(pos_u[i]) + 1:
            q.append(('DROP', None))                                 # 日内回仓, 当天就能卖(0914b:携肥也回仓 —— 肥次日才上市 = h0 雇工钱不在手里)
"""
assert old in s; s = s.replace(old, new)
old2 = """SELL_SCARCE = os.environ.get('VX_SCARCE', '0') == '1'    # 稀缺侧品种盈余全卖(0914c S1)"""
new2 = """SELL_SCARCE = os.environ.get('VX_SCARCE', '0') == '1'    # 稀缺侧品种盈余全卖(0914c S1)
MDROP = os.environ.get('VX_MDROP', '0') == '1'           # 上午入仓(0914h)
MDROP_K = int(os.environ.get('VX_MDROP_K', '3'))"""
assert old2 in s; s = s.replace(old2, new2)
open(p, 'w', encoding='utf-8').write(s)
print('patched OK')
