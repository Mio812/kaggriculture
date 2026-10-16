"""TIGHTENED LP: daily resolution, exact cumulative pricing.

Why the season-aggregate LP was too loose (audit_report.py): it charged 4,202 unit-hours
for r5's actual output, which r5 needed 6,652 unit-hours to produce.  At r5's ACTUAL cycle
counts the per-cycle hour coefficients were only 6% light, so the looseness was not in the
coefficients -- it was that a season-aggregate labour budget lets day-20 hours pay for
day-10 work, i.e. it silently assumed every plant is watered on exactly the right days.

This version indexes everything by day:
  n[L,d]   cycles of line L PLANTED on day d       m[A,d]   animals placed on day d
  k[t]     hands hired on day t (convex fib wage)  land[q,t] quadrant q bought on day t
  y[i,m,t] units of item i from CUMULATIVE tranche m sold on day t
  buy[i,t], stock[i,t]

per-day constraints:
  labour  sum n[L,d]*hprof_L(t-d) + animals + logi*(units) <= eff*(24 + 23*k[t])
  tiles   sum n[L,d]*occ_L(t-d) + animals <= 25 + 25*(land bought by t)
  stock   sell + internal use <= stock[t-1] + buy   (harvest only lands at END of day t)
  shed    sum_i stock[i,t] <= 100                   (overnight cap, overflow destroyed)
  cash    running balance >= 0                      (opening ramp)

PRICING is exact and needs no fixed point: the price of the q-th unit of item i sold on
day t is price(I0 - drain_i(t) + opp_cum_i(t) + q).  Cumulative tranche m (capacity W_m,
shared across all days) carries a per-day price coefficient, so selling more over the
season walks down the real curve while selling later picks up the accumulated town drain.
"""
import time
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import csr_matrix
import mkt, lines as LN

LOGI = 4.0          # walk-out / shed trip per unit-day (validated against r5's move ledger)
EFF = 1.0           # usable fraction of raw unit-hours (1.0 = perfect executor)
SHED = 100
ANIMAL_COST = {"GOOSE": 300, "COW": 400, "SHEEP": 500}
LAND_PRICES = [1000, 2000, 4000]
NDAY = 30
TR_W = [5, 5, 10, 10, 20, 20, 40, 40, 60, 80, 100, 120, 150, 200, 300]


MOVE_ALPHA = 1.0      # moves charged per work-visit
MOVE_FIXED = 4.0      # moves per unit-day that do not scale with work (zone patrol)


