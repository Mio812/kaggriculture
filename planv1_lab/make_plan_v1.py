# -*- coding: utf-8 -*-
"""plan v1 -- the first season plan derived from OUR OWN economic model of the engine.

Nothing in this file looks at what any other agent does.  The inputs are:
  * the engine's price rule and town-drain rhythm            (ceiling_lab/mkt.py)
  * the engine-verified production lines                     (ceiling_lab/lines.py, daily_lp.crop_lines)
  * the fitted spatial/labour model  moves ~ 11.5 / unit-day (ceiling_lab/spatial_fit.py, R2 0.86)
  * our measured RESOURCE budget: unit-hours, tile-hours, fib wages, shed, opening cash
  * the population's daily supply curve, as an ENVIRONMENT input to the price function only
    (analysis/opp_daily_prior.json, 12 real ladder opponents, ~1,530 units/season)

Objective = money DIFFERENCE (max our money - their money), i.e. daily_lp objective='diff',
which is exactly ceiling_lab/diff.py's D_i(q) = R_me(q) - R_opp(q) + R_opp(0) decomposition.

THREE GUARDS (see the task brief):
  1. constrain INPUTS, never OUTPUTS.  There is no cap on units sold / plantings / animals
     anywhere below.  The caps are: season unit-hours, season tile-hours, per-day usable
     tiles (weed derate), hands <= 12, shed 100, cash >= 0 every day.
  2. the population supply enters offsets() -> the price function.  It never enters the
     objective as a target.
  3. judged on a distribution of opponents afterwards (planv1_lab/run_rulers.py).

Emits mpc_plan_v1 with NO sell windows: plan-driven selling measured -25k..-85k, so
selling stays exactly as vN22a does it (vN40a ignores the `sell` key by construction).
"""
import argparse, datetime, json, os, sys

import numpy as np
import scipy.sparse as sp

sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/ceiling_lab')
import mkt                      # noqa: E402
import daily_lp as DL           # noqa: E402

PRIOR = '/mnt/d/kaggle/data/analysis/opp_daily_prior.json'

# ---------------------------------------------------------------- measured INPUT budgets
# 4-city audit, vN22a, fixed shops (RUNS L797 / L1349).  These are RESOURCES, not outputs.
UH_SEASON = 7476.0          # unit-hours the farm actually fields over 30 days
UH_SPLIT = dict(production=2470, movement=4091, hauling=410, idle=505)
TILEH_UNLOCKED = 44550.0    # tile-hours unlocked over the season
TILEH_WEED = 3558.0         # of which lost to weeds  (7.99%)
TILEH_PLANTED = 26863.0     # of which we actually keep planted (60.3%)
TILEH_FREE = 5642.0         # of which we leave idle -- the slack plan v1 is allowed to eat
MAX_HANDS = 12              # fib wage: hand 13 costs 233/day = $6,990/season > its product
SHED = 100
CASH0 = 3000.0

# spatial model, fitted (ceiling_lab/spatial_fit.py):
#   moves = ALPHA*visits + BETA*units,  ALPHA ~ -0.07 (nil), BETA = 11.56 moves/unit-day
#   R2 0.86 (r5) / 0.69 (pooled).  Hauling adds 410/324 = 1.27 h per unit-day.
MOVE_ALPHA = 0.0
PATROL = 11.5
HAUL_PER_UNITDAY = 1.3
LOGI = PATROL + HAUL_PER_UNITDAY          # 12.8 h/unit-day of pure overhead

WEED_KEEP = 1.0 - TILEH_WEED / TILEH_UNLOCKED      # 0.9201
TILES_PER_QUAD = 25
USABLE_PER_QUAD = int(round(TILES_PER_QUAD * WEED_KEEP))   # 23
TILEH_CAP = TILEH_UNLOCKED - TILEH_WEED                    # 40,992 farmable tile-hours

