# -*- coding: utf-8 -*-
# 全局规划(0914):用 ceiling_lab 的逐日 LP(引擎精确价格 + 逐日劳动/地/仓/现金约束, 钱差目标)求整季计划, 直接落成 vX1 的计划表。
#   意图层 = 这里;适应层 = 局中每日 h0 用观测状态重解(start_state);执行层 = dev_vX1.py(VX_PLAN)。
# 用法: python intent/lp_season_plan.py --opp <prior.json|none|r5> --objective diff --eff 1.0 --alpha .. --logi .. --out <vx_plan.json>
#       可选 --state <state.json>(day/money/tiles/animals/plants/land_bought/shed)做局中重解。
import os, sys, json, time, argparse, collections
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/ceiling_lab')
import mkt, daily_lp as DL
CROP_OF = {'WHEAT': 'WHEAT', 'WHEAT_f': 'WHEAT', 'CARROT': 'CARROT', 'CARROT_f': 'CARROT', 'TOMATO': 'TOMATO', 'TOMATO_f': 'TOMATO',
           'STRAW': 'STRAWBERRY', 'STRAW_f': 'STRAWBERRY', 'MELON': 'MELON', 'MELON_f': 'MELON'}
CROPS = ('WHEAT', 'MELON', 'STRAWBERRY', 'CARROT', 'TOMATO')
ANI = ('GOOSE', 'COW', 'SHEEP')
PRODUCTS = ('WHEAT', 'STRAWBERRY', 'MELON', 'MILK', 'WOOL', 'EGG', 'FERTILIZER', 'CARROT', 'TOMATO')


def _solve_robust(base, cash0):
    S = DL.solve_daily(**base)
    if S.get('ok'):
        S['relaxations'] = []
        return S
    for tag, relax in (('opening shed stock dropped', dict(start_stock=None)), ('opening cash x3', dict(cash0=cash0 * 3)),
                       ('herd/plants ignored', dict(start_state=None)), ('both', dict(start_stock=None, cash0=cash0 * 3))):
        k2 = dict(base); k2.update(relax)
        S = DL.solve_daily(**k2)
        if S.get('ok'):
            S['relaxations'] = [tag]
            return S
    return S


def land_days(S, land_done=0):
    """连续解里各象限的累计购买量首次 ≥ 0.5 的那天(没有则 'no');按顺序约束(后一个象限不早于前一个)。"""
    x, idx, days = S['x'], S['idx'], S['days']
    out = {}
    prev = None
    for q in range(3):
        if q < land_done:
            continue
        cum = 0.0; day = 'no'
        for di, d in enumerate(days):
            cum += float(x[idx['land'] + di * 3 + q])
            if cum >= 0.5:
                day = d
                break
        if day != 'no' and prev is not None and prev != 'no' and day < prev:
            day = prev
        if day != 'no' and prev == 'no':
            day = 'no'
        out[q] = day
        prev = day
    return out


def solve(opp, objective='diff', start_state=None, cash0=3000.0, start_day=0, start_stock=None, tiles0=25, **kw):
    """两遍求解:第一遍连续松弛;把象限购买按累计 ≥ 0.5 取整成购买日, 第二遍固定为整数购买(买不起就不买)重解。"""
    base = dict(opp_daily=opp, objective=objective, start_day=start_day, cash0=cash0, tiles0=tiles0, start_stock=start_stock, start_state=start_state)
    base.update(kw)
    strict = base.pop('strict', False)                 # 局中重解:不许放松(放松 = 假设 3 倍现金/无畜群, 计划会乱开支)
    rob = (lambda b, c: (lambda S: (S.update(relaxations=[]) or S) if S.get('ok') else S)(DL.solve_daily(**b))) if strict else _solve_robust
    S1 = rob(base, cash0)
    if not S1.get('ok'):
        return S1
    land_done = int((start_state or {}).get('land_bought', 0))
    fix = land_days(S1, land_done)
    out = S1
    if fix:
        b2 = dict(base); b2['land_fix'] = fix
        S2 = rob(b2, cash0)
        if S2.get('ok'):
            S2['land_fix'] = fix; out = S2
        else:
            b3 = dict(base); b3['land_fix'] = {q: 'no' for q in fix}
            S3 = rob(b3, cash0)
            if S3.get('ok'):
                S3['land_fix'] = b3['land_fix']; out = S3
            else:
                S1['land_fix'] = None
    else:
        S1['land_fix'] = {}
    out['cash0'] = cash0
    return out


