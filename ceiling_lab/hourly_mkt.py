"""Intra-day (hourly) market model: 720 slots, drains at steps %4==0 (shops) and %24==0
(town centre), market phase BEFORE the drain of that step, two sellers in per-unit
lockstep (player 0 commits first).  Validated against real tape games."""
import pickle
import numpy as np
import mkt

SHOPS = mkt.SHOPS
CENTER = mkt.CENTER
NSTEP = 719


def drain_at(step, shops):
    """Units removed by the town at this step, given the shop instances live now."""
    d = {}
    if step % 4 == 0:
        for name in shops:
            prods = SHOPS[name]
            m = 2 if len(prods) == 1 else 1
            for it in prods:
                d[it] = d.get(it, 0) + m
    if step % 24 == 0:
        for it in CENTER:
            d[it] = d.get(it, 0) + 1
    return d


def simulate(my, opp, shops_by_day, buys=None, opp_buys=None, items=None):
    """my/opp: {item: [720 ints]}.  Returns (my revenue, opp revenue, inv_by_step)."""
    items = items or mkt.ITEMS
    inv = {it: float(mkt.I0) for it in items}
    r0 = r1 = 0.0
    for t in range(NSTEP):
        day = t // 24
        for it in items:
            n0 = int(my.get(it, ())[t]) if my.get(it) is not None else 0
            n1 = int(opp.get(it, ())[t]) if opp.get(it) is not None else 0
            for bd in (buys, opp_buys):
                if bd:
                    nb = int(bd.get(it, [0] * 720)[t])
                    inv[it] -= nb
            i = j = 0
            while i < n0 or j < n1:
                # engine L584-626: BOTH players are quoted on the same pre-commit
                # inventory for this unit tick, then player 0 commits, then player 1
                p = mkt.price(it, inv[it])
                if i < n0:
                    r0 += p
                    if p > mkt.FLOOR:
                        inv[it] += 1
                    i += 1
                if j < n1:
                    r1 += p
                    if p > mkt.FLOOR:
                        inv[it] += 1
                    j += 1
        for it, n in drain_at(t, shops_by_day[day] or []).items():
            if it in inv:
                inv[it] -= n
    return r0, r1, inv


def retime(sells, hours, per_day=True):
    """Move each day's quantity of every item into the given hours (equal split, remainder
    to the first hour).  Totals per item per day are preserved exactly."""
    out = {it: [0] * 720 for it in sells}
    for it, row in sells.items():
        for d in range(30):
            tot = sum(row[d * 24:(d + 1) * 24])
            if tot <= 0:
                continue
            hs = [h for h in hours if d * 24 + h < NSTEP]
            if not hs:
                hs = [23]
            q, r = divmod(tot, len(hs))
            for k, h in enumerate(hs):
                out[it][d * 24 + h] = q + (r if k == 0 else 0)
    return out


if __name__ == '__main__':
    R = pickle.load(open('/mnt/d/kaggle/kaggriculture/ceiling_lab/hourly.pkl', 'rb'))
    print("=== validation: replay each tape game's ACTUAL hourly sells ===")
    print(f"{'tape':22s} {'our rev model':>13s} {'actual':>9s} {'err':>7s} "
          f"{'opp rev model':>13s} {'actual':>9s} {'err':>7s}")
    e0 = []; e1 = []
    for g in R:
        r0, r1, _ = simulate(g['sells'][0], g['sells'][1], g['shops'],
                             buys=g['buys'][0], opp_buys=g['buys'][1])
        a0 = g['te'][0]['sell_revenue']; a1 = g['te'][1]['sell_revenue']
        e0.append((r0 - a0) / a0); e1.append((r1 - a1) / a1)
        print(f"{g['tape'][:20]:22s} {r0:13,.0f} {a0:9,.0f} {100*(r0-a0)/a0:6.1f}% "
              f"{r1:13,.0f} {a1:9,.0f} {100*(r1-a1)/a1:6.1f}%")
    print(f"  mean abs error: ours {100*np.mean(np.abs(e0)):.2f}%  "
          f"opp {100*np.mean(np.abs(e1)):.2f}%   "
          f"(bias ours {100*np.mean(e0):+.2f}%  opp {100*np.mean(e1):+.2f}%)")
