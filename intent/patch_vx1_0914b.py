# -*- coding: utf-8 -*-
# 0914b 补丁(变体 D):① 圈存 = 明日雇工费 + 明日口粮市价(state 派生, 取代写死的 50);② 携肥/携货的单位收工回仓(肥当天上市, 明早 h0 才有钱雇工的死亡谷);③ 日中补料扣掉今日预期麦收。
p = '/mnt/d/kaggle/kaggriculture/dev_vX1.py'
s = open(p, encoding='utf-8').read()

old1 = """    reserve = 50 + sum(_fib(k) for k in range(int(p_next['hires'])))          # P2 圈存 = 明日雇工费 + 兜底 50(路线 d1-d9 手里只留 30-1200)
"""
new1 = """    reserve = 50 + sum(_fib(k) for k in range(int(p_next['hires'])))          # P2 圈存 = 明日雇工费 + 兜底 50(路线 d1-d9 手里只留 30-1200)
    if FEED_MODE == 'today':
        _nf = len(animals) + sum(shed.get(k, 0) for k in ANIMAL) + sum(need_a.values())
        reserve = 20 + sum(_fib(k) for k in range(int(p_next['hires']))) + _nf * wheat_px * 1.15     # 0914b:圈存 = 明日雇工费 + 明日口粮市价(B 变体 d1 $6 ⇒ 雇不起人、浇不了水, 瓜全死)
"""
assert old1 in s; s = s.replace(old1, new1)

old2 = """        if any(op == 'HARVEST' for op, _t in q) and budget_u[i] >= _ring(pos_u[i]) + 1:
            q.append(('DROP', None))                                 # 日内回仓, 当天就能卖
"""
new2 = """        if any(op in ('HARVEST', 'COLLECT_FERTILIZER') for op, _t in q) and budget_u[i] >= _ring(pos_u[i]) + 1:
            q.append(('DROP', None))                                 # 日内回仓, 当天就能卖(0914b:携肥也回仓 —— 肥次日才上市 = h0 雇工钱不在手里)
"""
assert old2 in s; s = s.replace(old2, new2)

old3 = """    short = max(0, n_anim + 1 - shed.get('WHEAT', 0) - int(S.get('feed_today', 0)))
"""
new3 = """    _hands_wheat = sum(int((inv or {}).get('WHEAT', 0) or 0) for inv in (pv.get('inventories') or []))
    _exp_wheat = max(0, int(S.get('wheat_harvest_today', 0)) - _hands_wheat) if FEED_MODE == 'today' else 0
    short = max(0, n_anim + 1 - shed.get('WHEAT', 0) - int(S.get('feed_today', 0)) - _exp_wheat)   # 0914b:今日预期麦收抵扣(自种 25 格时不必再买 $43 的麦)
"""
assert old3 in s; s = s.replace(old3, new3)

old4 = """    unmet = sum(ANIMAL[k][1] * v for k, v in need_a.items()) + sum(CROPS[c]['seed'] * v for c, v in deficit.items())
"""
new4 = """    unmet = sum(ANIMAL[k][1] * v for k, v in need_a.items()) + sum(CROPS[c]['seed'] * v for c, v in deficit.items())
    S['wheat_harvest_today'] = sum(plots[t]['y'] + (1 if (day - plots[t]['pd']) >= 2 else 0) for t in harvest if t in plots and plots[t]['crop'] == 'WHEAT')
"""
assert old4 in s; s = s.replace(old4, new4)
open(p, 'w', encoding='utf-8').write(s)
print('patched OK')
