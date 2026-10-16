# -*- coding: utf-8 -*-
"""生成 dev/vN40a.py = dev/vN22a.py + 【计划跟踪派工层】(VN40_BUILD 里程碑 09-08)。
只做字符串替换, 每处 assert 恰好命中一次; plan_file 为空(默认)时新旧代码路径逐字相同 ⇒ 与 vN22a 恒等。

计划(mpc_plan_v1, 见 mpc_lab/plan_schema.md)一旦装上, 变的只有两件事:
  A. 采购(市场队列): 畜群/各作物地块/雇工/买地 的目标量改成读计划的当日目标, 不再用 plan() 里的坡/波/上限。
  B. 派工估值: PLANT / PLACE / PICKUP_ANIMAL 的价值 = 【是否还在减少与当日目标的偏差】;
     已达标 ⇒ 乘 plan_over_k(默认 0 = 压制); 未达标 ⇒ 乘 pv_plant / pv_animal(默认 1.0 = 与 vN22a 同值)。
     WATER/HARVEST/FERTILIZE/FEED/CARE/COLLECT 是养护不是计划目标, 公式不动, 只整体乘 k_upkeep(默认 1.0)。
不变的: 卖单(计划里的 sell 窗口被【完全忽略】—— MPC 步② 实测 −25k~−85k)、d29 清仓、feed_keep/fert_keep
保护、任务生成、走位/拍卖、_HERD_TOT 的棚位预留 R(计划不管地块预留)。
"""
import hashlib, os, sys

SRC = '/home/mio/kaggriculture/dev/vN22a.py'
DST = '/home/mio/kaggriculture/dev/vN40a.py'
SRC_MD5 = 'a7356c543a72b9022ef2365c84a598a3'

s = open(SRC, encoding='utf-8').read()
assert hashlib.md5(s.encode('utf-8')).hexdigest() == SRC_MD5, '父版本 vN22a.py 变了, 停'


def sub1(text, old, new, tag):
    n = text.count(old)
    assert n == 1, '锚点 %s 命中 %d 次(要求 1)' % (tag, n)
    return text.replace(old, new)


# ---------------------------------------------------------------- 1. 文件头
old = "# vN13a: vN12u 行为不动的三层重构"
new = ("# vN40a: vN22a + 计划跟踪派工层(VN40_BUILD 09-08 里程碑; 由 vn40_lab/make_vN40a.py 生成)。\n"
       "#        _P['plan_file'](或环境变量 PLAN_FILE)为空 => 与 vN22a 逐步逐动作恒等。\n"
       "#        装上一份 mpc_plan_v1 计划后: 采购目标(畜群/作物地块/雇工/买地)与 PLANT/PLACE 的派工估值\n"
       "#        改成【减少与当日计划目标的偏差】; 卖单一律沿用 vN22a(计划里的 sell 窗口被忽略)。\n"
       "# vN13a: vN12u 行为不动的三层重构")
s = sub1(s, old, new, 'header')

# ---------------------------------------------------------------- 2. _P 旋钮
old = "'chain_lock': 0, 'chain_min': 0.0}"
new = ("'chain_lock': 0, 'chain_min': 0.0, "
       "'plan_file': '', 'pv_plant': 1.0, 'pv_animal': 1.0, 'pv_land': 1.0, 'k_upkeep': 1.0, "
       "'plan_slack': 0, 'plan_over_k': 0.0, 'plan_lookahead': 0, 'plan_sell_cap': 0, 'plan_hands_mode': 1}")
s = sub1(s, old, new, '_P')

