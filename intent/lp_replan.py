# -*- coding: utf-8 -*-
# 适应层(0914):局中每日 h0 用观测状态重解整季 LP —— 已开店的确定排水 + 未开店的期望排水、观测到的市场库存、按观测缩放的对手供给流、
#   当前农场(作物龄/畜群/仓/现金/地)。输出替换 vX1 计划表 day..29 的行。被 dev_vX1.py(VX_REPLAN=1)在 h0 调用。
import os, sys, json, time, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/ceiling_lab')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/intent')
import mkt, daily_lp as DL
import lp_season_plan as LSP
NDAY = 30
LINE_OF = {'WHEAT': 'WHEAT', 'MELON': 'MELON', 'CARROT': 'CARROT', 'TOMATO': 'TOMATO', 'STRAWBERRY': 'STRAW'}
UNLOCK_NIGHTS = (2, 5, 8, 11, 14, 17, 20, 23)


def build_state(obs, day, fert_flags):
    p_idx = int(obs.get('player', 0))
    farm = obs['farms'][p_idx]
    pv = obs.get('private') or {}
    animals, plants = [], []
    nq = len(farm.get('unlocked_quadrants') or []) or 1
    for y, row in enumerate(farm['tiles']):
        for x, t in enumerate(row):
            if not isinstance(t, dict):
                continue
            k = t.get('kind')
            if k == 'PLANT' and t.get('crop') in LINE_OF:
                L = LINE_OF[t['crop']] + ('_f' if fert_flags.get(t['crop']) and t['crop'] in ('STRAWBERRY', 'WHEAT', 'TOMATO', 'CARROT') else '')
                plants.append((L, int(t.get('planted_day', day))))
            elif k in ('PASTURE', 'COOP') and t.get('animal'):
                animals.append((t['animal'], int(t.get('placed_day', day))))
    shed = {k: int(v or 0) for k, v in (pv.get('shed') or {}).items()}
    for k in ('COW', 'SHEEP', 'GOOSE'):
        for _ in range(shed.get(k, 0)):
            animals.append((k, day))
    stock = {it: shed.get(it, 0) for it in mkt.ITEMS}
    return dict(animals=animals, plants=plants, tiles=25 * nq, land_bought=nq - 1), stock, float(farm['money']), nq


def drain_table(shops_open, day):
    """已开店确定排水 + 未开店期望排水(每个未来开店夜各加一个期望实例)。返回 30 天 × 品种。"""
    known = {i: 0.0 for i in mkt.ITEMS}
    for s in shops_open:
        pr = mkt.SHOPS.get(s)
        if not pr:
            continue
        m = 2 if len(pr) == 1 else 1
        for it in pr:
            known[it] += m * 6.0
    n_known = len(shops_open)
    table = []
    for t in range(NDAY):
        fut = max(0, mkt.INST[t] - n_known) if t >= day else 0
        row = {i: (known[i] + fut * mkt.EXP_SHOP[i]) if t >= day else mkt.DRAIN_BY_DAY[t][i] for i in mkt.ITEMS}
        for i in mkt.CENTER:
            row[i] += 1.0
        table.append(row)
    return table


def opp_stream(prior, opp_cum, day, shrink=1.0):
    """对手供给流 = 人群先验 × 观测水平(前 day 天观测累计 / 先验累计, 与先验等权收缩;夹在 [0.3, 3])。"""
    out = {}
    for it in mkt.ITEMS:
        pr = list(prior.get(it, [0.0] * NDAY))
        pc = sum(pr[:day])
        ratio = 1.0
        if pc >= 3.0:
            ratio = (float(opp_cum.get(it, 0.0)) + shrink * pc) / ((1.0 + shrink) * pc)
            ratio = max(0.3, min(3.0, ratio))
        out[it] = [pr[t] * (ratio if t >= day else 1.0) for t in range(NDAY)]
    return out


def make_offsets(inv_now, start_day, drain):
    def offsets(opp_daily=None):
        off = {}
        for it in mkt.ITEMS:
            od = (opp_daily or {}).get(it, [0.0] * NDAY)
            row = [0.0] * NDAY
            cum = float(inv_now.get(it, mkt.I0)) - mkt.I0
            for t in range(start_day, NDAY):
                cum -= drain[t][it]
                row[t] = cum
                cum += od[t]
            for t in range(start_day):
                row[t] = row[start_day]
            off[it] = row
        return off
    return offsets


