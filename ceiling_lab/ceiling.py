"""Coarse upper-bound model of the kaggriculture economy at DAILY resolution.

  variables   n_L >= 0   cycles of crop line L run over the season
              m_A >= 0   animals of type/variant A, placed on day P_PLACE

  net market position of item i:
      S_i = sum n*out[i] - sum n*inp[i]                       (may be < 0 -> we buy)

  maximise    sum_i R_i(S_i) - seeds - livestock - wage(k) - land
  s.t.        sum n*h        <= H(k)                 [labour, unit-hours]
              sum n*td       <= TD                   [tile-days]
              n_L            <= tiles * maxcyc_L     [a tile can only run so many cycles]
              sum m_A        <= tiles                [one animal per tile]

R_i comes from absorb.py (exact engine price rule, day-by-day, two selling policies).
"""
import sys, math
import numpy as np
from scipy.optimize import minimize, linprog
import mkt, absorb, lines as LN

P_PLACE = 3          # day animals are placed
LOGI = 4.0           # per-unit-day walk-out / shed-trip overhead (unit-hours)
FERT_HANDLING = 0.25  # unit-hours to move one fertilizer unit from shed to the crop


def animal_line(kind, p=P_PLACE, care=True):
    first = LN.ANIMAL_FIRST[kind]
    interval = {"GOOSE": 1, "COW": 2, "SHEEP": 3}[kind]
    maxheld = {"GOOSE": 4, "COW": 6, "SHEEP": 6}[kind]
    prod = {"GOOSE": "EGG", "COW": "MILK", "SHEEP": "WOOL"}[kind]
    days = [d for d in range(p + first - 1, 29) if (d - p - first + 1) % interval == 0]
    total, pending = 0, 0
    for d in range(p, 29):
        if d in days:
            total += min(maxheld, 1 + (pending if care else 0))
            pending = 0
        if care:
            pending += 1
    ndays = 30 - p
    nharv = math.ceil(total / maxheld) if total else 0
    hours = 3 + ndays * (1 + (1 if care else 0) + 1 + 1) + nharv
    return dict(td=ndays, h=hours, out={prod: total, "FERTILIZER": 29 - p},
                inp={"WHEAT": ndays}, cash=LN.ANIMAL_COST[kind], maxcyc=1.0, animal=1)


def build_lines(p=P_PLACE, move_mult=1.0, fert_handling=FERT_HANDLING):
    L = {}
    for name, d in LN.LINES.items():
        maxcyc = 1 + d["last"] // d["cyc"]
        h = d["act"] + move_mult * d["vis"] + fert_handling * sum(d["inp"].values())
        L[name] = dict(td=d["td"], h=h, out=dict(d["out"]), inp=dict(d["inp"]),
                       cash=d["cash"], maxcyc=maxcyc, animal=0)
    for kind in ("GOOSE", "COW", "SHEEP"):
        for care in (True, False):
            a = animal_line(kind, p, care)
            a["h"] = 3 + (a["td"]) * (1 + (1 if care else 0) + 1 + move_mult) + \
                math.ceil(sum(v for k2, v in a["out"].items() if k2 != "FERTILIZER") /
                          {"GOOSE": 4, "COW": 6, "SHEEP": 6}[kind])
            L[f"{kind}{'_care' if care else '_plain'}"] = a
    return L


# ---------------- revenue curves -------------------------------------------- #
def buy_cost(item, n, first=0, last=26):
    inv = float(mkt.I0); cost = 0.0; carry = 0.0
    nd = last - first + 1
    for d in range(30):
        inv -= mkt.DRAIN_BY_DAY[d][item]
        if first <= d <= last:
            carry += n / nd
            take = int(carry); carry -= take
            for _ in range(take):
                cost += mkt.price(item, inv - 1); inv -= 1
    return cost