# ---------------------------------------------------------------- 3. 计划加载器(模块级)
old = "_DBG = set((_os.environ.get('DISPATCH_DEBUG') or '').split(',')) - {''}\n"
new = old + '''
# ============================================================================
# 计划跟踪层(意图层 -> 执行层的唯一接口; 格式 mpc_lab/plan_schema.md 的 mpc_plan_v1)
# plan_file 为空 => _tplan_targets 返回 None => 每一处都走原 vN22a 分支, 行为逐字不变。
# 消费的字段: herd{COW,SHEEP,GOOSE} / plant{crop} / hands / land / sell_cap{item}(可选)
# 不消费 sell(逐小时卖窗): MPC 分步② 实测 -25k~-85k, 卖货一律沿用 vN22a。
# ============================================================================
_TPC = {'path': None, 'days': None, 'warned': False}
_PSELL = {'day': -1, 'q': {}}          # 计划卖出上限的当日下单台账(plan_sell_cap 开时才写)
_PLANDEV = {'path': None, 'rows': []}  # 偏差台账: 每天 h23(动作前)一行 planned vs achieved

def _load_tplan(path):
    if _TPC['path'] == path: return _TPC['days']
    days = None
    try:
        import json as _json
        d = _json.load(open(path, encoding='utf-8'))
        days = {}
        for e in (d.get('days') or []):
            days[int(e['day'])] = e
        if not days: days = None
    except Exception as _e:
        days = None
        if not _TPC['warned']:
            import sys as _sys
            print('[VN40] plan load failed %r: %r -> fall back to vN22a' % (path, _e), file=_sys.stderr)
            _TPC['warned'] = True
    _TPC['path'] = path; _TPC['days'] = days
    _PLANDEV['path'] = path; _PLANDEV['rows'] = []
    return days

_TCROPS = ('STRAWBERRY', 'MELON', 'WHEAT', 'TOMATO')
_TSPECIES = ('COW', 'SHEEP', 'GOOSE')
_TLANDCOST = {'NE': 1000.0, 'SW': 2000.0, 'SE': 4000.0}

def _tplan_targets(P, day):
    """当日目标向量; 无计划返回 None。缺失的日 = 沿用最近一个已定义日(目标是存量, 不是增量)。"""
    path = P.get('plan_file') or _os.environ.get('PLAN_FILE') or ''
    if not path: return None
    days = _load_tplan(path)
    if days is None: return None
    def _at(d):
        e = days.get(int(d))
        if e is None:
            ks = [k for k in days if k <= int(d)]
            e = days[max(ks)] if ks else None
        return e or {}
    e = _at(day)
    la = int(P.get('plan_lookahead', 0) or 0)
    plant = {}
    for c in _TCROPS:
        v = int((e.get('plant') or {}).get(c, 0) or 0)
        for k in range(1, la + 1):
            v = max(v, int((_at(day + k).get('plant') or {}).get(c, 0) or 0))
        plant[c] = v
    herd = {sp: int((e.get('herd') or {}).get(sp, 0) or 0) for sp in _TSPECIES}
    hands = e.get('hands')
    lands = [days[k].get('land') for k in sorted(days) if k <= int(day) and days[k].get('land')]
    return {'herd': herd, 'plant': plant, 'hands': (None if hands is None else int(hands)),
            'lands': lands, 'sell_cap': dict(e.get('sell_cap') or {})}
'''
s = sub1(s, old, new, 'loader')

# ---------------------------------------------------------------- 4. sell_all: 只加"当日上限"(默认无上限)
old = """    def sell_all(item, keep=0):
        have = shed.get(item, 0) - keep
        if have > 0:
            inv0 = mkinv.get(item, 10000)
            sells.append(['SELL', item, have]); est[0] += sum(_price(item, inv0 + q) for q in range(have))
"""
new = """    def sell_all(item, keep=0):
        have = shed.get(item, 0) - keep
        if _SCAP is not None and item in _SCAP:      # 计划的逐品【当日卖出上限】(只封顶, 不决定时机; 默认无上限)
            have = min(have, max(0, int(_SCAP[item]) - _PSOLD.get(item, 0)))
        if have > 0:
            inv0 = mkinv.get(item, 10000)
            sells.append(['SELL', item, have]); est[0] += sum(_price(item, inv0 + q) for q in range(have))
            if _SCAP is not None: _PSOLD[item] = _PSOLD.get(item, 0) + have
"""
s = sub1(s, old, new, 'sell_all')