def crop_lines(alpha=None):
    """acts / movs are kept separate; hours = acts + alpha*movs.
    Transcribed from the engine-verified action tapes (verify_lines.py)."""
    a = MOVE_ALPHA if alpha is None else alpha
    def L(acts, movs, occ, prod, use, cash, span):
        return dict(acts=acts, movs=movs,
                    hours={t: acts.get(t, 0) + a * movs.get(t, 0)
                           for t in set(acts) | set(movs)},
                    occ=occ, prod=prod, use=use, cash=cash, span=span)
    D = {}
    D["WHEAT"] = L({0: 2, 2: 1, 3: 1, 4: 2}, {0: 1, 2: 1, 3: 1, 4: 1},
                   set(range(0, 4)), {4: {"WHEAT": 4}}, {}, 10, 4)
    D["WHEAT_f"] = L({0: 2, 2: 2.25, 3: 1, 4: 2}, {0: 1, 2: 1, 3: 1, 4: 1},
                     set(range(0, 4)), {4: {"WHEAT": 6}}, {2: {"FERTILIZER": 1}}, 10, 4)
    D["CARROT"] = L({0: 2, 2: 1, 3: 2}, {0: 1, 2: 1, 3: 1},
                    set(range(0, 3)), {3: {"CARROT": 3}}, {}, 20, 3)
    D["CARROT_f"] = L({0: 2, 2: 2.25, 3: 2}, {0: 1, 2: 1, 3: 1},
                      set(range(0, 3)), {3: {"CARROT": 4}}, {2: {"FERTILIZER": 1}}, 20, 3)
    D["MELON"] = L({0: 2, 2: 1, 4: 1, 6: 1, 7: 1, 8: 1, 9: 1, 10: 2},
                   {0: 1, 2: 1, 4: 1, 6: 1, 7: 1, 8: 1, 9: 1, 10: 1},
                   set(range(0, 10)), {10: {"MELON": 6}}, {}, 80, 10)
    D["MELON_f"] = L({0: 2, 2: 1, 4: 1, 6: 2.25, 7: 1, 8: 1, 10: 1},
                     {0: 1, 2: 1, 4: 1, 6: 1, 7: 1, 8: 1, 10: 1},
                     set(range(0, 10)), {10: {"MELON": 6}}, {6: {"FERTILIZER": 1}}, 80, 10)
    D["TOMATO"] = L({0: 2, 2: 1, 4: 1, 6: 1, 8: 1, 9: 1, 10: 1, 11: 1},
                    {0: 1, 2: 1, 4: 1, 6: 1, 8: 1, 9: 1, 10: 1, 11: 1},
                    set(range(0, 11)), {9: {"TOMATO": 2}, 11: {"TOMATO": 2}}, {}, 50, 11)
    D["TOMATO_f"] = L({0: 2, 2: 1, 4: 1, 6: 1, 7: 2.25, 8: 1, 9: 2, 10: 2.25, 11: 1},
                      {0: 1, 2: 1, 4: 1, 6: 1, 7: 1, 8: 1, 9: 1, 10: 1, 11: 1},
                      set(range(0, 11)), {9: {"TOMATO": 4}, 11: {"TOMATO": 4}},
                      {7: {"FERTILIZER": 1}, 10: {"FERTILIZER": 1}}, 50, 11)
    D["STRAW"] = L({0: 2, 2: 1, 4: 1, 6: 1, 8: 1, 10: 1, 12: 1, 14: 1, 16: 1},
                   {0: 1, 2: 1, 4: 1, 6: 1, 8: 1, 10: 1, 12: 1, 14: 1, 16: 1},
                   set(range(0, 16)), {16: {"STRAWBERRY": 4}}, {}, 100, 16)
    D["STRAW_f"] = L({0: 2, 2: 1, 4: 1, 6: 1, 8: 1, 9: 2.25, 11: 1, 12: 1,
                      13: 2.25, 15: 1, 16: 1},
                     {0: 1, 2: 1, 4: 1, 6: 1, 8: 1, 9: 1, 11: 1, 12: 1, 13: 1,
                      15: 1, 16: 1},
                     set(range(0, 16)), {12: {"STRAWBERRY": 4}, 16: {"STRAWBERRY": 4}},
                     {9: {"FERTILIZER": 1}, 13: {"FERTILIZER": 1}}, 100, 16)
    return D


def animal_profile(kind, place_day, care=True, alpha=None):
    alpha = MOVE_ALPHA if alpha is None else alpha
    first = {"GOOSE": 4, "COW": 8, "SHEEP": 6}[kind]
    interval = {"GOOSE": 1, "COW": 2, "SHEEP": 3}[kind]
    maxheld = {"GOOSE": 4, "COW": 6, "SHEEP": 6}[kind]
    item = {"GOOSE": "EGG", "COW": "MILK", "SHEEP": "WOOL"}[kind]
    hours, prod, use = {}, {}, {}
    pending, total = 0, 0
    for d in range(place_day, NDAY):
        tau = d - place_day
        # tau 0: PICKUP + BUILD + PLACE (3 acts) + the daily block
        acts_d = (3.0 if tau == 0 else 0.0) + (3.0 if care else 2.0)
        hours[d] = acts_d + alpha * 1.0
        use.setdefault(d, {})["WHEAT"] = 1
        if d >= place_day + 1:
            prod.setdefault(d - 1, {})["FERTILIZER"] = prod.get(d - 1, {}).get("FERTILIZER", 0) + 1   # 0914:夜产次日可卖(上午入仓)
        if 28 >= d >= place_day + first - 1 and (d - place_day - first + 1) % interval == 0:
            y = min(maxheld, 1 + (pending if care else 0))
            pending = 0
            if d + 1 < NDAY:
                prod.setdefault(d, {})[item] = prod.get(d, {}).get(item, 0) + y      # 0914:日终结算, 次日收获当天可卖 ⇒ 记入 d 末
                hours[d + 1] = hours.get(d + 1, 0) + 1.0   # the HARVEST action
                total += y
        if care:
            pending += 1
    return dict(hours=hours, prod=prod, use=use, cash=ANIMAL_COST[kind], total=total)


_APROF = {(A, d): animal_profile(A, d) for A in ("GOOSE", "COW", "SHEEP")
          for d in range(NDAY)}



