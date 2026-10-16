# -*- coding: utf-8 -*-
# 0914u:① 浇水价值修正 —— 窗口外/非事件日的浇水价值 0(原来按作物价计, 天天浇会把 CARE 挤掉);
#        ② 畜群优先(VX_ANIMALS_FIRST=1)—— 装箱后把每个单位队列里的畜群操作挪到最前(畜栏都在仓核辐条上, 不多走路;估计误差落到队尾的低值浇水上,
#           而不是 CARE/COLLECT;肥也在上午就入仓)。单局账:CARE 349/425、COLLECT 301/425 的缺口 = 奶 −92、肥 −110。
p = '/mnt/d/kaggle/kaggriculture/dev_vX1.py'
s = open(p, encoding='utf-8').read()
old1 = """            elif op == 'WATER':
                if pl is None or age <= 0 or pl['dry'] >= 1 or tile in harvest:
                    out.append((1e9, True))                         # 种植日 / 保命 / 收前浇满:必做
                else:
                    out.append((_pxn(pl['crop']) * (2.0 if pl['fert'] >= day else 1.0), False))   # 窗口/事件日浇水 = +1(施肥 +2)件"""
new1 = """            elif op == 'WATER':
                if pl is None or age <= 0 or pl['dry'] >= 1 or tile in harvest:
                    out.append((1e9, True))                         # 种植日 / 保命 / 收前浇满:必做
                else:
                    _inw = bool(c) and (not c['ongoing']) and ((c['myd'] + 1) // 2 <= age <= c['myd'])
                    _evt = bool(c) and c['ongoing'] and age >= c['fyd'] - 1 and (age - (c['fyd'] - 1)) % max(1, c['interval']) == 0
                    if _inw or _evt:
                        out.append((_pxn(pl['crop']) * (2.0 if pl['fert'] >= day else 1.0), False))   # 窗口/事件日浇水 = +1(施肥 +2)件
                    else:
                        out.append((0.0, False))                    # 0914u:窗口外浇水没有产量意义, 只是填空"""
assert old1 in s; s = s.replace(old1, new1)
old2 = """    budget_u = {i: cap_u[i] - used[i] for i in range(n_units)}
"""
new2 = """    if ANIMALS_FIRST:                                               # 0914u:畜群操作挪到队首
        for i in range(n_units):
            q = queues[i]
            an = [(op, t) for op, t in q if t in animals or op in ('FEED', 'CARE', 'COLLECT_FERTILIZER') or (op == 'HARVEST' and t in animals)]
            rest = [(op, t) for op, t in q if not (t in animals or op in ('FEED', 'CARE', 'COLLECT_FERTILIZER') or (op == 'HARVEST' and t in animals))]
            queues[i] = an + rest
    budget_u = {i: cap_u[i] - used[i] for i in range(n_units)}
"""
assert old2 in s; s = s.replace(old2, new2)
old3 = """FILL = os.environ.get('VX_FILL', '0') == '1'                 # 空闲步数就近填可选操作(0914s)"""
new3 = """FILL = os.environ.get('VX_FILL', '0') == '1'                 # 空闲步数就近填可选操作(0914s)
ANIMALS_FIRST = os.environ.get('VX_ANIMALS_FIRST', '0') == '1'   # 畜群操作队首(0914u)"""
assert old3 in s; s = s.replace(old3, new3)
open(p, 'w', encoding='utf-8').write(s)
print('patched OK')