def commitments(plan_prev, day, horizon, state=None):
    """滚动承诺:未来 horizon 天的线级种植/买畜按现行计划固定(修计划, 不推翻)。
       与实况对账:执行器按「提前一天」买/种, 已经做掉的那部分要从最早的未来承诺里扣掉, 否则 LP 里 pre_plants/pre_animals + 承诺 = 双算 ⇒ 地/现金不可行。"""
    fix = {'n': {}, 'm': {}}
    days = set()
    for d in range(day, min(30, day + horizon)):
        row = plan_prev[d] if d < len(plan_prev) else {}
        if 'n' not in row and 'm' not in row:
            continue
        days.add(d)
        for L, v in (row.get('n') or {}).items():
            fix['n'][(L, d)] = float(v)
        for A, v in (row.get('m') or {}).items():
            fix['m'][(A, d)] = float(v)
    if not days:
        return None, None
    if state is not None and day < len(plan_prev):
        row0 = plan_prev[day]
        exist_c = collections.Counter(LSP.CROP_OF.get(L, L) for L, _d in state.get('plants', []))
        exist_a = collections.Counter(A for A, _d in state.get('animals', []))
        for c in LSP.CROPS:
            today_n = sum(v for (L, d), v in fix['n'].items() if d == day and LSP.CROP_OF[L] == c)
            ahead = exist_c.get(c, 0) - (float(row0.get(c, 0)) - today_n)
            for (L, d) in sorted([k for k in fix['n'] if LSP.CROP_OF[k[0]] == c], key=lambda k: k[1]):
                if ahead <= 1e-6:
                    break
                take = min(ahead, fix['n'][(L, d)])
                fix['n'][(L, d)] -= take; ahead -= take
        for A in LSP.ANI:
            today_m = fix['m'].get((A, day), 0.0)
            ahead = exist_a.get(A, 0) - (float(row0.get(A, 0)) - today_m)
            for (A2, d) in sorted([k for k in fix['m'] if k[0] == A], key=lambda k: k[1]):
                if ahead <= 1e-6:
                    break
                take = min(ahead, fix['m'][(A2, d)])
                fix['m'][(A2, d)] -= take; ahead -= take
    return fix, days


SKELETON_LINES = {'WHEAT', 'WHEAT_f', 'STRAW', 'STRAW_f', 'MELON', 'MELON_f'}
SKELETON_ANIMALS = {'COW', 'SHEEP'}


def replan(obs, day, prior, plan_prev, fert_flags, opp_cum, shops_open, objective='diff', max_hands=12, eff=1.0, verbose=False, commit_h=0, cash_floor=0.0, mode='full', **lpkw):
    """mode='full':整季重解(承诺 commit_h 天);mode='skeleton':骨架线(麦/莓/瓜 + 牛羊)全程钉在现行计划上, 只重解店依赖线(萝卜/番茄/鹅)与雇工 —— 「修计划」。"""
    t0 = time.time()
    state, stock, money, nq = build_state(obs, day, fert_flags)
    inv_now = (obs.get('market') or {}).get('inventory') or {}
    drain = drain_table(shops_open, day)
    stream = opp_stream(prior, opp_cum, day)
    if mode == 'skeleton':
        fix, fdays = commitments(plan_prev, day, 30, state)
    else:
        fix, fdays = commitments(plan_prev, day, commit_h, state) if commit_h > 0 else (None, None)
    _orig_off, _orig_drain = DL.offsets, mkt.DRAIN_BY_DAY
    DL.offsets = make_offsets(inv_now, day, drain)
    mkt.DRAIN_BY_DAY = drain
    try:
        kw = dict(max_hands=max_hands, eff=eff, strict=True, cash_floor=cash_floor)
        kw.update(lpkw)
        if fix is not None:
            kw['fix_plan'] = fix; kw['fix_days'] = fdays
            if mode == 'skeleton':
                kw['fix_lines'] = SKELETON_LINES; kw['fix_animals'] = SKELETON_ANIMALS
        S = LSP.solve(stream, objective, start_state=state, cash0=money, start_day=day, start_stock=stock, tiles0=25 * nq, **kw)
        if not S.get('ok') and fix is not None:
            if verbose:
                try:
                    D = DL.solve_daily(opp_daily=stream, objective=objective, start_day=day, cash0=money, tiles0=25 * nq, start_stock=stock, start_state=state,
                                       elastic=True, viol_only=True, **{k: v for k, v in kw.items() if k != 'strict'})
                    v = D.get('viol', {})
                    print('[replan d%d] 承诺不可行, 违约前 5:' % day, sorted(v.items(), key=lambda kv: -kv[1])[:5])
                except Exception as e:
                    print('[replan d%d] 诊断失败 %s' % (day, e))
            if mode == 'skeleton':                                   # 修计划模式:承诺不可行就不改(自由重解 = 推翻, 正是要避免的)
                return plan_prev, None
            kw.pop('fix_plan'); kw.pop('fix_days'); kw.pop('fix_lines', None); kw.pop('fix_animals', None)   # 全重解模式:放开承诺再解一次
            S = LSP.solve(stream, objective, start_state=state, cash0=money, start_day=day, start_stock=stock, tiles0=25 * nq, **kw)
    finally:
        DL.offsets, mkt.DRAIN_BY_DAY = _orig_off, _orig_drain
    if not S.get('ok'):
        if verbose:
            print('[replan d%d] 不可行, 沿用旧计划' % day)
        return plan_prev, None
    plan = LSP.to_vx_plan(S, prev_plan=plan_prev, start_state=state)
    if verbose:
        p = plan[day]
        print('[replan d%d %.2fs] LP $%.0f 压制 $%.0f 松弛 %s | 今日目标 麦 %d 瓜 %d 莓 %d 萝 %d 茄 %d 畜 %d/%d/%d 雇 %d 象限 %d 肥 %s' % (
            day, time.time() - t0, S['money'], S['true_damage'], S.get('relaxations'), p['plant_WHEAT'], p['plant_MELON'], p['plant_STRAWBERRY'], p['plant_CARROT'], p['plant_TOMATO'],
            p['buy_GOOSE'], p['buy_COW'], p['buy_SHEEP'], p['hires'], p['quads'], p['fert']))
    return plan, S