def concave_envelope(pts):
    pts = sorted(pts); hull = []
    for q, r in pts:
        while len(hull) >= 2:
            (q1, r1), (q2, r2) = hull[-2], hull[-1]
            if (r2 - r1) * (q - q2) <= (r - r2) * (q2 - q1): hull.pop()
            else: break
        hull.append((q, r))
    return [q for q, _ in hull], [r for _, r in hull]


def build_revenue(policy="FLOW", opp_daily=None, sym=False, qmax=2400, step=20):
    hold = 1.0 if policy == "HOLD" else 0.0
    out = {}
    for it in mkt.ITEMS:
        pts = []
        if it in ("WHEAT", "FERTILIZER"):
            for q in range(-2400, 0, step):
                pts.append((q, -buy_cost(it, -q)))
        for q in range(0, qmax + 1, step):
            if sym:
                w = absorb.profile(it)
                od = [q * (1 - hold) * w[d] for d in range(30)]; od[29] += q * hold
                r, _, _ = absorb.simulate(it, q, od, hold)
            else:
                r, _, _ = absorb.simulate(it, q, opp_daily.get(it) if opp_daily else None, hold)
            pts.append((q, r))
        out[it] = concave_envelope(pts)
    return out


def rev_of(curve, q):
    qs, rs = curve
    if q <= qs[0]:
        m = (rs[1] - rs[0]) / (qs[1] - qs[0]); return rs[0] + m * (q - qs[0])
    if q >= qs[-1]:
        m = (rs[-1] - rs[-2]) / (qs[-1] - qs[-2]); return rs[-1] + m * (q - qs[-1])
    i = int(np.searchsorted(qs, q)) - 1
    t = (q - qs[i]) / (qs[i + 1] - qs[i])
    return rs[i] * (1 - t) + rs[i + 1] * t


def mr_of(curve, q):
    qs, rs = curve
    i = min(max(int(np.searchsorted(qs, q)) - 1, 0), len(qs) - 2)
    return (rs[i + 1] - rs[i]) / (qs[i + 1] - qs[i])