class SRow(dict):
    """Sparse constraint row: dict {column: coefficient}."""
    __slots__ = ()

    def __setitem__(self, k, v):
        if isinstance(k, slice):
            for i in range(k.start, k.stop):
                if v:
                    dict.__setitem__(self, i, v)
            return
        if v:
            dict.__setitem__(self, k, v)
        elif k in self:
            dict.__delitem__(self, k)

    def __getitem__(self, k):
        return dict.get(self, k, 0.0)

    def copy(self):
        r = SRow()
        dict.update(r, self)
        return r


def _to_csr(rows, ncol):
    from scipy.sparse import coo_matrix
    import numpy as _np
    ri, ci, vv = [], [], []
    for i, r in enumerate(rows):
        for cix, v in r.items():
            if v:
                ri.append(i); ci.append(cix); vv.append(v)
    if not ri:
        return coo_matrix((len(rows), ncol)).tocsr()
    return coo_matrix((_np.array(vv, float),
                       (_np.array(ri), _np.array(ci))),
                      shape=(len(rows), ncol)).tocsr()


_MATRIX_CACHE = {}


def prebuild_matrices(days=range(NDAY), **kw):
    """Build and cache the constraint matrix for every start_day (call once at game
    start).  Returns the number of cached matrices."""
    for d in days:
        solve_daily(start_day=int(d), _cache_only=True, **kw)
    return len(_MATRIX_CACHE)


def offsets(opp_daily=None):
    """inv_i at the start of day t's selling = I0 - drain + opponent's cumulative sales."""
    off = {}
    for it in mkt.ITEMS:
        cum_d = 0.0
        cum_o = 0.0
        row = []
        od = (opp_daily or {}).get(it, [0.0] * NDAY)
        for t in range(NDAY):
            cum_d += mkt.DRAIN_BY_DAY[t][it]
            row.append(-cum_d + cum_o)
            cum_o += od[t]
        off[it] = row
    return off


_PRICE_CACHE = {}


def tranche_prices(off, opp_daily=None):
    """p[item][m][t] and widths; also the opponent-damage coefficient per (item, day)."""
    key = tuple(round(off[i][t], 3) for i in mkt.ITEMS for t in range(NDAY))
    hit = _PRICE_CACHE.get(key)
    if hit is not None:
        return hit
    P, dmg = {}, {}
    starts = np.concatenate([[0], np.cumsum(TR_W)[:-1]])
    for it in mkt.ITEMS:
        P[it] = np.zeros((len(TR_W), NDAY))
        offs = np.array(off[it], dtype=float)
        for m, w in enumerate(TR_W):
            c0 = starts[m]
            # inventories for every (day, unit-within-tranche) at once
            grid = (mkt.I0 + offs)[:, None] + c0 + np.arange(int(w))[None, :]
            P[it][m, :] = mkt.price_arr(it, grid).mean(axis=1)
        od = (opp_daily or {}).get(it)
        # damage is CONCAVE in our volume: once we have pushed the price down, the next
        # unit hurts the opponent less.  Index it by cumulative tranche, like the price.
        dmg[it] = np.zeros((len(TR_W), NDAY))
        if od:
            odv = np.array(od, dtype=float)
            for m in range(len(TR_W)):
                c0 = starts[m]
                inv = mkt.I0 + offs + c0
                step = mkt.price_arr(it, inv) - mkt.price_arr(it, inv + 1)
                per = odv * step
                dmg[it][m, :] = np.maximum(0.0, per[::-1].cumsum()[::-1])
    _PRICE_CACHE[key] = (P, dmg, starts)
    return P, dmg, starts