# the executor can only plant these four; CARROT exists in the LP's line set but neither
# vN22a nor the mpc_plan_v1 schema can express it, so it is switched off as an EXECUTOR
# capability limit (reported in the diagnosis, not used as an output cap).
EXEC_CROPS = ('STRAWBERRY', 'MELON', 'WHEAT', 'TOMATO')
BANNED_LINES = ('CARROT', 'CARROT_f')
LINE2CROP = {'STRAW': 'STRAWBERRY', 'MELON': 'MELON', 'WHEAT': 'WHEAT',
             'TOMATO': 'TOMATO', 'CARROT': 'CARROT'}
QUAD_NAMES = ['NE', 'SW', 'SE']


OPP_EXPENSES = 30000.0      # measured ladder-opponent expense mean (ceiling_lab/diff.py)


def opp_baseline_revenue(opp_daily):
    """What the population's supply earns with us absent -- the constant the money
    difference is measured against."""
    rev = 0.0
    for it in mkt.ITEMS:
        od = opp_daily.get(it, [0.0] * 30)
        inv = float(mkt.I0); carry = 0.0
        for d in range(30):
            inv -= mkt.DRAIN_BY_DAY[d][it]
            carry += od[d]; n = int(carry); carry -= n
            for _ in range(n):
                p = mkt.price(it, inv); rev += p
                if p > mkt.FLOOR:
                    inv += 1
    return rev


def population_supply(scale=1.0):
    """The environment's supply stream: 12 real ladder opponents' measured daily net
    supply.  Goes into offsets() -> price(inv) only."""
    d = json.load(open(PRIOR))
    return {it: [scale * float(v) for v in d.get(it, [0.0] * 30)] for it in mkt.ITEMS}


# ------------------------------------------------------------------ extra input rows
def _extra_rows(S, uh_cap, tileh_cap, usable_per_quad):
    """Build the season-resource rows in the LP's own column space.

    (a) season unit-hours   sum_t 24*(1 + k_t)                  <= uh_cap
    (b) season tile-hours   24 * sum_t (crop tiles + animals)   <= tileh_cap
    (c) per-day usable tiles: same LHS as the LP's own tiles row but a quadrant is worth
        `usable_per_quad` tiles, not 25 (the measured weed loss)."""
    idx, days, ND, NV = S['idx'], S['days'], S['ND'], len(S['x'])
    CL, lines, ANI = S['CL'], S['lines'], S['ANI']
    rows, rhs, tags = [], [], []

    # (a)
    r = {}
    const = 0.0
    for di, t in enumerate(days):
        hf = 24.0 if t < 29 else 23.0
        hh = 23.0 if t < 29 else 22.0
        const += hf
        r[idx['k'] + di] = hh
    rows.append(r); rhs.append(uh_cap - const); tags.append('season_unit_hours')

    # tile-occupancy LHS per day (crops by age + animals placed so far), reused by (b)/(c)
    day_lhs = []
    for di, t in enumerate(days):
        rr = {}
        for L in lines:
            a = idx[('n', L)]
            for dj, d in enumerate(days):
                if (t - d) in CL[L]['occ']:
                    rr[a + dj] = rr.get(a + dj, 0.0) + 1.0
        for A in ANI:
            a = idx[('m', A)]
            for dj, d in enumerate(days):
                if d <= t:
                    rr[a + dj] = rr.get(a + dj, 0.0) + 1.0
        day_lhs.append(rr)

    # (b)
    r = {}
    for rr in day_lhs:
        for cix, v in rr.items():
            r[cix] = r.get(cix, 0.0) + 24.0 * v
    rows.append(r); rhs.append(tileh_cap); tags.append('season_tile_hours')

    # (c)
    for di, (t, rr) in enumerate(zip(days, day_lhs)):
        r = dict(rr)
        for dj, d in enumerate(days):
            if d <= t:
                for q in range(3):
                    c = idx['land'] + dj * 3 + q
                    r[c] = r.get(c, 0.0) - float(usable_per_quad)
        rows.append(r); rhs.append(float(usable_per_quad))
        tags.append('usable_tiles_d%d' % t)
    return rows, rhs, tags, NV