# ---------------------------------------------------------------- 5. PLAN 覆写(采购目标改读计划)
old = """    PLAN = plan(ctx, state, _P, _V)
    feed_keep = PLAN['feed_keep']
    fert_keep = PLAN['fert_keep']
"""
new = """    PLAN = plan(ctx, state, _P, _V)
    # ---- 计划跟踪层: TP is None => 以下每处都走原 vN22a 分支 ----
    TP = _tplan_targets(_P, day)
    _SCAP = None; _PSOLD = {}; _slk = 0; _n_tom = 0
    if TP is not None:
        _slk = int(_P['plan_slack'])
        PLAN['capw'] = {sp: max(0, TP['herd'][sp] + _slk) for sp in ('COW', 'SHEEP', 'GOOSE')}
        PLAN['tot_now'] = max(0, sum(TP['herd'].values()) + _slk)
        if TP['hands'] is not None: PLAN['hands_top'] = int(TP['hands'])
        _lt = next((q for q in TP['lands'] if q not in uq), None)
        PLAN['land_target'] = _lt
        PLAN['land_cost'] = _TLANDCOST.get(_lt or '', 0.0)
        _n_tom = sum(1 for _row in tiles for _t in _row if isinstance(_t, dict) and _t.get('kind') == 'PLANT' and _t.get('crop') == 'TOMATO')
        if _P['plan_sell_cap'] and TP['sell_cap']:
            if _PSELL['day'] != day: _PSELL['day'] = day; _PSELL['q'] = {}
            _SCAP = TP['sell_cap']; _PSOLD = _PSELL['q']
        # 偏差台账(纯记录, 不改行为)。口径必须与提取器一致, 否则读出来的是假偏差:
        #   雇工 h23 动作前记(夜里 n_units 归 1); 地块/畜群/种子记【次日 h0】(h23 那一步的买单在快照之后才结算)。
        if hour == 23:
            _PLANDEV['rows'].append({'day': day, 'hands_plan': TP['hands'], 'hands_got': len(me.get('hands') or [])})
        if hour == 0 and day >= 1 and _PLANDEV['rows'] and _PLANDEV['rows'][-1]['day'] == day - 1:
            _TPy = _tplan_targets(_P, day - 1) or TP
            _PLANDEV['rows'][-1].update({
                'herd_plan': dict(_TPy['herd']), 'herd_got': dict(own),
                'plant_plan': dict(_TPy['plant']),
                'plant_got': {'STRAWBERRY': n_straw, 'MELON': n_melon, 'WHEAT': n_wheat, 'TOMATO': _n_tom},
                'seeds': {c: int(seeds.get(c, 0)) for c in ('STRAWBERRY', 'MELON', 'WHEAT', 'TOMATO')},
                'money': money, 'uq': list(uq)})
    feed_keep = PLAN['feed_keep']
    fert_keep = PLAN['fert_keep']
"""
s = sub1(s, old, new, 'plan_override')

# ---------------------------------------------------------------- 6. 雇工目标
old = """    want = int(max(min(top, need), _P['hands_min_early'] if day < 10 else _P['hands_min_late']))
    if day == 0 and hour == 0: want = int(_P['hands_early'])
"""
new = """    want = int(max(min(top, need), _P['hands_min_early'] if day < 10 else _P['hands_min_late']))
    if day == 0 and hour == 0: want = int(_P['hands_early'])
    if TP is not None and TP['hands'] is not None and _P['plan_hands_mode']:
        # 雇工: mode 1 = 直接顶到计划当日目标(计划是日分辨率 ⇒ 会比 vN22a 的 need 坡【更早】雇满);
        #       mode 2 = 只当上限 min(vN22a want, 计划) ⇒ 日内节奏与父版本一致, 但计划无法要求比 need 更多的人;
        #       mode 0 = 不管雇工, 走 vN22a 原式。
        _hw = max(0, int(TP['hands']) + _slk)
        want = _hw if int(_P['plan_hands_mode']) == 1 else min(want, _hw)
"""
s = sub1(s, old, new, 'hands')