def solve_daily(opp_daily=None, objective="own", start_day=0, cash0=3000.0, eff=EFF,
                logi=LOGI, max_hands=18, tiles0=25, start_stock=None, start_state=None,
                fix_plan=None, hands_cap=None, elastic=False, yield_mult=1.0,
                move_alpha=None, move_fixed=None, _cache_only=False,
                viol_only=False, safe=False, verbose=False, land_fix=None, fix_days=None, cash_floor=0.0, cash_floor_days=99,
                fix_lines=None, fix_animals=None):
    t_start = time.time()
    _relaxed = {}
    alpha = MOVE_ALPHA if move_alpha is None else move_alpha
    walk = (MOVE_FIXED if move_fixed is None else move_fixed)
    logi = walk
    CL = crop_lines(alpha)
    _AP = {(A, d): animal_profile(A, d, True, alpha)
           for A in ('GOOSE', 'COW', 'SHEEP') for d in range(NDAY)}
    if yield_mult != 1.0:
        for _L in CL.values():
            _L['prod'] = {t: {i: v * yield_mult for i, v in dd.items()}
                          for t, dd in _L['prod'].items()}
    days = list(range(start_day, NDAY))
    ND = len(days)
    ITEMS = mkt.ITEMS
    lines = list(CL)
    ANI = ["GOOSE", "COW", "SHEEP"]
    NT = len(TR_W)
    off = offsets(opp_daily)
    P, DMG, tr_start = tranche_prices(off, opp_daily)
    ss = start_state or {}
    pre_animals = ss.get("animals", [])          # [(kind, place_day), ...] already placed
    pre_plants = ss.get("plants", [])            # [(line, plant_day), ...] already growing
    tiles_now = ss.get("tiles", tiles0)
    land_done = ss.get("land_bought", 0)

    idx, n = {}, 0

    def add(key, cnt):
        nonlocal n
        idx[key] = n
        n += cnt
        return idx[key]

    for L in lines:
        add(("n", L), ND)
    for A in ANI:
        add(("m", A), ND)
    add("k", ND)
    add("w", ND * max_hands)
    add("land", ND * 3)
    for it in ITEMS:
        add(("y", it), NT * ND)
        add(("stock", it), ND)
    for it in ("WHEAT", "FERTILIZER"):
        add(("buy", it), ND)
    NV = n

    ckey = (start_day, alpha, eff, logi, max_hands, yield_mult, tiles0)
    cached = _MATRIX_CACHE.get(ckey)
    c = np.zeros(NV)
    lb = np.zeros(NV)
    ub = np.full(NV, np.inf)
    rows, rhs, eq_rows, eq_rhs = [], [], [], []
    tags = []
    eq_tags = []

    def addrow(r, b, tag):
        rows.append(r); rhs.append(b); tags.append(tag)


    ub[idx["k"]: idx["k"] + ND] = max_hands
    ub[idx["w"]: idx["w"] + ND * max_hands] = 1.0
    ub[idx["land"]: idx["land"] + ND * 3] = 1.0

    for it in ITEMS:
        a = idx[("y", it)]
        for m in range(NT):
            for di, t in enumerate(days):
                c[a + m * ND + di] = -(P[it][m, t]
                                   + (DMG[it][m, t] if objective == "diff" else 0))
    for it in ("WHEAT", "FERTILIZER"):
        a = idx[("buy", it)]
        for di, t in enumerate(days):
            c[a + di] = mkt.price(it, mkt.I0 + off[it][t] - 1) + (
                DMG[it][0, t] if objective == "diff" else 0.0)
            ub[a + di] = 300
    for L in lines:
        a = idx[("n", L)]
        for di, d in enumerate(days):
            c[a + di] += CL[L]["cash"]
            if d + CL[L]["span"] > 29:
                ub[a + di] = 0.0
    for A in ANI:
        a = idx[("m", A)]
        for di, d in enumerate(days):
            c[a + di] += ANIMAL_COST[A]
            if d > 25:
                ub[a + di] = 0.0
    if fix_plan:
        for L in lines:
            if fix_lines is not None and L not in fix_lines:
                continue
            a = idx[("n", L)]
            for di, d in enumerate(days):
                if fix_days is not None and d not in fix_days:
                    continue
                v = float(fix_plan.get("n", {}).get((L, d), 0.0))
                lb[a + di] = v; ub[a + di] = max(v, 0.0)
        for A in ANI:
            if fix_animals is not None and A not in fix_animals:
                continue
            a = idx[("m", A)]
            for di, d in enumerate(days):
                if fix_days is not None and d not in fix_days:
                    continue
                v = float(fix_plan.get("m", {}).get((A, d), 0.0))
                lb[a + di] = v; ub[a + di] = max(v, 0.0)
    if hands_cap is not None:
        for di, d in enumerate(days):
            ub[idx["k"] + di] = float(hands_cap[d])
            for j in range(max_hands):
                if j >= hands_cap[d]:
                    ub[idx["w"] + di * max_hands + j] = 0.0
    for di in range(ND):
        for j in range(max_hands):
            c[idx["w"] + di * max_hands + j] += LN.fib(j)
        for q in range(3):
            c[idx["land"] + di * 3 + q] += LAND_PRICES[q]
            if q < land_done:
                ub[idx["land"] + di * 3 + q] = 0.0
            elif land_fix is not None and q in land_fix:
                v = land_fix[q]
                if v == 'no' or days[di] != v:
                    ub[idx["land"] + di * 3 + q] = 0.0
                else:
                    lb[idx["land"] + di * 3 + q] = 1.0
                    ub[idx["land"] + di * 3 + q] = 1.0

    if cached is None:
        def R():
            return SRow()

        # k[t] = sum_j w[t,j]
        for di in range(ND):
            r = R(); r[idx["k"] + di] = 1.0
            for j in range(max_hands):
                r[idx["w"] + di * max_hands + j] = -1.0
            eq_rows.append(r); eq_rhs.append(0.0); eq_tags.append('k_d%d' % di)

        # cumulative tranche capacity (this is what makes over-selling self-limiting)
        for it in ITEMS:
            a = idx[("y", it)]
            for m, w in enumerate(TR_W):
                r = R()
                r[a + m * ND: a + m * ND + ND] = 1.0
                addrow(r, float(w), 'tranche')

        # labour per day
        for di, t in enumerate(days):
            r = R()
            for L in lines:
                a = idx[("n", L)]
                for dj, d in enumerate(days):
                    if (t - d) in CL[L]["hours"]:
                        r[a + dj] += CL[L]["hours"][t - d]
            for A in ANI:
                a = idx[("m", A)]
                for dj, d in enumerate(days):
                    if d <= t:
                        r[a + dj] += _AP[(A, d)]["hours"].get(t, 0.0)
            fixed = sum(_AP[(A, d)]["hours"].get(t, 0.0) for A, d in pre_animals)
            fixed += sum(CL[L]["hours"].get(t - d, 0.0) for L, d in pre_plants)
            avail = (24.0 if t < 29 else 23.0) * eff - logi
            per_hand = (23.0 if t < 29 else 22.0) * eff - logi
            r[idx["k"] + di] -= per_hand
            addrow(r, avail, 'labour_d%d' % t)

        # tiles per day
        for di, t in enumerate(days):
            r = R()
            for L in lines:
                a = idx[("n", L)]
                for dj, d in enumerate(days):
                    if (t - d) in CL[L]["occ"]:
                        r[a + dj] += 1.0
            for A in ANI:
                a = idx[("m", A)]
                for dj, d in enumerate(days):
                    if d <= t:
                        r[a + dj] += 1.0
            for dj, d in enumerate(days):
                if d <= t:
                    for q in range(3):
                        r[idx["land"] + dj * 3 + q] -= 25.0
            used = sum(1 for L, d in pre_plants if (t - d) in CL[L]["occ"])
            used += sum(1 for A, d in pre_animals if d <= t)
            addrow(r, 0.0, 'tiles_d%d' % t)

        for q in range(2):
            r = R()
            for dj in range(ND):
                r[idx["land"] + dj * 3 + q + 1] = 1.0
                r[idx["land"] + dj * 3 + q] = -1.0
            addrow(r, 0.0, 'landorder')
        for q in range(3):
            r = R()
            for dj in range(ND):
                r[idx["land"] + dj * 3 + q] = 1.0
            addrow(r, 1.0, 'landonce')

        def prod_use_row(r, it, t, sign_prod=-1.0, sign_use=1.0):
            const = 0.0
            for L in lines:
                a = idx[("n", L)]
                for dj, d in enumerate(days):
                    tau = t - d
                    r[a + dj] += sign_prod * CL[L]["prod"].get(tau, {}).get(it, 0)
                    r[a + dj] += sign_use * CL[L]["use"].get(tau, {}).get(it, 0)
            for A in ANI:
                a = idx[("m", A)]
                for dj, d in enumerate(days):
                    if d <= t:
                        pr = _AP[(A, d)]
                        r[a + dj] += sign_prod * pr["prod"].get(t, {}).get(it, 0) * (
                            yield_mult if it != 'FERTILIZER' else 1.0)
                        r[a + dj] += sign_use * pr["use"].get(t, {}).get(it, 0)
            for L, d in pre_plants:
                const += sign_prod * CL[L]["prod"].get(t - d, {}).get(it, 0)
                const += sign_use * CL[L]["use"].get(t - d, {}).get(it, 0)
            for A, d in pre_animals:
                if d <= t:
                    pr = _AP[(A, d)]
                    const += sign_prod * pr["prod"].get(t, {}).get(it, 0)
                    const += sign_use * pr["use"].get(t, {}).get(it, 0)
            return const

        # stock recursion
        for it in ITEMS:
            a_y = idx[("y", it)]; a_k = idx[("stock", it)]
            a_b = idx[("buy", it)] if it in ("WHEAT", "FERTILIZER") else None
            for di, t in enumerate(days):
                r = R()
                r[a_k + di] = 1.0
                if di > 0:
                    r[a_k + di - 1] = -1.0
                for m in range(NT):
                    r[a_y + m * ND + di] = 1.0
                if a_b is not None:
                    r[a_b + di] = -1.0
                const = prod_use_row(r, it, t)
                base = float((start_stock or {}).get(it, 0)) if di == 0 else 0.0
                eq_rows.append(r); eq_rhs.append(0.0); eq_tags.append('stock_%s_d%d' % (it, t))

        # shed cap
        for di in range(ND):
            r = R()
            for it in ITEMS:
                r[idx[("stock", it)] + di] = 1.0
            addrow(r, float(SHED), 'shed_d%d' % di)

        # sales + internal use must come from yesterday's shed (+ today's purchases)
        for it in ITEMS:
            a_y = idx[("y", it)]; a_k = idx[("stock", it)]
            a_b = idx[("buy", it)] if it in ("WHEAT", "FERTILIZER") else None
            for di, t in enumerate(days):
                r = R()
                for m in range(NT):
                    r[a_y + m * ND + di] = 1.0
                const = 0.0
                for L in lines:
                    a = idx[("n", L)]
                    for dj, d in enumerate(days):
                        r[a + dj] += CL[L]["use"].get(t - d, {}).get(it, 0)
                for A in ANI:
                    a = idx[("m", A)]
                    for dj, d in enumerate(days):
                        if d <= t:
                            r[a + dj] += _AP[(A, d)]["use"].get(t, {}).get(it, 0)
                for L, d in pre_plants:
                    const += CL[L]["use"].get(t - d, {}).get(it, 0)
                for A, d in pre_animals:
                    if d <= t:
                        const += _AP[(A, d)]["use"].get(t, {}).get(it, 0)
                if di > 0:
                    r[a_k + di - 1] = -1.0
                if a_b is not None:
                    r[a_b + di] = -1.0
                base = float((start_stock or {}).get(it, 0)) if di == 0 else 0.0
                addrow(r, 0.0, 'sellavail_%s_d%d' % (it, t))

        # cash: running balance >= 0
        cum = R()
        for di, t in enumerate(days):
            for it in ITEMS:
                a_y = idx[("y", it)]
                for m in range(NT):
                    cum[a_y + m * ND + di] -= P[it][m, t]
            for it in ("WHEAT", "FERTILIZER"):
                cum[idx[("buy", it)] + di] += mkt.price(it, mkt.I0 + off[it][t] - 1)
            for L in lines:
                cum[idx[("n", L)] + di] += CL[L]["cash"]
            for A in ANI:
                cum[idx[("m", A)] + di] += ANIMAL_COST[A]
            for j in range(max_hands):
                cum[idx["w"] + di * max_hands + j] += LN.fib(j)
            for q in range(3):
                cum[idx["land"] + di * 3 + q] += LAND_PRICES[q]
            addrow(cum.copy(), 0.0, 'cash_d%d' % t)

        _MATRIX_CACHE[ckey] = (_to_csr(rows, NV), _to_csr(eq_rows, NV),
                               list(tags), list(rhs), list(eq_rhs),
                               list(eq_tags), rows, eq_rows)
    A_ub_m, A_eq_m, tags, rhs0, eq_rhs0, eq_tags, rows, eq_rows = _MATRIX_CACHE[ckey]
    rhs = list(rhs0); eq_rhs = list(eq_rhs0)
    _ti = {t: i for i, t in enumerate(tags)}
    _ei = {t: i for i, t in enumerate(eq_tags)}
    _STATE_FREE = True
    for t in days:
        fixed = sum(_AP[(A, d)]['hours'].get(t, 0.0) for A, d in pre_animals)
        fixed += sum(CL[L]['hours'].get(t - d, 0.0) for L, d in pre_plants)
        rhs[_ti['labour_d%d' % t]] -= fixed
        used = sum(1 for L, d in pre_plants if (t - d) in CL[L]['occ'])
        used += sum(1 for A, d in pre_animals if d <= t)
        rhs[_ti['tiles_d%d' % t]] += float(tiles_now) - used
        rhs[_ti['cash_d%d' % t]] += float(cash0) - (float(cash_floor) if t <= cash_floor_days else 0.0)
    for it in ITEMS:
        for di, t in enumerate(days):
            cst = 0.0
            for L, d in pre_plants:
                cst += CL[L]['use'].get(t - d, {}).get(it, 0)
            for A, d in pre_animals:
                if d <= t:
                    cst += _AP[(A, d)]['use'].get(t, {}).get(it, 0)
            base = float((start_stock or {}).get(it, 0)) if di == 0 else 0.0
            rhs[_ti['sellavail_%s_d%d' % (it, t)]] += base - cst
            cst2 = 0.0
            for L, d in pre_plants:
                cst2 -= CL[L]['prod'].get(t - d, {}).get(it, 0)
                cst2 += CL[L]['use'].get(t - d, {}).get(it, 0)
            for A, d in pre_animals:
                if d <= t:
                    cst2 -= _AP[(A, d)]['prod'].get(t, {}).get(it, 0)
                    cst2 += _AP[(A, d)]['use'].get(t, {}).get(it, 0)
            eq_rhs[_ei['stock_%s_d%d' % (it, t)]] += base - cst2
    if elastic:
        M = len(rows)
        dense = np.zeros((M, NV))
        for _i, _r in enumerate(rows):
            for _cix, _v in _r.items():
                dense[_i, _cix] = _v
        A = np.hstack([dense, -np.eye(M)])
        c = np.concatenate([c, np.full(M, 1e5)])
        lb = np.concatenate([lb, np.zeros(M)])
        ub = np.concatenate([ub, np.full(M, np.inf)])
        deq = np.zeros((len(eq_rows), NV))
        for _i, _r in enumerate(eq_rows):
            for _cix, _v in _r.items():
                deq[_i, _cix] = _v
        eq_rows = list(np.hstack([deq, np.zeros((len(eq_rows), M))]))
        rows = list(A)
        cached = None
    if elastic:
        res = linprog(c, A_ub=csr_matrix(np.array(rows)), b_ub=np.array(rhs),
                      A_eq=csr_matrix(np.array(eq_rows)), b_eq=np.array(eq_rhs),
                      bounds=list(zip(lb, ub)), method="highs")
        if not res.success:
            return dict(ok=False, msg=res.message)
        M = len(tags); sl = res.x[-M:]
        viol = {}
        for tg, v in zip(tags, sl):
            if v > 1e-6:
                viol[tg] = viol.get(tg, 0.0) + v
        if viol_only:
            return dict(ok=True, elastic=True, viol=viol)
        res.x = res.x[:-M]
        _relaxed = viol
    if _cache_only:
        return dict(ok=True, cached=True)
    if not elastic:
        res = linprog(c, A_ub=A_ub_m, b_ub=np.array(rhs),
                      A_eq=A_eq_m, b_eq=np.array(eq_rhs),
                      bounds=list(zip(lb, ub)), method="highs")
    if not elastic and not res.success:
        if safe and not elastic:
            kw = dict(opp_daily=opp_daily, objective=objective,
                      start_day=start_day, cash0=cash0, eff=eff,
                      logi=logi, max_hands=max_hands, tiles0=tiles0,
                      start_stock=start_stock, start_state=start_state, land_fix=land_fix, fix_days=fix_days, cash_floor=cash_floor, cash_floor_days=cash_floor_days, fix_lines=fix_lines, fix_animals=fix_animals,
                      fix_plan=fix_plan, hands_cap=hands_cap,
                      yield_mult=yield_mult, move_alpha=move_alpha,
                      move_fixed=move_fixed, elastic=True)
            return solve_daily(**kw)
        return dict(ok=False, msg=res.message)
    if elastic:
        M = len(tags); sl = res.x[-M:]
        viol = {}
        for tg, v in zip(tags, sl):
            if v > 1e-6:
                viol[tg] = viol.get(tg, 0.0) + v
        if viol_only:
            return dict(ok=True, elastic=True, viol=viol)
        res.x = res.x[:-M]
        _relaxed = viol
    x = res.x
    sells = {it: [float(sum(x[idx[("y", it)] + m * ND + di] for m in range(NT)))
                  for di in range(ND)] for it in ITEMS}
    buys = {it: [float(x[idx[("buy", it)] + di]) for di in range(ND)]
            for it in ("WHEAT", "FERTILIZER")}
    my_daily = {it: [0.0] * NDAY for it in ITEMS}
    buy_daily = {it: [0.0] * NDAY for it in ITEMS}
    for it in ITEMS:
        for di, d in enumerate(days):
            my_daily[it][d] = sells[it][di]
    for it in buys:
        for di, d in enumerate(days):
            buy_daily[it][d] = buys[it][di]
    true_rev, true_dmg, buy_spend = true_value(my_daily, buy_daily, opp_daily)
    costs = buy_spend
    for L in lines:
        costs += CL[L]["cash"] * float(sum(x[idx[("n", L)]: idx[("n", L)] + ND]))
    for A in ANI:
        costs += ANIMAL_COST[A] * float(sum(x[idx[("m", A)]: idx[("m", A)] + ND]))
    wages = sum(LN.fib(j) * x[idx["w"] + di * max_hands + j]
                for di in range(ND) for j in range(max_hands))
    landc = sum(LAND_PRICES[q] * x[idx["land"] + di * 3 + q]
                for di in range(ND) for q in range(3))
    costs += wages + landc
    duals = {}
    try:
        mg = res.ineqlin.marginals
        for tg, m in zip(tags, mg):
            duals[tg] = duals.get(tg, 0.0) + float(-m)
    except Exception:
        pass
    return dict(ok=True, relaxed=_relaxed, res=res, x=x, idx=idx, days=days, lines=lines, ANI=ANI, CL=CL, duals=duals, tags=tags,
                NT=NT, ND=ND, max_hands=max_hands, sells=my_daily, buys=buy_daily,
                true_rev=true_rev, true_damage=true_dmg, costs=costs, wages=wages,
                land_cost=landc, money=cash0 + true_rev - costs,
                lp_internal=cash0 - res.fun, secs=time.time() - t_start,
                nvar=NV, nrow=len(rows) + len(eq_rows), P=P, DMG=DMG, off=off)


