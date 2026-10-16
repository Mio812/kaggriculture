"""Emit an mpc_plan_v1 JSON from the tightened daily LP.

  python plan_from_lp.py --out plans/lp_vs_r5.json --objective diff
  python plan_from_lp.py --opp opp_daily.json --start-day 7 --state state.json

Inputs
  (i)   opponent daily supply: --opp <json {item: [30 floats]}>, or the default r5 basket
        spread by the drain-proportional profile, or --opp none
  (ii)  start state: --state <json> with day, money, tiles, animals [[kind, place_day]],
        plants [[line, plant_day]], hands, land_bought, shed {item: n}
  (iii) objective: --objective own | diff

Sell windows: within a day the town drains at hours 0,4,8,12,16,20 and the market phase
runs BEFORE that hour's drain, so the market inventory is at its daily MINIMUM (= price at
its daily maximum) during hours 21-23.  Each day's LP quantity is therefore emitted as a
single window at hour 21 (override with --sell-hour).
"""
import argparse, json, sys, time, datetime
import numpy as np
import mkt, absorb, daily_lp as DL

R5 = {"WHEAT": 578, "STRAWBERRY": 262, "MELON": 72, "MILK": 261, "WOOL": 195,
      "FERTILIZER": 355}
PLAN_ITEMS = ["STRAWBERRY", "MILK", "WOOL", "EGG", "MELON", "TOMATO", "FERTILIZER", "WHEAT"]


def default_opp():
    return {it: [q * absorb.profile(it)[d] for d in range(30)] for it, q in R5.items()}


def solve_robust(**kw):
    """Never return without a plan.  A live mid-game state can be genuinely infeasible for
    the strict model (e.g. a herd whose next-day feed cannot come out of the shed), and an
    in-game replanner must still emit something: diagnose why, then retry with the binding
    state constraints loosened, reporting what was relaxed."""
    S = DL.solve_daily(**kw)
    if S.get('ok'):
        S['relaxations'] = []
        return S
    diag = DL.solve_daily(elastic=True, viol_only=True, **kw)
    viol = diag.get('viol', {}) if diag.get('ok') else {}
    for tag, relax in (('opening shed stock dropped', dict(start_stock=None)),
                       ('opening cash x3', dict(cash0=kw.get('cash0', 3000) * 3)),
                       ('herd/plants ignored', dict(start_state=None)),
                       ('both', dict(start_stock=None,
                                     cash0=kw.get('cash0', 3000) * 3))):
        k2 = dict(kw); k2.update(relax)
        S = DL.solve_daily(**k2)
        if S.get('ok'):
            S['relaxations'] = [tag]
            S['infeasibility'] = viol
            return S
    return dict(ok=False, infeasibility=viol)