def cash_path(S):
    """LP 解的逐日现金(近似:买麦/肥按基准价计)。"""
    x, idx, days, ND, NT = S['x'], S['idx'], S['days'], S['ND'], S['NT']
    CL = S['CL']
    import lines as LN
    cash = float(S.get('cash0', 3000.0))
    out = {}
    for di, d in enumerate(days):
        rev = 0.0
        for it in mkt.ITEMS:
            a = idx[('y', it)]
            for m in range(NT):
                v = float(x[a + m * ND + di])
                if v > 1e-9:
                    rev += v * float(S['P'][it][m, d])
        cost = 0.0
        for L in S['lines']:
            cost += float(x[idx[('n', L)] + di]) * CL[L]['cash']
        for A, price in (('GOOSE', 300), ('COW', 400), ('SHEEP', 500)):
            cost += float(x[idx[('m', A)] + di]) * price
        mh = (idx['land'] - idx['w']) // ND
        for j in range(mh):
            cost += float(x[idx['w'] + di * mh + j]) * LN.fib(j)
        for q, price in enumerate((1000, 2000, 4000)):
            cost += float(x[idx['land'] + di * 3 + q]) * price
        for it in ('WHEAT', 'FERTILIZER'):
            if ('buy', it) in idx:
                cost += float(x[idx[('buy', it)] + di]) * mkt.price(it, mkt.I0)
        cash += rev - cost
        out[d] = cash
    return out


def to_vx_plan(S, prev_plan=None, start_state=None):
    """LP 解 → vX1 逐日计划表(30 天;start_day 之前的天沿用 prev_plan 或置零)。
       占地 = 各线从种植日起 occ 偏移内的格数(连续变量, 按日累计后取整);施肥线占比 ≥ 0.5 ⇒ 当日该作物施肥。
       局中重解时 start_state 里已有的作物/畜群(不在 x 里)也计入目标, 否则执行器会把「已有」当「超种」。"""
    x, idx, days = S['x'], S['idx'], S['days']
    CL = S['CL']
    occ = {c: [0.0] * 30 for c in CROPS}
    occ_f = {c: [0.0] * 30 for c in CROPS}
    ss = start_state or {}
    for L, d in ss.get('plants', []):
        c = CROP_OF[L]
        for tau in CL[L]['occ']:
            if days[0] <= d + tau < 30:
                occ[c][d + tau] += 1
                if L.endswith('_f'):
                    occ_f[c][d + tau] += 1
    for L in S['lines']:
        c = CROP_OF[L]
        a = idx[('n', L)]
        for di, d in enumerate(days):
            v = float(x[a + di])
            if v < 1e-6:
                continue
            for tau in CL[L]['occ']:
                if d + tau < 30:
                    occ[c][d + tau] += v
                    if L.endswith('_f'):
                        occ_f[c][d + tau] += v
    herd = {A: [0.0] * 30 for A in ANI}
    for A, d in ss.get('animals', []):
        for t in range(max(d, days[0]), 30):
            herd[A][t] += 1
    for A in ANI:
        a = idx[('m', A)]
        for di, d in enumerate(days):
            v = float(x[a + di])
            for t in range(d, 30):
                herd[A][t] += v
    hands = [0] * 30
    for di, d in enumerate(days):
        hands[d] = int(round(float(x[idx['k'] + di])))
    land_done = int(ss.get('land_bought', 0))
    land_day = {}
    for q in range(3):
        if q < land_done:
            land_day[q] = -1
            continue
        cum = 0.0
        for di, d in enumerate(days):
            cum += float(x[idx['land'] + di * 3 + q])
            if cum >= 0.5:
                land_day[q] = d
                break
    sells = S.get('sells', {})
    buys = S.get('buys', {})
    try:
        cash = cash_path(S)
    except Exception:
        cash = {}
    plan = []
    for d in range(30):
        if d < days[0] and prev_plan:
            plan.append(prev_plan[d]); continue
        row = {'day': d, 'hires': hands[d], 'quads': 1 + sum(1 for q, dq in land_day.items() if dq <= d), 'money': int(round(cash.get(d, 0))),
               'sell': {it: int(round(sells.get(it, [0] * 30)[d])) for it in PRODUCTS},
               'buy_feed': int(round(buys.get('WHEAT', [0] * 30)[d])), 'buy_fert': int(round(buys.get('FERTILIZER', [0] * 30)[d])), 'fert': {}}
        for c in CROPS:
            row[c] = int(round(occ[c][d]))
            if occ[c][d] > 0.5 and occ_f[c][d] / occ[c][d] >= 0.5:
                row['fert'][c] = 1
        for A in ANI:
            row[A] = int(round(herd[A][d]))
        if d in days:
            di = days.index(d)
            row['n'] = {L: round(float(x[idx[('n', L)] + di]), 3) for L in S['lines'] if float(x[idx[('n', L)] + di]) > 1e-6}   # 线级种植量(局中承诺用)
            row['m'] = {A: round(float(x[idx[('m', A)] + di]), 3) for A in ANI if float(x[idx[('m', A)] + di]) > 1e-6}
        plan.append(row)
    la = int(os.environ.get('LP_LOOKAHEAD', '1'))         # 0914 实测:精确按日目标 60.0k vs 提前一天(max(今,明))69.4k ⇒ 默认提前一天(早买早产, LP 的现金边缘由 floor 兜)
    for d in range(30):
        nx = plan[min(29, d + la)]
        for c in CROPS:
            plan[d]['plant_' + c] = max(plan[d][c], nx[c])
        for A in ANI:
            plan[d]['buy_' + A] = max(plan[d][A], nx[A])
    return plan