# ---------------------------------------------------------------- 7. 莓: 线性坡 -> 计划当日目标存量
old = """    if _P['straw_start'] <= day <= max(_P['straw_end_day'], _pls_eff):
        fd = max(_P['straw_start'] + 1, _P['straw_full_day'])
        tgt = _P['straw_s0'] + (_straw_cap_eff - _P['straw_s0']) * min(1.0, (day - _P['straw_start']) / float(fd - _P['straw_start']))
        k = min(int(round(tgt)) - straw_have, int(_P['straw_daily']), room)
        if k > 0: (_Qs if _straw_first else Q).append((['BUY_SEED', 'STRAWBERRY', k], 100.0)); room -= k
"""
new = """    if TP is not None:
        # 跟踪: 当日目标存量直接读计划(坡/上限作废); 偏差 = 目标 - (已种 + 手上种子)
        k = min(TP['plant']['STRAWBERRY'] + _slk - straw_have, int(_P['straw_daily']), room)
        if k > 0 and day <= _pls_eff: (_Qs if _straw_first else Q).append((['BUY_SEED', 'STRAWBERRY', k], 100.0)); room -= k
    elif _P['straw_start'] <= day <= max(_P['straw_end_day'], _pls_eff):
        fd = max(_P['straw_start'] + 1, _P['straw_full_day'])
        tgt = _P['straw_s0'] + (_straw_cap_eff - _P['straw_s0']) * min(1.0, (day - _P['straw_start']) / float(fd - _P['straw_start']))
        k = min(int(round(tgt)) - straw_have, int(_P['straw_daily']), room)
        if k > 0: (_Qs if _straw_first else Q).append((['BUY_SEED', 'STRAWBERRY', k], 100.0)); room -= k
"""
s = sub1(s, old, new, 'straw')

# ---------------------------------------------------------------- 8. 番茄/瓜: 开火日+波 -> 计划当日目标存量
old = """    if PLAN['tomato_active']:
        k = min(PLAN['tomato_n'], room)
        if k > 0: Q.append((['BUY_SEED', 'TOMATO', k], 50.0)); room -= k
    mel_have = n_melon + seeds.get('MELON', 0)
    if _P['melon_wave3'] > 0 and day == _P['melon_wave3_day']:
        k = min(int(_P['melon_wave3']), room)
        if k > 0: Q.append((['BUY_SEED', 'MELON', k], 80.0)); room -= k
    if day == _P['melon_wave2_day'] and _P['melon_wave2'] > 0:
        k = min(int(PLAN['melon_cap'] + _P['melon_wave2']) - mel_have, room)
        if k > 0: Q.append((['BUY_SEED', 'MELON', k], 80.0)); room -= k
    elif 3 <= day <= _P['melon_day_end'] and mel_have < PLAN['melon_cap']:
        k = min(int(PLAN['melon_cap']) - mel_have, room)
        if k > 0: Q.append((['BUY_SEED', 'MELON', k], 80.0)); room -= k
"""
new = """    mel_have = n_melon + seeds.get('MELON', 0)
    if TP is not None:
        _tom_have = _n_tom + seeds.get('TOMATO', 0)
        k = min(TP['plant']['TOMATO'] + _slk - _tom_have, room)
        if k > 0 and day <= PLAN['cut_tomato']: Q.append((['BUY_SEED', 'TOMATO', k], 50.0)); room -= k
        k = min(TP['plant']['MELON'] + _slk - mel_have, room)
        if k > 0 and day <= PLAN['cut_melon']: Q.append((['BUY_SEED', 'MELON', k], 80.0)); room -= k
    else:
        if PLAN['tomato_active']:
            k = min(PLAN['tomato_n'], room)
            if k > 0: Q.append((['BUY_SEED', 'TOMATO', k], 50.0)); room -= k
        if _P['melon_wave3'] > 0 and day == _P['melon_wave3_day']:
            k = min(int(_P['melon_wave3']), room)
            if k > 0: Q.append((['BUY_SEED', 'MELON', k], 80.0)); room -= k
        if day == _P['melon_wave2_day'] and _P['melon_wave2'] > 0:
            k = min(int(PLAN['melon_cap'] + _P['melon_wave2']) - mel_have, room)
            if k > 0: Q.append((['BUY_SEED', 'MELON', k], 80.0)); room -= k
        elif 3 <= day <= _P['melon_day_end'] and mel_have < PLAN['melon_cap']:
            k = min(int(PLAN['melon_cap']) - mel_have, room)
            if k > 0: Q.append((['BUY_SEED', 'MELON', k], 80.0)); room -= k
"""
s = sub1(s, old, new, 'melon_tomato')

