"""Market absorption: how much of each item can be sold over 30 days, and for how much.

Three selling policies, all simulated day-by-day against the exact engine price rule
(including the "$1 sales do not increase market inventory" rule, L657-659):

  FLOW  : sell drain-proportionally over days >= FIRST_SELL_DAY (a seller with no
          storage; this is what the shed cap of 100 forces on you in practice)
  HOLD  : withhold everything and dump on the last day (step 718).  Because price is a
          pure function of inventory and the town drain only ever lowers inventory,
          this is the exact revenue-maximising timing for a fixed quantity => a rigorous
          UPPER BOUND on what any seller can get for Q units.
  MIX(h): sell (1-h) of the quantity as FLOW and h at the end.
"""
import mkt

FIRST_SELL_DAY = 8


def profile(item, first=FIRST_SELL_DAY):
    w = [0.0] * 30
    for d in range(first, 30):
        w[d] = mkt.DRAIN_BY_DAY[d][item]
    if sum(w) <= 0:
        for d in range(first, 30):
            w[d] = 1.0
    s = sum(w)
    return [x / s for x in w]


def simulate(item, my_total, opp_daily=None, hold=0.0, first=FIRST_SELL_DAY):
    """Return (my_revenue, opp_revenue, final_inventory).
    opp_daily: list of 30 opponent sales per day (None = no opponent)."""
    w = profile(item, first)
    mine = [my_total * (1 - hold) * w[d] for d in range(30)]
    mine[29] += my_total * hold
    opp = opp_daily or [0.0] * 30
    inv = float(mkt.I0)
    myrev = oprev = 0.0
    carry_me = carry_op = 0.0
    for d in range(30):
        inv -= mkt.DRAIN_BY_DAY[d][item]
        carry_me += mine[d]; carry_op += opp[d]
        n_me = int(carry_me); carry_me -= n_me
        n_op = int(carry_op); carry_op -= n_op
        # interleave the two sellers unit by unit (engine does per-unit lockstep)
        i = j = 0
        while i < n_me or j < n_op:
            if i < n_me:
                p = mkt.price(item, inv); myrev += p
                if p > mkt.FLOOR: inv += 1
                i += 1
            if j < n_op:
                p = mkt.price(item, inv); oprev += p
                if p > mkt.FLOOR: inv += 1
                j += 1
    return myrev, oprev, inv


def rev_curve(item, qmax, step=10, opp_daily=None, hold=0.0, sym=False):
    """Cumulative revenue table R[q] on a grid; sym=True -> the opponent mirrors me."""
    qs, rs = [], []
    for q in range(0, qmax + 1, step):
        if sym:
            w = profile(item)
            od = [q * (1 - hold) * w[d] for d in range(30)]
            od[29] += q * hold
            r, _, _ = simulate(item, q, od, hold)
        else:
            r, _, _ = simulate(item, q, opp_daily, hold)
        qs.append(q); rs.append(r)
    return qs, rs


def interp(qs, rs, q):
    if q <= qs[0]: return rs[0]
    if q >= qs[-1]:
        # linear extrapolation at the last marginal price (>= $1)
        m = (rs[-1] - rs[-2]) / (qs[-1] - qs[-2])
        return rs[-1] + m * (q - qs[-1])
    lo = 0; hi = len(qs) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if qs[mid] <= q: lo = mid
        else: hi = mid
    t = (q - qs[lo]) / (qs[hi] - qs[lo])
    return rs[lo] * (1 - t) + rs[hi] * t


def q_at_price(item, frac, hold=0.0, sellers=1, qmax=4000):
    """Units ONE seller can sell before the marginal price drops below frac*base."""
    target = frac * mkt.MP[item]["base"]
    lo, hi = 0, qmax
    while hi - lo > 1:
        mid = (lo + hi) // 2
        r1, _, _ = simulate(item, mid, hold=hold) if sellers == 1 else (None,) * 3
        if sellers == 2:
            w = profile(item)
            od = [mid * (1 - hold) * w[d] for d in range(30)]; od[29] += mid * hold
            r1, _, _ = simulate(item, mid, od, hold)
            od2 = [(mid + 1) * (1 - hold) * w[d] for d in range(30)]; od2[29] += (mid + 1) * hold
            r2, _, _ = simulate(item, mid + 1, od2, hold)
        else:
            r2, _, _ = simulate(item, mid + 1, hold=hold)
        mr = r2 - r1
        if mr >= target: lo = mid
        else: hi = mid
    return lo


if __name__ == "__main__":
    print("=== ABSORPTION (one seller, no opponent) ===")
    print("Q50 = units before the marginal unit sells below 50% of base price\n")
    hdr = (f"{'item':12s} {'base':>5s} {'drain':>6s} | {'FLOW Q50':>8s} {'R@Q50':>8s} "
           f"{'$/u':>5s} | {'HOLD Q50':>8s} {'R@Q50':>8s} {'$/u':>5s} | {'HOLD Q1':>7s} {'R@Q1':>8s}")
    print(hdr); print('-' * len(hdr))
    for it in mkt.ITEMS:
        base = mkt.MP[it]["base"]
        qf = q_at_price(it, 0.5, hold=0.0)
        rf, _, _ = simulate(it, qf, hold=0.0)
        qh = q_at_price(it, 0.5, hold=1.0)
        rh, _, _ = simulate(it, qh, hold=1.0)
        q1 = q_at_price(it, 1.0 / base + 1e-9, hold=1.0)
        r1, _, _ = simulate(it, q1, hold=1.0)
        print(f"{it:12s} {base:5d} {mkt.CUM_DRAIN[it]:6.0f} | {qf:8d} {rf:8.0f} "
              f"{rf/max(qf,1):5.0f} | {qh:8d} {rh:8.0f} {rh/max(qh,1):5.0f} | {q1:7d} {r1:8.0f}")

    print("\n=== two symmetric sellers (each sells Q; table is ONE seller's take) ===")
    hdr = f"{'item':12s} | {'FLOW Q50':>8s} {'R':>8s} {'$/u':>5s} | {'HOLD Q50':>8s} {'R':>8s} {'$/u':>5s}"
    print(hdr); print('-' * len(hdr))
    for it in mkt.ITEMS:
        qf = q_at_price(it, 0.5, hold=0.0, sellers=2)
        w = profile(it); od = [qf * w[d] for d in range(30)]
        rf, _, _ = simulate(it, qf, od, 0.0)
        qh = q_at_price(it, 0.5, hold=1.0, sellers=2)
        od = [0.0] * 30; od[29] = qh
        rh, _, _ = simulate(it, qh, od, 1.0)
        print(f"{it:12s} | {qf:8d} {rf:8.0f} {rf/max(qf,1):5.0f} | {qh:8d} {rh:8.0f} {rh/max(qh,1):5.0f}")

    print("\n=== revenue vs quantity, one seller (FLOW / HOLD) ===")
    for it in mkt.ITEMS:
        row = [f"{it:12s}"]
        for q in (100, 200, 300, 400, 600, 900):
            rf, _, _ = simulate(it, q, hold=0.0)
            rh, _, _ = simulate(it, q, hold=1.0)
            row.append(f"{q}:{rf/1000:5.1f}k/{rh/1000:5.1f}k")
        print("  ".join(row))