def true_value(my_daily, buy_daily=None, opp_daily=None):
    """Replay a daily sell/buy schedule through the engine-exact price rule."""
    rev = dmg = spend = 0.0
    for it in mkt.ITEMS:
        od = (opp_daily or {}).get(it, [0.0] * NDAY)
        bd = (buy_daily or {}).get(it, [0.0] * NDAY)
        md = my_daily.get(it, [0.0] * NDAY)
        inv = float(mkt.I0); cm = co = cb = 0.0
        for d in range(NDAY):
            inv -= mkt.DRAIN_BY_DAY[d][it]
            cb += bd[d]; nb = int(cb); cb -= nb
            for _ in range(nb):
                spend += mkt.price(it, inv - 1); inv -= 1
            cm += md[d]; co += od[d]
            nm = int(cm); cm -= nm
            no = int(co); co -= no
            i = j = 0
            while i < nm or j < no:
                if i < nm:
                    p = mkt.price(it, inv); rev += p
                    if p > mkt.FLOOR: inv += 1
                    i += 1
                if j < no:
                    p = mkt.price(it, inv)
                    if p > mkt.FLOOR: inv += 1
                    j += 1
        if any(od):
            r0 = r1 = 0.0
            for withme in (False, True):
                inv2 = float(mkt.I0); co = cm2 = cb2 = 0.0; acc = 0.0
                for d in range(NDAY):
                    inv2 -= mkt.DRAIN_BY_DAY[d][it]
                    if withme:
                        cb2 += bd[d]; nb2 = int(cb2); cb2 -= nb2
                        inv2 -= nb2          # our purchases pull inventory DOWN too
                    co += od[d]; no = int(co); co -= no
                    nm = 0
                    if withme:
                        cm2 += md[d]; nm = int(cm2); cm2 -= nm
                    i = j = 0
                    while i < nm or j < no:
                        if i < nm:
                            p = mkt.price(it, inv2)
                            if p > mkt.FLOOR: inv2 += 1
                            i += 1
                        if j < no:
                            p = mkt.price(it, inv2); acc += p
                            if p > mkt.FLOOR: inv2 += 1
                            j += 1
                if withme: r1 = acc
                else: r0 = acc
            dmg += r0 - r1
    return rev, dmg, spend
