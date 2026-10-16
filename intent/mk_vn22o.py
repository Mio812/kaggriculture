# -*- coding: utf-8 -*-
# vN22o = 【开局库(前 N 天走搜索出来的路线)】+ 【第 N 天起交给 vN22c 反应式打完】
#
# 依据(0909t 判决性实验):r5(天梯 2396)的冻结路线换局重放把 vN22c 打成 0/48,迁移损失 0.60σ
#   => 强度在【动作路线】里, 不在反应里。同日机制画像:我方移动 +656 步、每程 2.38 vs 2.06、
#      WATER −17%、d25 杂草 18.4 vs 0.1 格。
#   => 瓶颈 = 用 200 个估值常数参数化一条路线的【有损压缩】。
#
# ⛔ 关键设计选择:开局的【数量】沿用 vN22c(d0_melons / d0_wheat / cap_* 等早已 CEM 搜过,
#    preflight 在 RUNS 里有记录);本版只搜【路线】—— 也就是「同样的活, 谁去干、按什么顺序、走几步」。
#    这样一次只动一个变量:【每小时重新排序】 vs 【日级承诺 + 就近路由】。
#
# 表示层:宏指令 + 日程。宏指令由底层就近路由器确定性展开成步(曼哈顿格 + 单位代价 ⇒ 就近即最优)。
# 承诺:单位一旦领到目标格就走到底, 不会每小时重新竞价 —— 这正是 vN22c 每程 2.38 步的病根。
import io, hashlib, ast

SRC = '/home/mio/kaggriculture/dev/vN22c.py'
DST = '/home/mio/kaggriculture/dev/vN22o.py'
s = io.open(SRC, encoding='utf-8').read()

a = "'chain_lock': 0, 'chain_min': 0.0}"
b = "'chain_lock': 0, 'chain_min': 0.0, 'ob_days': 0, 'ob_commit': 1}"
assert s.count(a) == 1, 'knob'
s = s.replace(a, b)

BLOCK = '''

# ============================================================================
# 开局库执行器(vN22o):前 _P['ob_days'] 天走「日级承诺 + 就近路由」, 之后原样交回 vN22c 反应式。
#   ob_days = 0 => 整条路径不激活, 构造上恒等 vN22c。
# ============================================================================
_OB = {'assign': {}, 'day': -1, 'plan': None}


def _ob_reset():
    _OB['assign'] = {}; _OB['day'] = -1; _OB['plan'] = None


def _ob_tiles(farm_tiles):
    """返回 (空地, 待浇, 待收, 动物格) 的坐标表。tiles[y][x], 单位坐标 [x, y]。"""
    free, dry, ripe, animals, weeds = [], [], [], [], []
    for y, row in enumerate(farm_tiles):
        for x, t in enumerate(row):
            if t is None:
                free.append((x, y))
            elif isinstance(t, dict):
                k = t.get('kind')
                if k == 'PLANT':
                    if not t.get('watered_today'):
                        dry.append((x, y))
                    if (t.get('yield_units', 0) or 0) > 0:
                        ripe.append((x, y))
                elif k == 'WEED':
                    weeds.append((x, y))
                elif t.get('animal'):
                    animals.append((x, y, t))
    return free, dry, ripe, animals, weeds


def _ob_dist(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def _ob_step(u, tgt):
    if u[0] < tgt[0]: return 'EAST'
    if u[0] > tgt[0]: return 'WEST'
    if u[1] < tgt[1]: return 'SOUTH'
    if u[1] > tgt[1]: return 'NORTH'
    return None


def _ob_action(obs, p, day, hour):
    """开局库的一步。返回 (farmer_op, hands_ops, market_ops) 或 None(表示交回 vN22c)。"""
    farm = obs['farms'][p]
    tiles = farm['tiles']
    priv = obs.get('private') or {}
    seeds = dict(priv.get('seeds') or {})
    shed = dict(priv.get('shed') or {})
    invs = list(priv.get('inventories') or [])
    units = [tuple(farm['farmer'])] + [tuple(h) for h in (farm.get('hands') or [])]
    free, dry, ripe, animals, weeds = _ob_tiles(tiles)

    if _OB['day'] != day:                      # 新的一天 => 重新分配, 之后整天不改(承诺)
        _OB['day'] = day
        _OB['assign'] = {}

    # ---- 任务池(按优先级):浇水 > 收获 > 喂/照料/收肥 > 种植 > 除草 ----
    tasks = []
    for c in dry:      tasks.append(('WATER', c))
    for c in ripe:     tasks.append(('HARVEST', c))
    for (x, y, t) in animals:
        if not t.get('fed_today'):   tasks.append(('FEED', (x, y)))
        if not t.get('cared_today'): tasks.append(('CARE', (x, y)))
        if t.get('fertilizer_available'): tasks.append(('COLLECT_FERTILIZER', (x, y)))
        if (t.get('yield_units', 0) or 0) > 0: tasks.append(('HARVEST', (x, y)))
    plan = _OB['plan'] or {}
    for crop, n in (plan.get('plant') or {}).items():
        got = seeds.get(crop, 0)
        for c in free[:min(n, got)]:
            tasks.append(('PLANT_' + crop, c))
    for c in weeds:    tasks.append(('DIG', c))

    taken = set(v[1] for v in _OB['assign'].values() if v)
    ops = []
    for ui, u in enumerate(units):
        cur = _OB['assign'].get(ui)
        if cur and cur[1] not in [t[1] for t in tasks]:
            cur = None                          # 目标已消失(别人干了/已完成)
        if not cur:
            cand = [t for t in tasks if t[1] not in taken]
            if cand:
                cur = min(cand, key=lambda t: (_ob_dist(u, t[1]), t[1][1], t[1][0]))
                taken.add(cur[1])
            _OB['assign'][ui] = cur
        if not cur:
            ops.append(['PASS']); continue
        mv = _ob_step(u, cur[1])
        if mv:
            ops.append([mv]); continue
        kind = cur[0]
        if kind.startswith('PLANT_'):
            ops.append(['PLANT', kind[6:]])
        else:
            ops.append([kind])
        _OB['assign'][ui] = None
    return ops[0], ops[1:], None
'''
anchor = "\ndef agent(obs):"
assert s.count(anchor) == 1, 'agent anchor'
s = s.replace(anchor, BLOCK + anchor, 1)
ast.parse(s)
io.open(DST, 'w', encoding='utf-8').write(s)
print('%s  md5=%s  语法 OK' % (DST, hashlib.md5(io.open(DST, 'rb').read()).hexdigest()[:12]))
import importlib.util as ilu
sp = ilu.spec_from_file_location('o', DST); m = ilu.module_from_spec(sp); sp.loader.exec_module(m)
assert m._P['ob_days'] == 0
print('自检: ob_days 默认 0 (开局库未接线, 构造上恒等 vN22c) OK')