def summary(S, plan):
    tot = {it: int(round(sum(S['sells'][it]))) for it in mkt.ITEMS if sum(S['sells'][it]) > 1}
    print('LP 钱 $%.0f 收入 $%.0f 压制 $%.0f 成本 $%.0f 求解 %.2fs 松弛 %s' % (S['money'], S['true_rev'], S['true_damage'], S['costs'], S['secs'], S.get('relaxations')))
    print('  整季卖量:', tot)
    print('  雇工/日:', [p['hires'] for p in plan])
    print('  象限/日:', [p['quads'] for p in plan])
    for d in (0, 1, 3, 6, 9, 12, 15, 20, 24, 29):
        p = plan[d]
        print('  d%02d 格 麦 %2d(肥%d) 瓜 %2d 莓 %2d(肥%d) 萝 %2d 茄 %2d | 畜 鹅 %d 牛 %d 羊 %2d | 雇 %2d | 卖 %s' % (
            d, p['WHEAT'], p['fert'].get('WHEAT', 0), p['MELON'], p['STRAWBERRY'], p['fert'].get('STRAWBERRY', 0), p['CARROT'], p['TOMATO'],
            p['GOOSE'], p['COW'], p['SHEEP'], p['hires'], {k: v for k, v in p['sell'].items() if v}))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--opp', default='none')
    ap.add_argument('--objective', default='diff')
    ap.add_argument('--eff', type=float, default=1.0)
    ap.add_argument('--alpha', type=float, default=None)
    ap.add_argument('--logi', type=float, default=None)
    ap.add_argument('--yield-mult', type=float, default=1.0)
    ap.add_argument('--max-hands', type=int, default=12)
    ap.add_argument('--cash-floor', type=float, default=0.0)
    ap.add_argument('--cash-floor-days', type=int, default=99)
    ap.add_argument('--fix-open', default=None, help='固定 d0 开局, 如 "MELON:12,WHEAT:7,COW:2,SHEEP:2"(路线开局 + LP 其余)')
    ap.add_argument('--state', default=None)
    ap.add_argument('--out', required=True)
    A = ap.parse_args()
    if A.opp == 'none':
        opp = None
    elif A.opp == 'r5':
        sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/ceiling_lab'); import plan_from_lp as PF; opp = PF.default_opp()
    else:
        opp = json.load(open(A.opp))
    st = json.load(open(A.state)) if A.state else {}
    kw = dict(eff=A.eff, yield_mult=A.yield_mult, max_hands=A.max_hands, cash_floor=A.cash_floor, cash_floor_days=A.cash_floor_days)
    if A.fix_open:
        fix = {'n': {}, 'm': {}}
        for kv in A.fix_open.split(','):
            k, v = kv.split(':')
            if k in ANI:
                fix['m'][(k, 0)] = float(v)
            else:
                fix['n'][({'STRAWBERRY': 'STRAW'}.get(k, k), 0)] = float(v)
        kw['fix_plan'] = fix; kw['fix_days'] = {0}
    if A.alpha is not None:
        kw['move_alpha'] = A.alpha
    if A.logi is not None:
        kw['move_fixed'] = A.logi
    t0 = time.time()
    S = solve(opp, A.objective, start_state=(dict(animals=[tuple(a) for a in st.get('animals', [])], plants=[tuple(p) for p in st.get('plants', [])],
                                                 tiles=st.get('tiles', 25), land_bought=st.get('land_bought', 0)) if st else None),
              cash0=st.get('money', 3000.0), start_day=st.get('day', 0), start_stock=st.get('shed'), tiles0=st.get('tiles', 25), **kw)
    if not S.get('ok'):
        print('LP 不可行:', S.get('msg')); sys.exit(1)
    plan = to_vx_plan(S)
    json.dump(plan, open(A.out, 'w'))
    summary(S, plan)
    print('写出 %s [%.1fs]' % (A.out, time.time() - t0))