def _patch(rows, rhs, NV, ban_cols):
    """Wrap scipy linprog so daily_lp solves with our extra rows and banned columns."""
    orig = DL.linprog
    ri, ci, vv = [], [], []
    for i, r in enumerate(rows):
        for c, v in r.items():
            if v:
                ri.append(i); ci.append(c); vv.append(v)
    EX = sp.coo_matrix((np.array(vv, float), (np.array(ri), np.array(ci))),
                       shape=(len(rows), NV)).tocsr()

    def patched(c, A_ub=None, b_ub=None, bounds=None, **kw):
        A2 = sp.vstack([A_ub, EX]).tocsr() if A_ub is not None else EX
        b2 = np.concatenate([np.asarray(b_ub, float), np.asarray(rhs, float)])
        bd = list(bounds)
        for col in ban_cols:
            bd[col] = (0.0, 0.0)
        res = orig(c, A_ub=A2, b_ub=b2, bounds=bd, **kw)
        patched.last_slack_rows = len(rows)
        return res
    return orig, patched


def solve_plan(opp_daily, objective='diff', uh_cap=UH_SEASON, tileh_cap=TILEH_CAP,
               usable_per_quad=USABLE_PER_QUAD, max_hands=MAX_HANDS, logi=LOGI,
               ban_crops=True, cash0=CASH0):
    kw = dict(opp_daily=opp_daily, objective=objective, start_day=0, cash0=cash0,
              eff=1.0, max_hands=max_hands, tiles0=TILES_PER_QUAD,
              move_alpha=MOVE_ALPHA, move_fixed=logi,
              hands_cap=[max_hands] * 30)
    S0 = DL.solve_daily(**kw)             # unconstrained by the season rows: gives idx/layout
    if not S0['ok']:
        raise SystemExit('base LP infeasible: %s' % S0.get('msg'))
    rows, rhs, tags, NV = _extra_rows(S0, uh_cap, tileh_cap, usable_per_quad)
    ban = []
    if ban_crops:
        for L in BANNED_LINES:
            if ('n', L) in S0['idx']:
                a = S0['idx'][('n', L)]
                ban += list(range(a, a + S0['ND']))
    orig, patched = _patch(rows, rhs, NV, ban)
    DL.linprog = patched
    try:
        S = DL.solve_daily(**kw)
    finally:
        DL.linprog = orig
    if not S['ok']:
        raise SystemExit('constrained LP infeasible: %s' % S.get('msg'))
    S['_free'] = S0
    S['_extra_tags'] = tags
    S['_extra_rows'] = rows
    S['_extra_rhs'] = rhs
    return S


# ------------------------------------------------------------------------- plan emitter
def stock_targets(S):
    """Per-day STOCK targets: planted tiles by crop, herd by species, hands, land."""
    x, idx, days, ND, CL = S['x'], S['idx'], S['days'], S['ND'], S['CL']
    plots = {c: [0.0] * 30 for c in EXEC_CROPS}
    plant_day = {c: [0.0] * 30 for c in EXEC_CROPS}
    for L in S['lines']:
        crop = LINE2CROP[L.replace('_f', '')]
        if crop not in plots:
            continue
        a = idx[('n', L)]
        for di, d in enumerate(days):
            v = x[a + di]
            if v < 1e-6:
                continue
            plant_day[crop][d] += v
            for tau in CL[L]['occ']:
                if d + tau < 30:
                    plots[crop][d + tau] += v
    herd = {A: [0.0] * 30 for A in S['ANI']}
    for A in S['ANI']:
        a = idx[('m', A)]
        for di, d in enumerate(days):
            v = x[a + di]
            for t in range(d, 30):
                herd[A][t] += v
    hands = [float(x[idx['k'] + di]) for di in range(ND)]
    land = [None] * 30
    for q in range(3):
        cum = 0.0
        for di, d in enumerate(days):
            cum += x[idx['land'] + di * 3 + q]
            if cum >= 0.5:
                if land[d] is None:
                    land[d] = QUAD_NAMES[q]
                break
    return plots, plant_day, herd, hands, land


