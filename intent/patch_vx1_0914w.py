# -*- coding: utf-8 -*-
# 0914w:逐小时派工(VX_HOURLY=1)。意图层不变:h0 的缺口结算/瀑布流/任务生成照旧;派工改为「任务池 + 每小时每个空闲单位就近认领价值最高的任务」。
#   零估计误差、不空转、不截断(超载时按价值自然排到最后);日中买到的种子/畜直接入池。
p = '/mnt/d/kaggle/kaggriculture/dev_vX1.py'
s = open(p, encoding='utf-8').read()

# ① compile_day:任务生成完、op_values 定义后, 逐小时模式直接建池返回
old1 = """    keep = [g for g in groups]
    dropped = 0
    line, tot = line_cost(keep)
"""
new1 = """    if HOURLY:                                                      # 0914w:任务池, 不排整天队列
        pool = []
        for g in groups:
            ov = op_values(g)
            pool.append({'tile': g[0], 'ops': list(g[1]), 'val': float(sum(min(v, 1e6) for v, _m in ov)), 'must': any(m for _v, m in ov), 'k': 0, 'owner': None})
        S.update(day=day, queues={}, n_units=n_units, pool=pool, cur={}, wheat_reserve=wheat_need, dropped=0, reserve=reserve,
                 cash_need=reserve + (unmet_now if CASH_NEED_FULL else min(unmet_now, 2500)), fert_reserve=len(fert_jobs))
        S['wheat_harvest_today'] = sum(plots[t]['y'] + (1 if (day - plots[t]['pd']) >= 2 else 0) for t in harvest if t in plots and plots[t]['crop'] == 'WHEAT')
        S.setdefault('diag', {})[day] = dict(money=int(money), anim=len(animals), shed_anim=sum(shed.get(k, 0) for k in ANIMAL), unfed=sum(1 for a in animals.values() if a['unfed'] >= 1), hires=n_h,
                                            dropped=0, left=S.get('leftover', 0), plots=len(plots), straw=count['STRAWBERRY'], wheat=count['WHEAT'], melon=count['MELON'], deficit={c: v for c, v in deficit.items() if v}, need_a={k: v for k, v in need_a.items() if v})
        if DEBUG:
            print('[vX1 d%02d] $%.0f 仓 %s 缺口 %s 畜 %s 雇 %d 买单 %s | 池 %d 任务' % (day, money, {k: v for k, v in shed.items() if v}, {c: v for c, v in deficit.items() if v}, {k: v for k, v in need_a.items() if v}, n_h, orders, len(pool)))
        return [['HIRE']] * n_h + orders
    keep = [g for g in groups]
    dropped = 0
    line, tot = line_cost(keep)
"""
assert old1 in s; s = s.replace(old1, new1)

# unmet 在 pack 之后才算, 逐小时分支要提前算一次
old1b = """    _pxn = lambda it: float(mkt_price(it, int(_inv.get(it, MARKET[it][1]) or MARKET[it][1])))"""
new1b = """    unmet_now = sum(ANIMAL[k][1] * v for k, v in need_a.items()) + sum(CROPS[c]['seed'] * v for c, v in deficit.items())
    _pxn = lambda it: float(mkt_price(it, int(_inv.get(it, MARKET[it][1]) or MARKET[it][1])))"""
assert old1b in s; s = s.replace(old1b, new1b)

