# -*- coding: utf-8 -*-
# 0914 现金闸 v2:v1(只看本步 vs 下一 h0 雇工费, 不计当日后续卖单)在正常局也触发 ⇒ 池尺 33/42(vT7k 38/42), 判死。
#   v2:窗口 = 本步..下一个 h0(含);投影 = 钱 − 窗口内采购(含雇工 fib)+ 0.9×窗口内卖单(现价);投影 < BUF 才动手,
#       按价值序(买肥 → 麦种 → 萝卜种 → 番茄/莓/瓜种)在整个窗口里挑最便宜的可弃采购直到投影 ≥ BUF, 只删落在本步的;永不删雇工/畜/买麦/地。
#   正常局路线的卖单与采购自洽 ⇒ 投影 ≥ 0 ⇒ 不触发(镜像应全平);寄生开局把 d0 计划压到 −$24 时, 删 3 张麦种($30)保住 d1 雇工($4)。
import ast, re
p = 'D:/kaggle/kaggriculture/dev_vT7.py'; s = open(p, encoding='utf-8').read()
i = s.index('def _cash_guard(obs, T, step, mkt):'); j = s.index('\n\n\n', i)
new = '''def _cash_guard(obs, T, step, mkt):
    pl = int(obs.get('player', 0)); farm = (obs.get('farms') or [{}])[pl]
    money = float(farm.get('money', 0) or 0)
    if money >= CASH_GUARD_MAX:
        return mkt
    prices = (obs.get('market') or {}).get('prices') or {}
    quads = len(farm.get('unlocked_quadrants') or [])
    hires_today = int(farm.get('hires_today', 0) or 0)
    rank = {('BUY_PRODUCT', 'FERTILIZER'): 0, ('BUY_SEED', 'WHEAT'): 1, ('BUY_SEED', 'CARROT'): 2, ('BUY_SEED', 'TOMATO'): 3, ('BUY_SEED', 'STRAWBERRY'): 3, ('BUY_SEED', 'MELON'): 4}

    def cost(m, k_hire, ht):
        if not m: return 0.0
        op = m[0]
        if op == 'HIRE': return float(_FIB[min(ht + k_hire, len(_FIB) - 1)])
        if op == 'BUY_LAND': return {1: 1000.0, 2: 2000.0, 3: 4000.0}.get(quads, 4000.0)
        if len(m) < 3: return 0.0
        n = int(m[2] or 0)
        if op == 'BUY_ANIMAL': return _ANIMAL_PRICE.get(m[1], 500) * n
        if op == 'BUY_SEED': return _SEED_PRICE.get(m[1], 100) * n
        if op == 'BUY_PRODUCT': return float(prices.get(m[1], 0) or 0) * n * 1.03
        if op == 'SELL': return -float(prices.get(m[1], 0) or 0) * n * 0.9
        return 0.0
    end = ((step // 24) + 1) * 24                       # 下一个 h0(含)
    proj = money; items = []                            # (rank, cost, t, idx)
    for t in range(step, min(end + 1, len(T))):
        orders = mkt if t == step else (T[t].get('market') or [])
        ht = 0 if (t % 24 == 0 and t != step) else hires_today; kh = 0
        for idx, m in enumerate(orders):
            c = cost(m, kh, ht)
            if m and m[0] == 'HIRE': kh += 1
            proj -= c
            if m and len(m) > 2 and (m[0], m[1]) in rank and c > 0:
                items.append((rank[(m[0], m[1])], c, t, idx))
        if t % 24 == 0 and t != step: break
    if proj >= CASH_GUARD_BUF:
        return mkt
    items.sort(key=lambda x: (x[0], x[2], x[1]))
    drop_now = set()
    for r, c, t, idx in items:
        if proj >= CASH_GUARD_BUF: break
        proj += c
        if t == step: drop_now.add(idx)
    if drop_now:
        _state['cg_hits'] = _state.get('cg_hits', 0) + len(drop_now)
        _state.setdefault('cg_log', []).append((step, [mkt[i] for i in sorted(drop_now)]))
        return [m for i, m in enumerate(mkt) if i not in drop_now]
    return mkt'''
s = s[:i] + new + s[j:]
s = s.replace("CASH_GUARD_BUF = float(os.environ.get('VT7_CASH_GUARD_BUF', '5'))", "CASH_GUARD_BUF = float(os.environ.get('VT7_CASH_GUARD_BUF', '2'))")
ast.parse(s); assert re.findall(r"^def (\w+)", s, re.M)[-1] == 'agent'
open(p, 'w', encoding='utf-8').write(s); print('cash guard v2 installed')
q = 'D:/kaggle/kaggriculture/tools/pack_vt7.py'; t = open(q, encoding='utf-8').read()
t = t.replace("out.append('CASH_GUARD_BUF = %.1f' % float(flags.get('CASH_GUARD_BUF', '5')))", "out.append('CASH_GUARD_BUF = %.1f' % float(flags.get('CASH_GUARD_BUF', '2')))")
ast.parse(t); open(q, 'w', encoding='utf-8').write(t); print('packer buf default 2')