# ---------------- solver ----------------------------------------------------- #
def lp_solve(curves, k, tiles, land_cost, p=P_PLACE, logi=LOGI, move_mult=1.0,
             td_cap=None, H_extra=0.0, TD_extra=0.0):
    """Exact LP.  Each item's concave revenue curve is broken into linear SEGMENTS
    (sell segments with decreasing price, buy segments with increasing cost), so the
    whole concave programme becomes a plain linear programme.

      max  sum_ij p_ij y_ij  -  sum_ij c_ij z_ij  -  sum_L n_L cash_L
      s.t. sum_L n_L h_L                   <= H(k)
           sum_L n_L td_L                  <= TD
           sum_animals n_L                 <= tiles
           n_L                             <= tiles * maxcyc_L
           sum_j y_ij - sum_j z_ij         <= sum_L n_L (out-inp)_iL     for each item
           0 <= y_ij <= width, 0 <= z_ij <= width
    """
    L = build_lines(p, move_mult)
    names = list(L)
    H = LN.labour_hours(k, logi) + H_extra
    TD = (td_cap if td_cap is not None else tiles * 30) + TD_extra
    nL = len(names)
    A_h = np.array([L[n]["h"] for n in names], dtype=float)
    A_td = np.array([L[n]["td"] for n in names], dtype=float)
    A_an = np.array([L[n]["animal"] for n in names], dtype=float)
    cash = np.array([L[n]["cash"] for n in names], dtype=float)
    ub_n = np.array([tiles * L[n]["maxcyc"] if not L[n]["animal"] else tiles
                     for n in names], dtype=float)
    M = np.zeros((len(mkt.ITEMS), nL))
    for j, n in enumerate(names):
        for it, v in L[n]["out"].items(): M[mkt.ITEMS.index(it), j] += v
        for it, v in L[n]["inp"].items(): M[mkt.ITEMS.index(it), j] -= v

    segs = {}          # item -> list of (price, width, sign) ; sign +1 sell, -1 buy
    for it in mkt.ITEMS:
        qs, rs = curves[it]
        s = []
        for a in range(len(qs) - 1):
            w = qs[a + 1] - qs[a]
            pr = (rs[a + 1] - rs[a]) / w
            if pr <= 0: continue
            sign = 1.0 if qs[a] >= 0 else (-1.0 if qs[a + 1] <= 0 else 1.0)
            s.append((pr, w, sign))
        segs[it] = s
    cols, seg_index = [], {}
    for it in mkt.ITEMS:
        seg_index[it] = []
        for (pr, w, sign) in segs[it]:
            seg_index[it].append(len(cols)); cols.append((it, pr, w, sign))
    nS = len(cols)
    c = np.concatenate([cash, np.array([-pr * sign for (_, pr, _, sign) in cols])])
    rows, rhs = [], []
    r = np.zeros(nL + nS); r[:nL] = A_h; rows.append(r); rhs.append(H)
    r = np.zeros(nL + nS); r[:nL] = A_td; rows.append(r); rhs.append(TD)
    r = np.zeros(nL + nS); r[:nL] = A_an; rows.append(r); rhs.append(float(tiles))
    for i, it in enumerate(mkt.ITEMS):
        r = np.zeros(nL + nS)
        r[:nL] = -M[i]
        for jj in seg_index[it]:
            r[nL + jj] = cols[jj][3]
        rows.append(r); rhs.append(0.0)
    bounds = [(0, u) for u in ub_n] + [(0, w) for (_, _, w, _) in cols]
    res = linprog(c, A_ub=np.array(rows), b_ub=np.array(rhs), bounds=bounds,
                  method="highs")
    x = res.x[:nL]
    y = res.x[nL:]
    gross = -res.fun
    S = M @ x
    sold = {it: sum(y[jj] * cols[jj][3] for jj in seg_index[it]) for it in mkt.ITEMS}
    rev = {it: sum(y[jj] * cols[jj][1] * cols[jj][3] for jj in seg_index[it])
           for it in mkt.ITEMS}
    duals = res.ineqlin.marginals if hasattr(res, "ineqlin") else None
    return dict(names=names, x=x, S=S, sold=sold, rev=rev, gross=gross,
                money=gross - LN.wage_total(k) - land_cost + 3000,
                labour_used=A_h @ x, labour_cap=H, td_used=A_td @ x, td_cap=TD,
                an_used=A_an @ x, an_cap=tiles, wage=LN.wage_total(k), land=land_cost,
                L=L, M=M, curves=curves, k=k, tiles=tiles,
                lam=-duals[0] if duals is not None else 0.0,
                mu=-duals[1] if duals is not None else 0.0,
                nu=-duals[2] if duals is not None else 0.0)


def _core(curves, k, tiles, land_cost, p, logi, move_mult, td_cap, H_extra=0.0,
          TD_extra=0.0, iters=400):
    """Frank-Wolfe on the concave programme (kept as a cross-check of the LP)."""
    L = build_lines(p, move_mult)
    names = list(L)
    H = LN.labour_hours(k, logi) + H_extra
    TD = (td_cap if td_cap is not None else tiles * 30) + TD_extra
    A_h = np.array([L[n]["h"] for n in names], dtype=float)
    A_td = np.array([L[n]["td"] for n in names], dtype=float)
    A_an = np.array([L[n]["animal"] for n in names], dtype=float)
    cash = np.array([L[n]["cash"] for n in names], dtype=float)
    ub = np.array([tiles * L[n]["maxcyc"] if not L[n]["animal"] else tiles
                   for n in names], dtype=float)
    M = np.zeros((len(mkt.ITEMS), len(names)))
    for j, n in enumerate(names):
        for it, v in L[n]["out"].items(): M[mkt.ITEMS.index(it), j] += v
        for it, v in L[n]["inp"].items(): M[mkt.ITEMS.index(it), j] -= v

    def profit(x):
        S = M @ x
        return sum(rev_of(curves[it], S[i]) for i, it in enumerate(mkt.ITEMS)) - cash @ x

    def grad(x):
        S = M @ x
        pr = np.array([mr_of(curves[it], S[i]) for i, it in enumerate(mkt.ITEMS)])
        return M.T @ pr - cash

    A_ub = np.vstack([A_h, A_td, A_an])
    b_ub = np.array([H, TD, float(tiles)])
    x = np.zeros(len(names))
    for t in range(iters):
        g = grad(x)
        r = linprog(-g, A_ub=A_ub, b_ub=b_ub, bounds=list(zip(np.zeros_like(ub), ub)),
                    method="highs")
        if not r.success:
            break
        s = r.x
        d = s - x
        v0 = profit(x)
        best_g, best_v = 0.0, v0
        grid = list(np.geomspace(1e-4, 1.0, 60))
        for gm in grid:
            v = profit(x + gm * d)
            if v > best_v: best_v, best_g = v, gm
        if best_g > 0:                      # local refine around the best gamma
            for gm in np.linspace(max(best_g * 0.5, 0), min(best_g * 1.5, 1.0), 30):
                v = profit(x + gm * d)
                if v > best_v: best_v, best_g = v, gm
        if best_v - v0 < 1e-6:
            break
        x = x + best_g * d
    return dict(names=names, x=x, S=M @ x, gross=profit(x), M=M, L=L,
                A_h=A_h, A_td=A_td, A_an=A_an, H=H, TD=TD)


