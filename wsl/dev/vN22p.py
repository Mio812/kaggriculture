# -*- coding: utf-8 -*-
# vN22p = 【录像开局(前 144 步 = d0-d6)+ 预算守卫】 → 第 7 天起交回 vN22c 反应式执行器。
#
# 依据 0909u(读 yhay81 六天路由器 policy.cpp):2396 血统 = 12 条 144 步录带 + 4 棵决策树
#   + 1 个段首预算守卫,全局只有 5 个决策点;其中 segment_0(d0-6)是【唯一一条固定路线, 不分支】。
# MVS 只做 segment_0:验证「分段架构」本身值多少分,把架构分与路线分拆开。
#
# 环境变量:
#   OPENING   = /mnt/d/kaggle/data/index/openings/xxx.json (必需)
#   OPEN_LEN  = 重放多少步, 默认 144
#   OPEN_GUARD= 1 开预算守卫(默认 1)
#
# 工程要点(否则必错):
#   ① hands 列表长度必须按【实际雇工数】截断/补齐 —— 路线里的 HIRE 若因钱不够失败, 后续 hands 全错位
#   ② PLANT 走引擎的原子校验: 某作物本步请求数 > 手上种子 => 该作物全部请求作废(引擎 L915-930)
#      => 重放前先按实际种子数裁掉多余的 PLANT, 免得整批白干
#   ③ 预算守卫: 前向预演剩余计划的资源赤字峰值与买入总额, 只卖超出储备的部分, 且不在 $1 地板卖
import os, io, json, importlib.util as _ilu

_HERE = os.path.dirname(os.path.abspath(__file__))
_BASE_PATH = os.environ.get('OPEN_BASE') or os.path.join(_HERE, 'vN22c.py')
_spec = _ilu.spec_from_file_location('vn22p_base', _BASE_PATH)
_BASE = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_BASE)

_OPEN = None
_LEN = int(os.environ.get('OPEN_LEN', '144'))
_GUARD = int(os.environ.get('OPEN_GUARD', '1'))
_CROPS = ('WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON')
_SEEDCOST = {'WHEAT': 10, 'CARROT': 20, 'TOMATO': 50, 'STRAWBERRY': 100, 'MELON': 80}
_ANIMALCOST = {'GOOSE': 300, 'COW': 400, 'SHEEP': 500}
_LAND = [1000, 2000, 4000]
_PASS = {'farmer': ['PASS'], 'hands': [], 'market': []}


_OPEN_KEY = None


def _load():
    # 缓存必须按【路径】键控: Pool 的 worker 跨 job 复用进程, 模块级缓存会让第一个开局粘住整个 worker
    # (0909 实测: 三条不同开局给出逐美元相同的结果 = 坏仪器签名)。
    global _OPEN, _OPEN_KEY
    p = os.environ.get('OPENING') or ''
    if _OPEN is None or _OPEN_KEY != p:
        _OPEN = (json.load(io.open(p, encoding='utf-8'))['acts'] if p else [])
        _OPEN_KEY = p
    return _OPEN


