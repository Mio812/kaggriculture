# -*- coding: utf-8 -*-
# 0914o(C 线第一刀:钱到手当天就变成地里的东西):
#   ① 日中买到的种子/畜, 立刻派给空闲单位去种/去放(原来要等明天 h0, 路线是当小时就种);
#   ② dump 卖法也保留施肥用肥(fert_reserve), 不再把投入品卖掉。
# env: VX_MIDDAY_JOBS=1(默认 0)
p = '/mnt/d/kaggle/kaggriculture/dev_vX1.py'
s = open(p, encoding='utf-8').read()

old1 = """        if item == 'WHEAT' and not dump:
            have -= int(S.get('wheat_reserve', 4))
        if have <= 0:
            continue
        if dump or not FLOOR_ON:"""
new1 = """        if item == 'WHEAT' and not dump:
            have -= int(S.get('wheat_reserve', 4))
        if item == 'FERTILIZER' and not dump:
            have -= int(S.get('fert_reserve', 0))                # 0914o:dump 卖法也留施肥用肥
        if have <= 0:
            continue
        if dump or not FLOOR_ON:"""
assert old1 in s; s = s.replace(old1, new1)

old2 = """    elif 2 <= hour <= 22:                                  # 路线的采购贯穿全天(收入当天就花:d2/d3 h16-17 买牛, d5 h3/h11/h21 买莓种)
        try:
            orders = midday_buys(obs, day)
        except Exception:
            if os.environ.get('VX_RAISE'):
                raise
"""
new2 = """    elif 2 <= hour <= 22:                                  # 路线的采购贯穿全天(收入当天就花:d2/d3 h16-17 买牛, d5 h3/h11/h21 买莓种)
        try:
            orders = midday_buys(obs, day)
            if MIDDAY_JOBS and orders:
                _midday_jobs(obs, day, hour, orders)
        except Exception:
            if os.environ.get('VX_RAISE'):
                raise
"""
assert old2 in s; s = s.replace(old2, new2)

old3 = """def _note_sells(orders):"""
new3 = """def _midday_jobs(obs, day, hour, orders):
    \"\"\"日中买到的种子/畜 → 立刻派给最空闲的单位(路线:买的那个小时就种;我们原来等到明天 h0, 下午全在空转)。\"\"\"
    p_idx = int(obs.get('player', 0))
    farm = obs['farms'][p_idx]
    tiles = farm['tiles']
    taken = S.setdefault('midday_taken', set())
    if S.get('midday_day') != day:
        taken.clear(); S['midday_day'] = day
    for q in S.get('queues', {}).values():
        for _op, t in q:
            if t is not None:
                taken.add(t)
    free, weeds, structs = [], set(), {}
    for y, row in enumerate(tiles):
        for x, t in enumerate(row):
            tile = (x, y)
            if t == 'LOCKED' or tile in taken or (not CORE_OK and tile in CORE):
                continue
            if t is None:
                free.append(tile)
            elif isinstance(t, dict):
                k = t.get('kind')
                if k == 'WEED':
                    free.append(tile); weeds.add(tile)
                elif k in ('PASTURE', 'COOP') and not t.get('animal'):
                    structs[tile] = k
    free.sort(key=lambda t: (_ring(t), t in CORE, t[1], t[0]))
    units = [tuple(farm.get('farmer') or (4, 4))] + [tuple(h) for h in (farm.get('hands') or [])]
    queues = S.get('queues', {})
    left = 23 - hour                                            # 到 h23 还能做的步数
    def pick_unit(tile, n_ops):
        best = None
        for i, pos in enumerate(units):
            q = queues.setdefault(i, [])
            cost = len(q) + _dist(pos, tile) + n_ops
            if cost <= left and (best is None or len(q) < best[1]):
                best = (i, len(q))
        return best[0] if best else None
    for o in orders:
        if not o:
            continue
        if o[0] == 'BUY_SEED':
            crop, n = o[1], int(o[2])
            for _ in range(n):
                if not free:
                    break
                tile = free.pop(0)
                ops = (['DIG'] if tile in weeds else []) + ['PLANT:' + crop, 'WATER']
                i = pick_unit(tile, len(ops) + 1)
                if i is None:
                    free.insert(0, tile); break
                queues[i] += [(op, tile) for op in ops]
                taken.add(tile)
        elif o[0] == 'BUY_ANIMAL':
            kind, n = o[1], int(o[2])
            st = ANIMAL[kind][0]
            for _ in range(n):
                cand = [t for t, k in structs.items() if k == st]
                nb = False
                if cand:
                    tile = min(cand, key=_ring); del structs[tile]
                else:
                    sp = [t for t in free if (t[0] in (4, 5) or t[1] in (4, 5)) and t not in CORE and _ring(t) <= 4]
                    if not sp:
                        break
                    tile = sp[0]; free.remove(tile); nb = True
                ops = ['PICKUP_ANIMAL:' + kind, 'PICKUP:WHEAT:1', 'GO'] + (['DIG'] if tile in weeds else []) + (['BUILD_' + st] if nb else []) + ['PLACE:' + kind, 'FEED', 'CARE']
                i = pick_unit(tile, len(ops) + _ring(units[0]) + 2)
                if i is None:
                    break
                queues[i] += [(op, (None if op.startswith(chr(80) + 'ICKUP') else tile)) for op in ops]
                taken.add(tile)


def _note_sells(orders):"""
assert old3 in s; s = s.replace(old3, new3)

old4 = """VALTRIM = os.environ.get('VX_VALTRIM', '1') == '1'           # 价值裁剪(0914f);0 = 固定优先级"""
new4 = """VALTRIM = os.environ.get('VX_VALTRIM', '1') == '1'           # 价值裁剪(0914f);0 = 固定优先级
MIDDAY_JOBS = os.environ.get('VX_MIDDAY_JOBS', '0') == '1'   # 日中买到就种/放(0914o)"""
assert old4 in s; s = s.replace(old4, new4)
open(p, 'w', encoding='utf-8').write(s)
print('patched OK')