def build_plan(S, sell_hour=21, meta=None):
    x, idx, days, ND = S['x'], S['idx'], S['days'], S['ND']
    CL, lines, ANI = S['CL'], S['lines'], S['ANI']
    mh = 18
    # stock targets (cumulative plots by crop, herd, hands)
    plots = {c: [0.0] * 30 for c in ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON")}
    for L in lines:
        crop = {'STRAW':'STRAWBERRY'}.get(L.replace('_f',''), L.replace('_f',''))
        a = idx[('n', L)]
        for di, d in enumerate(days):
            v = x[a + di]
            if v < 1e-6:
                continue
            for tau in CL[L]['occ']:
                if d + tau < 30:
                    plots[crop][d + tau] += v
    herd = {A: [0.0] * 30 for A in ANI}
    for A in ANI:
        a = idx[('m', A)]
        for di, d in enumerate(days):
            v = x[a + di]
            for t in range(d, 30):
                herd[A][t] += v
    hands = [0.0] * 30
    for di, d in enumerate(days):
        hands[d] = x[idx['k'] + di]
    # land vars are continuous; commit each quadrant on the day its cumulative crosses 0.5
    land = [None] * 30
    names = ['NE', 'SW', 'SE']
    for q in range(3):
        cum = 0.0
        for di, d in enumerate(days):
            cum += x[idx['land'] + di * 3 + q]
            if cum >= 0.5:
                land[d] = names[q] if land[d] is None else land[d]
                break
    duals = S.get('duals', {})
    out_days = []
    for di, d in enumerate(days):
        sell = {}
        for it in PLAN_ITEMS:
            q = int(round(S['sells'].get(it, [0] * 30)[d]))
            sell[it] = [[sell_hour, sell_hour, q]] if q > 0 else []
        buy = {}
        for it in ('WHEAT', 'FERTILIZER'):
            q = int(round(S['buys'].get(it, [0] * 30)[d]))
            if q > 0:
                buy[it] = q
        w = {
            "labour_shadow_per_hour": round(duals.get('labour_d%d' % d, 0.0), 2),
            "tile_shadow_per_day": round(duals.get('tiles_d%d' % d, 0.0), 2),
            "shed_shadow_per_unit": round(duals.get('shed_d%d' % di, 0.0), 2),
            "cash_shadow": round(duals.get('cash_d%d' % d, 0.0), 4),
            "sell_price": {it: round(float(_marg_price(S, it, d)), 1)
                           for it in PLAN_ITEMS if sell.get(it)},
        }
        out_days.append({
            "day": d,
            "sell": sell,
            "plant": {c: int(round(plots[c][d])) for c in plots},
            "herd": {A: int(round(herd[A][d])) for A in ANI},
            "hands": int(round(hands[d])),
            "buy": buy,
            "land": land[d],
            "weights": w,
        })
    return {"schema": "mpc_plan_v1",
            "meta": dict(meta or {}, generator="ceiling_lab/plan_from_lp.py",
                         generated=datetime.datetime.now().isoformat(timespec='seconds'),
                         granularity="day",
                         lp_money=round(S['money']), lp_revenue=round(S['true_rev']),
                         lp_costs=round(S['costs']),
                         lp_damage_to_opponent=round(S['true_damage']),
                         solve_seconds=round(S['secs'], 3)),
            "days": out_days}


def _marg_price(S, it, d):
    """Price of the last tranche actually used for this item on this day."""
    x, idx, days, ND, NT = S['x'], S['idx'], S['days'], S['ND'], S['NT']
    if d not in days:
        return 0.0
    di = days.index(d)
    a = idx[('y', it)]
    last = 0.0
    for m in range(NT):
        if x[a + m * ND + di] > 1e-6:
            last = S['P'][it][m, d]
    return last


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='/mnt/d/kaggle/kaggriculture/mpc_lab/plans/lp_plan.json')
    ap.add_argument('--objective', default='diff', choices=['own', 'diff'])
    ap.add_argument('--opp', default='default')
    ap.add_argument('--state', default=None)
    ap.add_argument('--start-day', type=int, default=0)
    ap.add_argument('--sell-hour', type=int, default=21)
    ap.add_argument('--eff', type=float, default=1.0)
    ap.add_argument('--yield-mult', type=float, default=1.0)
    ap.add_argument('--bench', action='store_true')
    A = ap.parse_args()

    if A.opp == 'none':
        opp = None
    elif A.opp == 'default':
        opp = default_opp()
    else:
        opp = json.load(open(A.opp))

    st = json.load(open(A.state)) if A.state else {}
    kw = dict(opp_daily=opp, objective=A.objective, start_day=st.get('day', A.start_day),
              cash0=st.get('money', 3000.0), eff=A.eff, yield_mult=A.yield_mult,
              tiles0=st.get('tiles', 25),
              start_stock=st.get('shed'),
              start_state=dict(animals=[tuple(a) for a in st.get('animals', [])],
                               plants=[tuple(p) for p in st.get('plants', [])],
                               tiles=st.get('tiles', 25),
                               land_bought=st.get('land_bought', 0)))
    t0 = time.time()
    S = solve_robust(**kw)
    if not S['ok']:
        print('LP infeasible:', S['msg']); sys.exit(1)
    plan = build_plan(S, A.sell_hour,
                      meta=dict(objective=A.objective, opponent=A.opp,
                                start_day=kw['start_day'], eff=A.eff,
                                yield_mult=A.yield_mult))
    import os
    os.makedirs(os.path.dirname(A.out), exist_ok=True)
    json.dump(plan, open(A.out, 'w'), indent=1)
    print(f"wrote {A.out}: money ${S['money']:,.0f}  revenue ${S['true_rev']:,.0f}  "
          f"damage ${S['true_damage']:,.0f}  solve {S['secs']:.2f}s "
          f"({S['nvar']} vars, {S['nrow']} rows)")
    tot = {it: int(round(sum(S['sells'][it]))) for it in mkt.ITEMS if sum(S['sells'][it]) > 1}
    print('  season sells:', tot)
    print('  hands/day   :', [d['hands'] for d in plan['days']])
    print('  herd d29    :', plan['days'][-1]['herd'])
    print('  plots d20   :', plan['days'][min(20 - kw["start_day"], len(plan["days"]) - 1)]['plant'])

    if A.bench:
        print('\n-- replanning cost by start day (in-game budget is ~0.5 s at hour 0) --')
        for sd in (0, 5, 10, 15, 20, 25):
            t = time.time()
            s2 = DL.solve_daily(opp_daily=opp, objective=A.objective, start_day=sd)
            print(f"   start_day={sd:2d}  {time.time()-t:.2f}s  vars {s2['nvar']:5d}  "
                  f"money ${s2['money']:,.0f}")