# ---------------------------------------------------------------- 9. 麦: 上限 -> 计划当日目标存量
old = "    _wcap = PLAN['wheat_cap']   # F1: 麦 7→3(d5) 4-5(d8-10), SW 地后 13-37"
assert s.count(old) == 1, '麦锚点'
new = "    _wcap = PLAN['wheat_cap'] if TP is None else (TP['plant']['WHEAT'] + _slk)   # F1: 麦 7→3(d5) 4-5(d8-10), SW 地后 13-37"
s = sub1(s, old, new, 'wheat')

# ---------------------------------------------------------------- 10. 买地: pv_land 缩放圈存门槛
old = """        if o[0] == 'BUY_LAND':
            if cash - c >= reserve: rest_o.append(o); cash -= c
            continue"""
new = """        if o[0] == 'BUY_LAND':
            _rsv = reserve if TP is None else reserve / max(1e-9, float(_P['pv_land']))   # pv_land>1 = 更急着买地
            if cash - c >= _rsv: rest_o.append(o); cash -= c
            continue"""
s = sub1(s, old, new, 'land_cash')

# ---------------------------------------------------------------- 11. 养护任务 × k_upkeep
old = """    def T(kind, tile, act, val, need=None, pool=None):
        val = val * _TK.get(kind, 1.0)"""
new = """    _UPKIND = ('WATER', 'HARVEST', 'FERTILIZE', 'FEED', 'CARE', 'COLLECT_FERTILIZER')
    _UPK = 1.0 if TP is None else float(_P['k_upkeep'])   # 养护(非计划目标)整体缩放, 用来与计划进度换手
    def T(kind, tile, act, val, need=None, pool=None):
        val = val * _TK.get(kind, 1.0) * (_UPK if kind in _UPKIND else 1.0)"""
s = sub1(s, old, new, 'T_upkeep')

# ---------------------------------------------------------------- 12. 偏差权重(种植 / 畜群)
old = """    def dist(a, b): return abs(a[0] - b[0]) + abs(a[1] - b[1])
"""
new = """    # ---- 计划偏差权重: 还在减少偏差的动作值 pv_*, 已达标的乘 plan_over_k(默认 0 = 压制) ----
    _PL0 = {c: pools['PLANT_' + c] for c in ('STRAWBERRY', 'MELON', 'WHEAT', 'TOMATO')}
    _NCROP = {'STRAWBERRY': n_straw, 'MELON': n_melon, 'WHEAT': n_wheat, 'TOMATO': _n_tom}
    _NPLACED = {'COW': n_cow, 'SHEEP': n_sheep, 'GOOSE': n_goose}
    def _plant_w(crop):
        if TP is None: return 1.0
        have = _NCROP.get(crop, 0) + (_PL0[crop] - pools['PLANT_' + crop])   # 已种 + 本小时已派出去的种植
        return float(_P['pv_plant']) if have < TP['plant'][crop] + _slk else float(_P['plan_over_k'])
    def _anim_w(sp):
        if TP is None: return 1.0
        return float(_P['pv_animal']) if _NPLACED.get(sp, 0) < TP['herd'].get(sp, 0) + _slk else float(_P['plan_over_k'])

    def dist(a, b): return abs(a[0] - b[0]) + abs(a[1] - b[1])
"""
s = sub1(s, old, new, 'devw')