# ② 逐小时执行器
old2 = """def _midday_jobs(obs, day, hour, orders):"""
new2 = """def _op_action(op):
    if op.startswith('PICKUP:'):
        _, item, n = op.split(':')
        return ['PICKUP', item, int(n)]
    if op.startswith('PICKUP_ANIMAL:'):
        return ['PICKUP', op.split(':', 1)[1], 1]
    if op.startswith('PLACE:'):
        return ['PLACE', op.split(':', 1)[1]]
    if op.startswith('PLANT:'):
        return ['PLANT', op.split(':', 1)[1]]
    return [op]


def _pending_ops(pool, opname):
    return sum(1 for t in pool if t['owner'] is None and opname in t['ops'])


def _claim(i, pos, hours_left, pool, inv):
    best = None
    PK = chr(80) + 'ICKUP'
    for t in pool:
        if t['owner'] is not None:
            continue
        ops = t['ops']; tile = t['tile']
        extra = []
        if 'FEED' in ops and int(inv.get('WHEAT', 0) or 0) < 1:
            extra.append('PICKUP:WHEAT:%d' % max(1, min(8, _pending_ops(pool, 'FEED'))))
        if 'FERTILIZE' in ops and int(inv.get('FERTILIZER', 0) or 0) < 1:
            extra.append('PICKUP:FERTILIZER:%d' % max(1, min(6, _pending_ops(pool, 'FERTILIZE'))))
        need = len(ops) + len(extra)
        if extra or ops[0].startswith(PK):
            sh = _nearest_shed(pos)
            need += _dist(pos, sh) + _dist(sh, tile)
        else:
            need += _dist(pos, tile)
        if need > hours_left:
            continue
        score = (1e6 if t['must'] else max(t['val'], 1.0)) / float(need)
        if best is None or score > best[0]:
            best = (score, t, extra)
    if best is None:
        return None
    _sc, t, extra = best
    t['owner'] = i; t['k'] = 0
    if extra:
        t['ops'] = extra + t['ops']
    return t


def _hourly_step(obs, day, hour):
    \"\"\"逐小时派工:每个单位有任务就做, 没任务就认领(价值/步数最高), 认不到就回仓 DROP 或 PASS。\"\"\"
    p_idx = int(obs.get('player', 0))
    farm = obs['farms'][p_idx]
    pv = obs.get('private') or {}
    invs = pv.get('inventories') or []
    units = [tuple(farm.get('farmer') or (4, 4))] + [tuple(h) for h in (farm.get('hands') or [])]
    pool = S.setdefault('pool', []); cur = S.setdefault('cur', {})
    hours_left = 23 - hour
    PK = chr(80) + 'ICKUP'
    outs = []
    for i, pos in enumerate(units):
        inv = invs[i] if i < len(invs) and invs[i] else {}
        if hour == 0 and i == 0:
            outs.append(['PASS']); continue                          # h0 买单 h1 才入仓
        t = cur.get(i)
        if t is not None and t['k'] >= len(t['ops']):
            cur.pop(i); t = None
        carry = sum(int(inv.get(x, 0) or 0) for x in PRODUCTS)
        if t is None:
            t = _claim(i, pos, hours_left, pool, inv)
            if t is None:
                sh = _nearest_shed(pos)
                if carry > 0 and _dist(pos, sh) <= hours_left:
                    outs.append(['DROP'] if _is_shed(pos) else _step_toward(pos, sh)[0])
                else:
                    outs.append(['PASS'])
                continue
            cur[i] = t
        op = t['ops'][t['k']]
        while op == 'GO' and pos == t['tile'] and t['k'] < len(t['ops']):
            t['k'] += 1
            if t['k'] >= len(t['ops']):
                break
            op = t['ops'][t['k']]
        if t['k'] >= len(t['ops']):
            cur.pop(i, None); outs.append(['PASS']); continue
        tile = None if op.startswith(PK) else t['tile']
        if carry >= 6 and _is_shed(pos) and tile is not None:
            outs.append(['DROP']); continue                          # 路过仓核且背包满:先卸货(当天就能卖)
        if tile is None:
            if not _is_shed(pos):
                outs.append(_step_toward(pos, _nearest_shed(pos))[0]); continue
        elif op == 'GO':
            outs.append(_step_toward(pos, tile)[0]); continue
        elif pos != tile:
            outs.append(_step_toward(pos, tile)[0]); continue
        t['k'] += 1
        outs.append(_op_action(op))
    if hour == 23:
        S['dropped_h'] = sum(1 for t in pool if t['owner'] is None)
        if 'diag' in S and day in S['diag']:
            S['diag'][day]['dropped'] = S['dropped_h']
    return outs[0], outs[1:]


def _midday_jobs(obs, day, hour, orders):"""
assert old2 in s; s = s.replace(old2, new2)

# ③ 日中任务入池(逐小时模式)
old3 = """    for o in orders:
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
                taken.add(tile)"""
new3 = """    if HOURLY:
        pool = S.setdefault('pool', [])
        for t in pool:
            if t['owner'] is None:
                taken.add(t['tile'])
        free = [t for t in free if t not in taken]
        inv_m = (obs.get('market') or {}).get('inventory') or {}
        pxm = lambda it: float(mkt_price(it, int(inv_m.get(it, MARKET[it][1]) or MARKET[it][1])))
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
                    pool.append({'tile': tile, 'ops': ops, 'val': max(1.0, 4.0 * pxm(crop) - CROPS[crop]['seed']), 'must': True, 'k': 0, 'owner': None})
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
                    ops = ['PICKUP_ANIMAL:' + kind, 'GO'] + (['DIG'] if tile in weeds else []) + (['BUILD_' + st] if nb else []) + ['PLACE:' + kind, 'FEED', 'CARE']
                    pool.append({'tile': tile, 'ops': ops, 'val': 1e6, 'must': True, 'k': 0, 'owner': None})
                    taken.add(tile)
        return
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
                taken.add(tile)"""
assert old3 in s; s = s.replace(old3, new3)

# ④ agent():逐小时模式的执行
old4 = """    queues = S['queues']
    fpos = tuple(farm.get('farmer') or (4, 4))
    f_op = _exec(0, fpos, queues.get(0, []))
    hands = farm.get('hands') or []
    h_ops = []
    for j, hp in enumerate(hands):
        q = queues.get(j + 1)
        h_ops.append(_exec(j + 1, tuple(hp), q) if q is not None else PASS)
"""
new4 = """    fpos = tuple(farm.get('farmer') or (4, 4))
    hands = farm.get('hands') or []
    if HOURLY:
        try:
            f_op, h_ops = _hourly_step(obs, day, hour)
        except Exception:
            if os.environ.get('VX_RAISE'):
                raise
            f_op, h_ops = PASS, [PASS for _ in hands]
    else:
        queues = S['queues']
        f_op = _exec(0, fpos, queues.get(0, []))
        h_ops = []
        for j, hp in enumerate(hands):
            q = queues.get(j + 1)
            h_ops.append(_exec(j + 1, tuple(hp), q) if q is not None else PASS)
"""
assert old4 in s; s = s.replace(old4, new4)

old5 = """HIRE_FLEX = os.environ.get('VX_HIRE_FLEX', '0') == '1'           # 按需加雇(0914v)"""
new5 = """HIRE_FLEX = os.environ.get('VX_HIRE_FLEX', '0') == '1'           # 按需加雇(0914v)
HOURLY = os.environ.get('VX_HOURLY', '0') == '1'                 # 逐小时派工(0914w)"""
assert old5 in s; s = s.replace(old5, new5)
open(p, 'w', encoding='utf-8').write(s)
print('patched OK')