def solve(curves, k, tiles, land_cost, p=P_PLACE, logi=LOGI, move_mult=1.0, td_cap=None):
    return lp_solve(curves, k, tiles, land_cost, p, logi, move_mult, td_cap)


def report(sol, title, opp_daily=None):
    print(f"\n=== {title} ===")
    print(f"revenue-seeds-livestock ${sol['gross']:,.0f} | wages ${sol['wage']:,} | "
          f"land ${sol['land']:,} | +3000 start  ->  END MONEY ${sol['money']:,.0f}")
    print(f"labour {sol['labour_used']:.0f}/{sol['labour_cap']:.0f} "
          f"({100*sol['labour_used']/sol['labour_cap']:.0f}%)  "
          f"tile-days {sol['td_used']:.0f}/{sol['td_cap']:.0f} "
          f"({100*sol['td_used']/sol['td_cap']:.0f}%)  "
          f"animals {sol['an_used']:.0f}/{sol['an_cap']}  |  "
          f"shadow: labour ${sol['lam']:.1f}/unit-h, tile ${sol['mu']:.1f}/tile-day")
    print(f"{'line':14s} {'n':>7s} {'unit-h':>8s} {'tile-d':>7s}  output")
    for n, v in sorted(zip(sol['names'], sol['x']), key=lambda t: -t[1]):
        if v < 0.5: continue
        Ln = sol['L'][n]
        outs = ", ".join(f"{it} {v*q:.0f}" for it, q in Ln['out'].items())
        print(f"{n:14s} {v:7.1f} {v*Ln['h']:8.0f} {v*Ln['td']:7.0f}  {outs}")
    print(f"{'item':12s} {'made':>7s} {'traded':>7s} {'revenue':>10s} {'$/u':>6s} {'marg':>6s}")
    tot = 0; units = 0
    for i, it in enumerate(mkt.ITEMS):
        s = sol['S'][i]; tr = sol['sold'].get(it, 0.0); r = sol['rev'].get(it, 0.0)
        if abs(s) < 1 and abs(tr) < 1: continue
        tot += r; units += max(tr, 0)
        print(f"{it:12s} {s:7.0f} {tr:7.0f} {r:10,.0f} {r/tr if tr else 0:6.1f} "
              f"{mr_of(sol['curves'][it], tr):6.1f}")
    print(f"{'TOTAL':12s} {'':7s} {units:7.0f} {tot:10,.0f}   "
          f"(${tot/max(units,1):.0f}/unit sold)")
    print(f"peak shed throughput needed ~ {units/22:.0f} units/day "
          f"(free path via end-of-day auto-drop caps at ~100/day)")
    return tot
