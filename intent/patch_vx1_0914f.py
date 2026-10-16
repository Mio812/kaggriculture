# -*- coding: utf-8 -*-
# 0914f:派工超载时按「操作的当前状态价值」裁剪, 取代固定优先级(畜 0 > 浇 1 > 收 2 > 种 3)。
#   证据(Meng 局, LP 重解):32 头畜把全部工时吃光, 种植整天被丢 ⇒ d12 起农场零作物;而后期羊毛 $1 的 CARE、肥 $6 的 COLLECT 却天天做。
#   价值 = 当前市价 × 增量件数(CARE +1 件产品 / COLLECT 1 肥 / 窗口浇水 +1 件 / 事件日浇水 +1 莓 / 施肥 +2 件 − 肥价 / 种植 = 预期件数×价 − 种子);
#   必做:FEED、保命浇水、种植日浇水、放畜链、濒死作物收获、收获(有货即收)。
p = '/mnt/d/kaggle/kaggriculture/dev_vX1.py'
s = open(p, encoding='utf-8').read()
old = """    keep = sorted(groups, key=prio)
    dropped = 0
    line, tot = line_cost(keep)
    capacity = sum(cap_u.values()) - 2 * n_units          # 每单位取料步(麦/肥)上限 2
    while keep and tot > capacity:
        keep.pop(); dropped += 1
        line, tot = line_cost(keep)
"""
new = """    _pxn = lambda it: float(mkt_price(it, int(_inv.get(it, MARKET[it][1]) or MARKET[it][1])))
    _PRODUCT = {'COW': 'MILK', 'SHEEP': 'WOOL', 'GOOSE': 'EGG'}
    _EXP_UNITS = {'WHEAT': 4.0, 'CARROT': 3.0, 'MELON': 6.0, 'STRAWBERRY': 4.0, 'TOMATO': 4.0}
    def op_values(g):
        \"\"\"每个 op 的 (value, must)。\"\"\"
        tile, ops = g[0], g[1]
        out = []
        if g[3]:                                                   # 畜群组 / 放畜链
            if any(op.startswith(chr(80) + 'ICKUP_ANIMAL') for op in ops):
                return [(1e9, True)] * len(ops)
            a = animals.get(tile) or {}
            prod = _PRODUCT.get(a.get('kind', ''), 'MILK')
            for op in ops:
                if op == 'FEED':
                    out.append((1e9, True))
                elif op == 'CARE':
                    out.append((_pxn(prod) if day <= 27 else 0.0, False))
                elif op == 'COLLECT_FERTILIZER':
                    out.append((_pxn('FERTILIZER'), False))
                elif op == 'HARVEST':
                    out.append((a.get('y', 1) * _pxn(prod), True))
                else:
                    out.append((1e9, True))
            return out
        pl = plots.get(tile)
        c = CROPS.get(pl['crop']) if pl else None
        age = (day - pl['pd']) if pl else 0
        for op in ops:
            if op.startswith('PLANT:'):
                crop = op.split(':', 1)[1]
                out.append((max(1.0, _EXP_UNITS.get(crop, 3.0) * _pxn(crop) - CROPS[crop]['seed']), False))
            elif op == 'WATER':
                if pl is None or age <= 0 or pl['dry'] >= 1 or tile in harvest:
                    out.append((1e9, True))                         # 种植日 / 保命 / 收前浇满:必做
                else:
                    out.append((_pxn(pl['crop']) * (2.0 if pl['fert'] >= day else 1.0), False))   # 窗口/事件日浇水 = +1(施肥 +2)件
            elif op == 'HARVEST':
                out.append((max(1.0, (pl['y'] if pl else 1) * _pxn(pl['crop'] if pl else 'WHEAT')), True))
            elif op == 'FERTILIZE':
                out.append((2.0 * _pxn(pl['crop'] if pl else 'WHEAT') - _pxn('FERTILIZER'), False))
            elif op == 'DIG':
                out.append((0.0, False))
            else:
                out.append((1e9, True))
        return out
    keep = [g for g in groups]
    dropped = 0
    line, tot = line_cost(keep)
    capacity = sum(cap_u.values()) - 2 * n_units          # 每单位取料步(麦/肥)上限 2
    if tot > capacity:
        vals = {}
        trims = []
        for gi, g in enumerate(keep):
            ov = op_values(g)
            vals[gi] = ov
            for oi, (v, must) in enumerate(ov):
                if not must:
                    trims.append((v, gi, oi))
        trims.sort()
        removed = collections.defaultdict(set)
        for v, gi, oi in trims:
            if tot <= capacity:
                break
            removed[gi].add(oi); tot -= 1
        if removed:
            new_keep = []
            for gi, g in enumerate(keep):
                if gi in removed:
                    ops = [op for oi, op in enumerate(g[1]) if oi not in removed[gi]]
                    if not ops:
                        dropped += 1
                        continue
                    g = (g[0], ops, g[2], g[3], g[4], (0 if 'FERTILIZE' in [g[1][oi] for oi in removed[gi]] else g[5]))
                new_keep.append(g)
            keep = new_keep
            line, tot = line_cost(keep)
        if tot > capacity:                                          # 还超:整组按总价值从低到高丢(必做组不丢)
            gv = []
            for gi, g in enumerate(keep):
                ov = op_values(g)
                if any(m for _v, m in ov):
                    gv.append((1e12, gi))
                else:
                    gv.append((sum(v for v, _m in ov), gi))
            gv.sort()
            drop = set()
            for v, gi in gv:
                if tot <= capacity or v >= 1e12:
                    break
                drop.add(gi); dropped += 1
                tot -= len(keep[gi][1]) + 2
            keep = [g for gi, g in enumerate(keep) if gi not in drop]
            line, tot = line_cost(keep)
"""
assert old in s; s = s.replace(old, new)
open(p, 'w', encoding='utf-8').write(s)
print('patched OK')