def _requirements(acts, frm, to, quads):
    """段级前向预演: 返回 (买入总额, 各作物种子赤字峰值, 各物品赤字峰值)。
    照抄 six_day_budget_guard.hpp 的口径: 逐步累计余额, 取【负余额的峰值】= 段首必须备足的量。"""
    budget = 0.0
    sbal = dict((c, 0) for c in _CROPS); sneed = dict((c, 0) for c in _CROPS)
    ibal = {'WHEAT': 0, 'FERTILIZER': 0}; ineed = {'WHEAT': 0, 'FERTILIZER': 0}
    q = quads
    for t in range(frm, min(to, len(acts))):
        a = acts[t]
        for op in [a.get('farmer')] + list(a.get('hands') or []):
            if not op: continue
            k = op[0]
            if k == 'PLANT' and len(op) > 1 and op[1] in sbal:
                sbal[op[1]] -= 1; sneed[op[1]] = max(sneed[op[1]], -sbal[op[1]])
            elif k == 'FEED':
                ibal['WHEAT'] -= 1; ineed['WHEAT'] = max(ineed['WHEAT'], -ibal['WHEAT'])
            elif k == 'FERTILIZE':
                ibal['FERTILIZER'] -= 1
                ineed['FERTILIZER'] = max(ineed['FERTILIZER'], -ibal['FERTILIZER'])
        for mo in (a.get('market') or []):
            if not mo: continue
            k = mo[0]
            n = int(mo[2]) if len(mo) > 2 and isinstance(mo[2], (int, float)) else 1
            n = max(1, min(n, 10000))
            if k == 'BUY_SEED' and len(mo) > 1 and mo[1] in sbal:
                budget += _SEEDCOST.get(mo[1], 0) * n; sbal[mo[1]] += n
            elif k == 'BUY_PRODUCT' and len(mo) > 1 and mo[1] in ibal:
                budget += 60 * n; ibal[mo[1]] += n            # 保守单价
            elif k == 'BUY_ANIMAL' and len(mo) > 1:
                budget += _ANIMALCOST.get(mo[1], 0) * n
            elif k == 'BUY_LAND':
                if 0 <= q - 1 < 3: budget += _LAND[q - 1]; q += 1
            elif k == 'HIRE':
                budget += 3
    return budget, sneed, ineed


def agent(obs, config=None):
    day = obs.get('day', 0); hour = obs.get('hour', 0)
    t = obs.get('step')
    if t is None: t = day * 24 + hour
    acts = _load()
    if not acts or t >= min(_LEN, len(acts)):
        return _BASE.agent(obs)                      # 第 7 天起:原样交回 vN22c

    p = obs.get('player', 0)
    farm = obs['farms'][p]
    priv = obs.get('private') or {}
    seeds = dict(priv.get('seeds') or {})
    a = acts[t]

    # ① hands 长度按实际雇工数对齐
    n_h = len(farm.get('hands') or [])
    hands = list(a.get('hands') or [])[:n_h]
    while len(hands) < n_h:
        hands.append(['PASS'])

    # ② PLANT 原子校验预裁: 每种作物本步请求数不得超过手上种子
    farmer = list(a.get('farmer') or ['PASS'])
    ops = [farmer] + hands
    want = {}
    for i, op in enumerate(ops):
        if op and op[0] == 'PLANT' and len(op) > 1:
            want.setdefault(op[1], []).append(i)
    for crop, idxs in want.items():
        have = seeds.get(crop, 0)
        for i in idxs[have:]:
            ops[i] = ['PASS']

    market = [list(m) for m in (a.get('market') or []) if m]

    # ③ 预算守卫: 段首预演剩余计划所需现金, 不够就卖【超出储备】的存货, 且不在 $1 地板卖
    if _GUARD and t == 0:
        pass                                          # 段首现金 3000、仓空 => 无货可卖, 守卫为空操作
    elif _GUARD:
        need, sneed, ineed = _requirements(acts, t, min(_LEN, len(acts)), len(farm.get('unlocked_quadrants') or ['NW']))
        short = need - float(farm.get('money', 0))
        if short > 0:
            shed = dict(priv.get('shed') or {})
            px = (obs.get('market') or {}).get('prices') or {}
            already = set()
            for m in market:
                if m and m[0] == 'SELL' and len(m) > 1: already.add(m[1])
            cand = []
            for it, q in shed.items():
                if it in already or it in ('GOOSE', 'COW', 'SHEEP'): continue
                keep = ineed.get(it, 0)               # 计划自己要用的, 留住
                surplus = q - keep
                pr = float(px.get(it, 0) or 0)
                if surplus > 0 and pr >= 2:           # 拒绝 $1 地板成交
                    cand.append((pr, it, surplus))
            cand.sort(reverse=True)
            for pr, it, surplus in cand:
                if short <= 0 or len(market) >= 10: break
                n = min(surplus, int(short / pr) + 1)
                if n <= 0: continue
                market.append(['SELL', it, n]); short -= n * pr

    return {'farmer': ops[0], 'hands': ops[1:], 'market': market[:10]}