def build_plan(S, meta=None, round_mode='nearest'):
    plots, plant_day, herd, hands, land = stock_targets(S)
    rnd = (lambda v: int(round(v))) if round_mode == 'nearest' else (lambda v: int(v))
    duals = S.get('duals', {})
    out = []
    for d in range(30):
        buy = {}
        for it in ('WHEAT', 'FERTILIZER'):
            q = int(round(S['buys'].get(it, [0] * 30)[d]))
            if q > 0:
                buy[it] = q
        out.append({
            'day': d,
            'herd': {A: rnd(herd[A][d]) for A in ('COW', 'SHEEP', 'GOOSE')},
            'plant': {c: rnd(plots[c][d]) for c in EXEC_CROPS},
            'hands': rnd(hands[d]),
            'land': land[d],
            'buy': buy,
            'weights': {
                'labour_shadow_per_hour': round(duals.get('labour_d%d' % d, 0.0), 2),
                'tile_shadow_per_day': round(duals.get('tiles_d%d' % d, 0.0), 2),
                'shed_shadow_per_unit': round(duals.get('shed_d%d' % d, 0.0), 2),
                'cash_shadow': round(duals.get('cash_d%d' % d, 0.0), 4),
            },
        })
    return {'schema': 'mpc_plan_v1',
            'meta': dict(meta or {},
                         generator='planv1_lab/make_plan_v1.py',
                         generated=datetime.datetime.now().isoformat(timespec='seconds'),
                         granularity='day',
                         no_sell_windows=True,
                         lp_money=round(S['money']),
                         lp_revenue=round(S['true_rev']),
                         lp_costs=round(S['costs']),
                         lp_damage_to_opponent=round(S['true_damage']),
                         solve_seconds=round(S['secs'], 3)),
            'days': out}


# --------------------------------------------------------------------------- reporting
def plan_table(plan, S):
    plots, plant_day, herd, hands, land = stock_targets(S)
    L = []
    L.append('  d | COW SHP GSE |  STRAW MELON WHEAT TOMATO |  new plantings that day     | hands land')
    L.append('  --+-------------+---------------------------+-----------------------------+-----------')
    for e in plan['days']:
        d = e['day']
        np_ = ' '.join('%s%.0f' % (c[:2], plant_day[c][d]) for c in EXEC_CROPS
                       if plant_day[c][d] > 0.05) or '-'
        L.append('  %2d | %3d %3d %3d | %6d %5d %5d %6d | %-27s | %5d %s'
                 % (d, e['herd']['COW'], e['herd']['SHEEP'], e['herd']['GOOSE'],
                    e['plant']['STRAWBERRY'], e['plant']['MELON'], e['plant']['WHEAT'],
                    e['plant']['TOMATO'], np_, e['hands'], e['land'] or ''))
    return '\n'.join(L)