# ---------------------------------------------------------------- 13. PLACE / PICKUP_ANIMAL 估值
old = """                if targs:
                    tt = min(targs, key=lambda c: dist(u, c))
                    opts.append((_V['place'] / (1.0 + cwk * dist(u, tt)), dist(u, tt), ('place', sp, tt)))
"""
new = """                if targs:
                    tt = min(targs, key=lambda c: dist(u, c))
                    opts.append((_V['place'] * _anim_w(sp) / (1.0 + cwk * dist(u, tt)), dist(u, tt), ('place', sp, tt)))
"""
s = sub1(s, old, new, 'place')

old = """        if pools['ANIMAL_P'] > 0 and len([c for c in pastures_empty if c not in claimed]) > 0 and not any(inv_.get(s, 0) for s in ('COW', 'SHEEP', 'GOOSE')):
            opts.append((_V['fetch'] / (1.0 + cwk * ds), ds, ('pickup_animal', 'P', sh)))
        if pools['ANIMAL_C'] > 0 and len([c for c in coops_empty if c not in claimed]) > 0 and not any(inv_.get(s, 0) for s in ('COW', 'SHEEP', 'GOOSE')):
            opts.append((_V['fetch'] / (1.0 + cwk * ds), ds, ('pickup_animal', 'C', sh)))
"""
new = """        if pools['ANIMAL_P'] > 0 and len([c for c in pastures_empty if c not in claimed]) > 0 and not any(inv_.get(s, 0) for s in ('COW', 'SHEEP', 'GOOSE')):
            _aw = max(_anim_w('COW'), _anim_w('SHEEP')) if TP is not None else 1.0
            opts.append((_V['fetch'] * _aw / (1.0 + cwk * ds), ds, ('pickup_animal', 'P', sh)))
        if pools['ANIMAL_C'] > 0 and len([c for c in coops_empty if c not in claimed]) > 0 and not any(inv_.get(s, 0) for s in ('COW', 'SHEEP', 'GOOSE')):
            opts.append((_V['fetch'] * (_anim_w('GOOSE') if TP is not None else 1.0) / (1.0 + cwk * ds), ds, ('pickup_animal', 'C', sh)))
"""
s = sub1(s, old, new, 'fetch')

# ---------------------------------------------------------------- 14. PLANT 估值
old = """                cf = [c for c in crop_free if c not in claimed]
                if cf:
                    tt = min(cf, key=lambda c: dist(u, c))
                    opts.append((base * labor_fac / (1.0 + cwk * dist(u, tt)), dist(u, tt), ('plant', crop, tt)))
"""
new = """                cf = [c for c in crop_free if c not in claimed]
                if cf:
                    tt = min(cf, key=lambda c: dist(u, c))
                    _pw = _plant_w(crop)
                    if _pw > 0.0:
                        opts.append((base * _pw * labor_fac / (1.0 + cwk * dist(u, tt)), dist(u, tt), ('plant', crop, tt)))
"""
s = sub1(s, old, new, 'plant')

open(DST, 'w', encoding='utf-8').write(s)
print('wrote %s  %d bytes  md5=%s' % (DST, len(s.encode('utf-8')), hashlib.md5(s.encode('utf-8')).hexdigest()))
import py_compile
py_compile.compile(DST, doraise=True)
print('py_compile OK')
