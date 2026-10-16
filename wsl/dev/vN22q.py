# -*- coding: utf-8 -*-
# vN22q = 【配额开局执行器(前 OB_DAYS 天)】→ 之后无缝交回 vN22c 反应式执行器。
#
# 依据链:
#   0909t  r5 冻结路线换局把 vN22c 打成 0/48 => 强度在【路线】里
#   0909u  读 yhay81 policy.cpp:2396 血统 = 12 条 144 步录带 + 4 棵树 + 段首预算守卫;
#          segment_0(d0-6)是唯一一条【固定不分支】的路线
#   0909v  挖来的路线不迁移(整局重放 −19k~−118k)=> 只剩「自己搜」
#
# ⚠️ 与既有开局参数的重叠必须标明:vN22c 已有 d0_wheat/d0_melons/d0_sheep/hands_early/land_day1,
#    且在【旧基座 + 录带尺 + 钱差判据】下搜过。本版真正新的不是那几个数字, 而是【配额执行器】:
#    前 6 天不看估值、只按配额干活、且【日级承诺】(单位领到目标就走到底, 不每小时重排)。
#    这正是 0909 量出的差距来源(每程 2.38 步 vs 对手 2.06)。
#
# 基因组(全部走环境变量 Q_*, 便于 CEM 注入):
#   Q_DAYS 配额期天数 | Q_LAND 第几天买第一块地(99=不买) | Q_HANDS 每日雇工目标
#   Q_WHEAT / Q_MELON / Q_STRAW 目标铺设格数 | Q_COW / Q_SHEEP 目标畜数
import os, json, importlib.util as _ilu

_HERE = os.path.dirname(os.path.abspath(__file__))
_spec = _ilu.spec_from_file_location('vn22q_base', os.path.join(_HERE, 'vN22c.py'))
_BASE = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_BASE)


def _g(k, d):
    try: return int(os.environ.get('Q_' + k, d))
    except Exception: return int(d)


_SEEDCOST = {'WHEAT': 10, 'CARROT': 20, 'TOMATO': 50, 'STRAWBERRY': 100, 'MELON': 80}
_ANI = {'COW': ('PASTURE', 400), 'SHEEP': ('PASTURE', 500), 'GOOSE': ('COOP', 300)}
_S = {'day': -1, 'assign': {}}


def _quota():
    return {'days': _g('DAYS', 0), 'land': _g('LAND', 99), 'hands': _g('HANDS', 7),
            'WHEAT': _g('WHEAT', 7), 'MELON': _g('MELON', 12), 'STRAWBERRY': _g('STRAW', 0),
            'COW': _g('COW', 2), 'SHEEP': _g('SHEEP', 2)}