def resource_use(S):
    """What the LP's own solution consumes, in the same units as the measured budget."""
    x, idx, days, ND, CL = S['x'], S['idx'], S['days'], S['ND'], S['CL']
    hands = [float(x[idx['k'] + di]) for di in range(ND)]
    uh = sum((24.0 if t < 29 else 23.0) + hands[di] * (23.0 if t < 29 else 22.0)
             for di, t in enumerate(days))
    unitdays = sum(1.0 + h for h in hands)
    prod = 0.0
    for L in S['lines']:
        a = idx[('n', L)]
        for di in range(ND):
            prod += x[a + di] * sum(CL[L]['hours'].values())
    _AP = {(A, d): DL.animal_profile(A, d, True, MOVE_ALPHA)
           for A in S['ANI'] for d in range(30)}
    for A in S['ANI']:
        a = idx[('m', A)]
        for di, d in enumerate(days):
            prod += x[a + di] * sum(_AP[(A, d)]['hours'].values())
    plots, plant_day, herd, _h, _l = stock_targets(S)
    crop_tiledays = {c: sum(plots[c]) for c in EXEC_CROPS}
    animal_tiledays = sum(sum(herd[A]) for A in herd)
    tileh = 24.0 * (sum(crop_tiledays.values()) + animal_tiledays)
    unlocked = 0.0
    for di, t in enumerate(days):
        q = sum(x[idx['land'] + dj * 3 + qq] for dj, d in enumerate(days) if d <= t
                for qq in range(3))
        unlocked += 24.0 * (TILES_PER_QUAD + TILES_PER_QUAD * q)
    return dict(unit_hours=uh, unit_days=unitdays, prod_hours=prod,
                overhead_hours=LOGI * unitdays, idle_hours=uh - prod - LOGI * unitdays,
                crop_tiledays=crop_tiledays, animal_tiledays=animal_tiledays,
                tile_hours=tileh, unlocked_tile_hours=unlocked,
                plantings={c: sum(plant_day[c]) for c in EXEC_CROPS},
                animals={A: max(herd[A]) for A in herd},
                hands=hands, wages=S['wages'], land_cost=S['land_cost'],
                sells={it: sum(S['sells'][it]) for it in mkt.ITEMS},
                buys={it: sum(v) for it, v in S['buys'].items()},
                money=S['money'], revenue=S['true_rev'], costs=S['costs'],
                damage=S['true_damage'])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='/mnt/d/kaggle/kaggriculture/planv1_lab/plans/plan_v1.json')
    ap.add_argument('--objective', default='diff', choices=['diff', 'own'])
    ap.add_argument('--uh-cap', type=float, default=UH_SEASON)
    ap.add_argument('--tileh-cap', type=float, default=TILEH_CAP)
    ap.add_argument('--max-hands', type=int, default=MAX_HANDS)
    ap.add_argument('--logi', type=float, default=LOGI)
    ap.add_argument('--opp-scale', type=float, default=1.0)
    ap.add_argument('--no-ban-carrot', action='store_true')
    ap.add_argument('--compare', action='store_true', help='also solve the contrast cases')
    A = ap.parse_args()

    opp = population_supply(A.opp_scale)
    print('population supply (environment input to price(inv) only):')
    print('  totals: ' + '  '.join('%s %.0f' % (k, sum(v)) for k, v in opp.items()
                                   if sum(v) > 0.5) +
          '   = %.0f units/season' % sum(sum(v) for v in opp.values()))

    S = solve_plan(opp, A.objective, A.uh_cap, A.tileh_cap, USABLE_PER_QUAD,
                   A.max_hands, A.logi, not A.no_ban_carrot)
    plan = build_plan(S, meta=dict(objective=A.objective, opponent='population_prior',
                                   uh_cap=A.uh_cap, tileh_cap=A.tileh_cap,
                                   max_hands=A.max_hands, logi=A.logi,
                                   patrol=PATROL, haul=HAUL_PER_UNITDAY,
                                   usable_tiles_per_quadrant=USABLE_PER_QUAD))
    os.makedirs(os.path.dirname(A.out), exist_ok=True)
    json.dump(plan, open(A.out, 'w'), indent=1)

    R = resource_use(S)
    print('\n=== LP-internal prediction (objective=%s) ===' % A.objective)
    print(f"  our money        ${S['money']:12,.0f}")
    print(f"  our revenue      ${S['true_rev']:12,.0f}     costs ${S['costs']:,.0f}"
          f" (wages ${S['wages']:,.0f}, land ${S['land_cost']:,.0f})")
    print(f"  damage to opp    ${S['true_damage']:12,.0f}"
          f"  (their revenue loss caused by our supply)")
    r0 = opp_baseline_revenue(opp)
    their_money = r0 - S['true_damage'] - OPP_EXPENSES
    print(f"  their revenue    ${r0 - S['true_damage']:12,.0f}"
          f"   (alone they would make ${r0:,.0f})")
    print(f"  their money      ${their_money:12,.0f}"
          f"   (minus the measured ${OPP_EXPENSES:,.0f} ladder expense mean)")
    print(f"  money DIFFERENCE ${S['money'] - their_money:12,.0f}   <-- the objective")
    print('  solve %.2fs  %d vars %d rows (+%d resource rows)'
          % (S['secs'], S['nvar'], S['nrow'], len(S['_extra_rows'])))
    print('\n  which INPUT constraint binds (slack = rhs - Ax; 0 = binding):')
    for r, b, tg in zip(S['_extra_rows'], S['_extra_rhs'], S['_extra_tags']):
        if not tg.startswith('usable_tiles'):
            ax = sum(v * S['x'][c] for c, v in r.items())
            print('    %-22s used %10.1f  cap %10.1f  slack %10.1f  %s'
                  % (tg, ax, b, b - ax, 'BINDING' if b - ax < 1e-3 else ''))
    ut = [(tg, b - sum(v * S['x'][c] for c, v in r.items()))
          for r, b, tg in zip(S['_extra_rows'], S['_extra_rhs'], S['_extra_tags'])
          if tg.startswith('usable_tiles')]
    print('    %-22s binding on %d/30 days' % ('usable_tiles_d*',
                                               sum(1 for _, s in ut if s < 1e-3)))
    lab = [S['duals'].get('labour_d%d' % d, 0.0) for d in range(30)]
    shed = [S['duals'].get('shed_d%d' % d, 0.0) for d in range(30)]
    print('    %-22s binding on %d/30 days (mean shadow $%.2f/unit-hour)'
          % ('labour_d* (per day)', sum(1 for v in lab if v > 1e-6),
             float(np.mean([v for v in lab if v > 1e-6] or [0]))))
    print('    %-22s binding on %d/30 days (mean shadow $%.2f/unit stored)'
          % ('shed_d* (100 cap)', sum(1 for v in shed if v > 1e-6),
             float(np.mean([v for v in shed if v > 1e-6] or [0]))))
    csh = [S['duals'].get('cash_d%d' % d, 0.0) for d in range(30)]
    print('    %-22s binding on %d/30 days (last binding day d%d)'
          % ('cash_d* (>=0)', sum(1 for v in csh if v > 1e-6),
             max([d for d, v in enumerate(csh) if v > 1e-6] or [-1])))
    print('  season sells: ' + '  '.join(
        '%s %.0f' % (it, sum(S['sells'][it])) for it in mkt.ITEMS
        if sum(S['sells'][it]) > 0.5))
    print('  season buys : ' + '  '.join(
        '%s %.0f' % (it, sum(S['buys'][it])) for it in S['buys']
        if sum(S['buys'][it]) > 0.5))
    print('\n=== plan v1 (stock targets per day) ===')
    print(plan_table(plan, S))
    print('\n  wrote %s' % A.out)
    json.dump(R, open(A.out.replace('.json', '_resources.json'), 'w'),
              indent=1, default=float)
    print('  wrote %s' % A.out.replace('.json', '_resources.json'))

    if A.compare:
        print('\n=== contrasts (same resource budget) ===')
        for tag, kw in (('objective=own (no diff term)', dict(objective='own')),
                        ('empty market (no opponent supply)', dict(opp_daily=None)),
                        ('free hands<=18, no season UH cap',
                         dict(uh_cap=1e9, max_hands=18)),
                        ('no weed derate (25 tiles/quadrant)',
                         dict(usable_per_quad=25)),
                        ('logi=11.5 (patrol only, no hauling)', dict(logi=11.5))):
            k2 = dict(opp_daily=opp, objective=A.objective, uh_cap=A.uh_cap,
                      tileh_cap=A.tileh_cap, usable_per_quad=USABLE_PER_QUAD,
                      max_hands=A.max_hands, logi=A.logi, ban_crops=not A.no_ban_carrot)
            k2.update(kw)
            try:
                S2 = solve_plan(**k2)
                R2 = resource_use(S2)
                print(f"  {tag:38s} money ${S2['money']:10,.0f}"
                      f"  dmg ${S2['true_damage']:8,.0f}"
                      f"  plantings {sum(R2['plantings'].values()):5.0f}"
                      f"  animals {({a: round(v) for a, v in R2['animals'].items()})}"
                      f"  hands {np.mean(R2['hands']):.1f}  UH {R2['unit_hours']:.0f}")
            except SystemExit as e:
                print('  %-38s %s' % (tag, e))


if __name__ == '__main__':
    main()
