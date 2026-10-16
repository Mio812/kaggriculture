# -*- coding: utf-8 -*-
# 0914 现金刀锋补丁(自研, 引擎逐单位锁步机制直证 + 天梯回放 108793594/108716203/108704786 解剖):
#   ① VT7_OPEN = pump(路线原样 13/30/卖30;卖13/买5) | buy5(step0 只买 5 麦, step1 去掉麦单;对 23 种真实开局 d0h23 恒 $22, 0 拒雇)
#                | shiji(13/10/卖30:寄生标准泵, 把标准泵对手推到 $0 拒雇;自身对 43/卖20/卖22 开局 $2 有风险)
#   ② VT7_CASH_GUARD = 1:钱 < CASH_GUARD_MAX 时, 本步采购若使 (钱 + 本步卖单 − 本步采购) < 下一 h0 雇工费 + 缓冲, 按最低价值先删本步可弃采购
#      (麦种 → 萝卜种 → 买肥 → 瓜/莓/番茄种), 永不删 HIRE / BUY_ANIMAL / 买麦(口粮) / BUY_LAND;引擎本来会拒最后到的单(常是雇工), 这里改成拒最不值钱的。
import ast, re
p = 'D:/kaggle/kaggriculture/dev_vT7.py'; s = open(p, encoding='utf-8').read()
assert 'VT7_OPEN' not in s
old = "SHED_GUARD = os.environ.get('VT7_SHED_GUARD', '0') == '1'"
i = s.index(old)
new_block = '''OPEN = os.environ.get('VT7_OPEN', 'pump')                      # 外壳⑤(0914):开局麦单 pump=路线原样 | buy5 | shiji(见 intent/opening_matrix.py)
CASH_GUARD = os.environ.get('VT7_CASH_GUARD', '0') == '1'    # 外壳⑥(0914):低现金时按价值删本步可弃采购, 保住下一 h0 雇工费(天梯 3 局因 $4 雇工被拒而畜群出逃)
CASH_GUARD_MAX = float(os.environ.get('VT7_CASH_GUARD_MAX', '600'))
CASH_GUARD_BUF = float(os.environ.get('VT7_CASH_GUARD_BUF', '5'))
_SEED_PRICE = {'WHEAT': 10, 'CARROT': 20, 'TOMATO': 50, 'STRAWBERRY': 100, 'MELON': 80}
_ANIMAL_PRICE = {'GOOSE': 300, 'COW': 400, 'SHEEP': 500}
_FIB = [1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89, 144, 233, 377, 610, 987]
_PUMP0 = [['BUY_PRODUCT', 'WHEAT', 13], ['BUY_PRODUCT', 'WHEAT', 30], ['SELL', 'WHEAT', 30]]


def _open_shell(step, mkt):
    if OPEN == 'pump' or step > 1:
        return mkt
    wheat = lambda m: m and len(m) > 2 and m[1] == 'WHEAT' and m[0] in ('BUY_PRODUCT', 'SELL')
    if step == 0:
        if [list(m) for m in mkt] != _PUMP0:            # 只替换标准泵开局(所有基路线 step0 相同)
            return mkt
        rest = [m for m in mkt if not wheat(m)]
        if OPEN == 'buy5':
            return [['BUY_PRODUCT', 'WHEAT', 5]] + rest
        if OPEN == 'shiji':
            return [['BUY_PRODUCT', 'WHEAT', 13], ['BUY_PRODUCT', 'WHEAT', 10], ['SELL', 'WHEAT', 30]] + rest
        return mkt
    if OPEN == 'buy5':                                   # step1:去掉 卖13/买5(库存已是 5)
        return [m for m in mkt if not wheat(m)]
    return mkt


def _cash_guard(obs, T, step, mkt):
    pl = int(obs.get('player', 0)); farm = (obs.get('farms') or [{}])[pl]
    money = float(farm.get('money', 0) or 0)
    if money >= CASH_GUARD_MAX:
        return mkt
    prices = (obs.get('market') or {}).get('prices') or {}
    shed = {k: int(v or 0) for k, v in (((obs.get('private') or {}).get('shed')) or {}).items()}
    quads = len(farm.get('unlocked_quadrants') or [])
    hires_today = int(farm.get('hires_today', 0) or 0)

    def cost(m, k_hire):
        if not m: return 0.0
        op = m[0]
        if op == 'HIRE': return float(_FIB[min(hires_today + k_hire, len(_FIB) - 1)])
        if op == 'BUY_LAND': return {1: 1000.0, 2: 2000.0, 3: 4000.0}.get(quads, 4000.0)
        if len(m) < 3: return 0.0
        n = int(m[2] or 0)
        if op == 'BUY_ANIMAL': return _ANIMAL_PRICE.get(m[1], 500) * n
        if op == 'BUY_SEED': return _SEED_PRICE.get(m[1], 100) * n
        if op == 'BUY_PRODUCT': return float(prices.get(m[1], 0) or 0) * n * 1.03
        if op == 'SELL': return -float(prices.get(m[1], 0) or 0) * min(n, shed.get(m[1], 0)) * 0.97
        return 0.0
    # 储备:到下一个 h0(含)为止路线里的 HIRE 费
    nxt = step + 1; end = ((step // 24) + 1) * 24
    reserve = CASH_GUARD_BUF; k = 0
    for t in range(nxt, min(end + 1, len(T))):
        ht = 0 if t % 24 == 0 else hires_today
        for m in (T[t].get('market') or []):
            if m and m[0] == 'HIRE':
                reserve += _FIB[min(ht + k, len(_FIB) - 1)]; k += 1
        if t % 24 == 0: break
    kh = 0; total = 0.0
    for m in mkt:
        total += cost(m, kh)
        if m and m[0] == 'HIRE': kh += 1
    if money - total >= reserve:
        return mkt
    rank = {('BUY_SEED', 'WHEAT'): 0, ('BUY_SEED', 'CARROT'): 1, ('BUY_PRODUCT', 'FERTILIZER'): 2, ('BUY_SEED', 'MELON'): 3, ('BUY_SEED', 'STRAWBERRY'): 3, ('BUY_SEED', 'TOMATO'): 3}
    cand = sorted([i for i, m in enumerate(mkt) if m and len(m) > 2 and (m[0], m[1]) in rank], key=lambda i: (rank[(mkt[i][0], mkt[i][1])], -cost(mkt[i], 0)))
    drop = set()
    for i in cand:
        if money - total >= reserve: break
        total -= cost(mkt[i], 0); drop.add(i)
    if drop:
        _state['cg_hits'] = _state.get('cg_hits', 0) + len(drop)
        return [m for i, m in enumerate(mkt) if i not in drop]
    return mkt


'''
s = s[:i] + new_block + s[i:]
# 接入 agent():开局壳在路线单取出后立刻;现金闸放在所有壳之后(最后一道)
old2 = "    mkt = [list(m) for m in (a.get('market') or [])]\n    hands_out = [list(h) for h in (a.get('hands') or [])]\n"
new2 = "    mkt = [list(m) for m in (a.get('market') or [])]\n    if OPEN != 'pump' and step <= 1:\n        mkt = _open_shell(step, mkt)\n    hands_out = [list(h) for h in (a.get('hands') or [])]\n"
assert old2 in s; s = s.replace(old2, new2)
old3 = "    farmer_out = list(a.get('farmer') or ['PASS'])\n    if ECO and step >= 144:\n"
new3 = "    if CASH_GUARD:\n        try:\n            mkt = _cash_guard(obs, T, step, mkt)\n        except Exception:\n            pass\n    farmer_out = list(a.get('farmer') or ['PASS'])\n    if ECO and step >= 144:\n"
assert old3 in s; s = s.replace(old3, new3)
ast.parse(s); assert re.findall(r"^def (\w+)", s, re.M)[-1] == 'agent'
open(p, 'w', encoding='utf-8').write(s); print('dev_vT7: OPEN + CASH_GUARD added')
q = 'D:/kaggle/kaggriculture/tools/pack_vt7.py'; t = open(q, encoding='utf-8').read()
old4 = "    elif ln.startswith(\"SHED_GUARD = os.environ.get('VT7_SHED_GUARD'\"):\n"
new4 = ("    elif ln.startswith(\"OPEN = os.environ.get('VT7_OPEN'\"):\n        out.append('OPEN = %r' % flags.get('OPEN', 'pump'))\n"
        "    elif ln.startswith(\"CASH_GUARD = os.environ.get('VT7_CASH_GUARD'\"):\n        out.append('CASH_GUARD = %s' % ('True' if flags.get('CASH_GUARD', '0') == '1' else 'False'))\n"
        "    elif ln.startswith(\"CASH_GUARD_MAX = float(os.environ.get('VT7_CASH_GUARD_MAX'\"):\n        out.append('CASH_GUARD_MAX = %.1f' % float(flags.get('CASH_GUARD_MAX', '600')))\n"
        "    elif ln.startswith(\"CASH_GUARD_BUF = float(os.environ.get('VT7_CASH_GUARD_BUF'\"):\n        out.append('CASH_GUARD_BUF = %.1f' % float(flags.get('CASH_GUARD_BUF', '5')))\n" + old4)
assert old4 in t; t = t.replace(old4, new4); ast.parse(t); open(q, 'w', encoding='utf-8').write(t); print('packer: OPEN/CASH_GUARD')