def _dist(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def _mv(u, t):
    if u[0] < t[0]: return 'EAST'
    if u[0] > t[0]: return 'WEST'
    if u[1] < t[1]: return 'SOUTH'
    if u[1] > t[1]: return 'NORTH'
    return None


def _scan(tiles, board):
    free, dry, ripe, ani, weed, struct_empty = [], [], [], [], [], []
    have = {'WHEAT': 0, 'MELON': 0, 'STRAWBERRY': 0, 'CARROT': 0, 'TOMATO': 0}
    n_ani = {'COW': 0, 'SHEEP': 0, 'GOOSE': 0}
    for y, row in enumerate(tiles):
        for x, t in enumerate(row):
            if t is None:
                free.append((x, y))
            elif isinstance(t, dict):
                k = t.get('kind')
                if k == 'PLANT':
                    c = t.get('crop')
                    if c in have: have[c] += 1
                    if not t.get('watered_today'): dry.append((x, y))
                    if (t.get('yield_units', 0) or 0) > 0: ripe.append((x, y))
                elif k == 'WEED':
                    weed.append((x, y))
                elif k in ('COOP', 'PASTURE'):
                    a = t.get('animal')
                    if a:
                        n_ani[a] = n_ani.get(a, 0) + 1
                        ani.append((x, y, t))
                    else:
                        struct_empty.append((x, y, k))
    return free, dry, ripe, ani, weed, struct_empty, have, n_ani


def agent(obs, config=None):
    Q = _quota()
    day = obs.get('day', 0); hour = obs.get('hour', 0)
    if Q['days'] <= 0 or day >= Q['days']:
        return _BASE.agent(obs)                       # 配额期结束 => 无缝交回 vN22c

    p = obs.get('player', 0)
    farm = obs['farms'][p]
    tiles = farm['tiles']
    board = len(tiles)
    priv = obs.get('private') or {}
    seeds = dict(priv.get('seeds') or {})
    shed = dict(priv.get('shed') or {})
    invs = [dict(i or {}) for i in (priv.get('inventories') or [])]
    money = float(farm.get('money', 0))
    units = [tuple(farm['farmer'])] + [tuple(h) for h in (farm.get('hands') or [])]
    half = board // 2
    SHED = [(half - 1, half - 1), (half, half - 1), (half - 1, half), (half, half)]
    free, dry, ripe, ani, weed, struct_empty, have, n_ani = _scan(tiles, board)

    if _S['day'] != day:
        _S['day'] = day; _S['assign'] = {}

    # ---------------- 市场:每天 h0 补齐配额 ----------------
    market = []
    if hour == 0:
        for _ in range(max(0, Q['hands'] - int(farm.get('hires_today', 0)))):
            if len(market) < 9: market.append(['HIRE'])
        if day == Q['land'] and money > 1200:
            market.append(['BUY_LAND'])
        for crop in ('WHEAT', 'MELON', 'STRAWBERRY'):
            need = Q[crop] - have[crop] - seeds.get(crop, 0)
            if need > 0 and len(market) < 10:
                aff = int(max(0, money - 300) // _SEEDCOST[crop])
                n = min(need, aff)
                if n > 0: market.append(['BUY_SEED', crop, n])
        for sp in ('COW', 'SHEEP'):
            need = Q[sp] - n_ani.get(sp, 0) - shed.get(sp, 0) - sum(i.get(sp, 0) for i in invs)
            if need > 0 and len(market) < 10 and money > _ANI[sp][1]:
                market.append(['BUY_ANIMAL', sp, min(need, int(money // _ANI[sp][1]))])
    # 卖成品(不在 $1 地板卖;沿用预算守卫口径)
    px = (obs.get('market') or {}).get('prices') or {}
    for it in ('MELON', 'STRAWBERRY', 'MILK', 'WOOL', 'EGG', 'FERTILIZER', 'WHEAT'):
        q = shed.get(it, 0)
        keep = 6 if it == 'WHEAT' else 0                # 留麦喂料
        if q - keep > 0 and float(px.get(it, 0) or 0) >= 2 and len(market) < 10:
            market.append(['SELL', it, q - keep])

    # ---------------- 任务池(优先级)----------------
    tasks = []
    for c in dry: tasks.append(('WATER', c))
    for c in ripe: tasks.append(('HARVEST', c))
    for (x, y, t) in ani:
        if (t.get('yield_units', 0) or 0) > 0: tasks.append(('HARVEST', (x, y)))
        if not t.get('fed_today'): tasks.append(('FEED', (x, y)))
        if not t.get('cared_today'): tasks.append(('CARE', (x, y)))
        if t.get('fertilizer_available'): tasks.append(('COLLECT_FERTILIZER', (x, y)))
    # 建棚 / 放畜
    want_struct = max(0, (Q['COW'] + Q['SHEEP']) - len(ani) - len(struct_empty))
    for c in free[:want_struct]: tasks.append(('BUILD_PASTURE', c))
    n_carry = sum(i.get('COW', 0) + i.get('SHEEP', 0) for i in invs)
    for (x, y, k) in struct_empty:
        if n_carry > 0 or shed.get('COW', 0) or shed.get('SHEEP', 0):
            tasks.append(('PLACE_ANIMAL', (x, y)))
    # 种植配额
    for crop in ('MELON', 'WHEAT', 'STRAWBERRY'):
        need = Q[crop] - have[crop]
        got = seeds.get(crop, 0)
        for c in free[want_struct:][:min(need, got)]:
            tasks.append(('PLANT_' + crop, c))
    for c in weed: tasks.append(('DIG', c))

    taken = set(v[1] for v in _S['assign'].values() if v)
    live = set(t[1] for t in tasks)
    ops = []
    for ui, u in enumerate(units):
        inv = invs[ui] if ui < len(invs) else {}
        cur = _S['assign'].get(ui)
        if cur and cur[1] not in live: cur = None
        if not cur:
            cand = [t for t in tasks if t[1] not in taken]
            if cand:
                cur = min(cand, key=lambda t: (_dist(u, t[1]), t[1][1], t[1][0]))
                taken.add(cur[1])
            _S['assign'][ui] = cur
        if not cur:
            ops.append(['PASS']); continue
        kind, tgt = cur
        # FEED 需要背包里有麦 / PLACE 需要背包里有畜 => 先去仓取
        if kind == 'FEED' and inv.get('WHEAT', 0) <= 0:
            sh = min(SHED, key=lambda c: _dist(u, c))
            if tuple(u) in [tuple(x) for x in SHED]:
                ops.append(['PICKUP', 'WHEAT', 4]); continue
            m = _mv(u, sh); ops.append([m] if m else ['PASS']); continue
        if kind == 'PLACE_ANIMAL' and (inv.get('COW', 0) + inv.get('SHEEP', 0)) <= 0:
            sh = min(SHED, key=lambda c: _dist(u, c))
            if tuple(u) in [tuple(x) for x in SHED]:
                sp = 'COW' if shed.get('COW', 0) else 'SHEEP'
                ops.append(['PICKUP', sp, 1]); continue
            m = _mv(u, sh); ops.append([m] if m else ['PASS']); continue
        m = _mv(u, tgt)
        if m:
            ops.append([m]); continue
        if kind.startswith('PLANT_'):
            ops.append(['PLANT', kind[6:]])
        elif kind == 'PLACE_ANIMAL':
            sp = 'COW' if inv.get('COW', 0) else 'SHEEP'
            ops.append(['PLACE', sp, 1])
        else:
            ops.append([kind])
        _S['assign'][ui] = None
    return {'farmer': ops[0], 'hands': ops[1:], 'market': market[:10]}
