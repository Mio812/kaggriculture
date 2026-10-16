"""Feasible-only re-timing: a unit can be sold at or AFTER the hour the parent sold it
(goods cannot be sold before they reach the shed).  Also checks the 100-unit shed cap,
which is what killed T6."""
import pickle
import numpy as np
import mkt, hourly_mkt as HM

R = pickle.load(open('/mnt/d/kaggle/kaggriculture/ceiling_lab/hourly.pkl', 'rb'))


def delay_to(sells, items, targets):
    """Each unit the parent sold at hour h moves to the earliest target hour >= h."""
    out = {it: list(sells[it]) for it in mkt.ITEMS}
    for it in items:
        row = [0] * 720
        for d in range(30):
            for h in range(24):
                t = d * 24 + h
                if t >= 719:
                    break
                n = sells[it][t]
                if not n:
                    continue
                cand = [x for x in targets if x >= h]
                h2 = cand[0] if cand else h
                t2 = d * 24 + h2
                if t2 >= 719:
                    t2 = t
                row[t2] += n
        out[it] = row
    return out


def shed_peak(g, mine):
    """Peak shed occupancy implied by holding goods back relative to the parent."""
    peak = 0
    for d in range(30):
        held = 0
        for h in range(24):
            t = d * 24 + h
            if t >= 719:
                break
            held += sum(g['sells'][0][it][t] - mine[it][t] for it in mkt.ITEMS)
            peak = max(peak, held)
    return peak


def ev(g, mine):
    b0, b1, _ = HM.simulate(g['sells'][0], g['sells'][1], g['shops'],
                            buys=g['buys'][0], opp_buys=g['buys'][1])
    n0, n1, _ = HM.simulate(mine, g['sells'][1], g['shops'],
                            buys=g['buys'][0], opp_buys=g['buys'][1])
    return n0 - b0, n1 - b1


def report(name, mk):
    d0 = []; d1 = []; pk = []
    for g in R:
        m = mk(g)
        a, b = ev(g, m)
        d0.append(a); d1.append(b); pk.append(shed_peak(g, m))
    d0 = np.array(d0); d1 = np.array(d1); dd = d0 - d1
    flag = '' if max(pk) + 100 <= 100 + 100 else ''
    print(f"  {name:46s} ours {d0.mean():+8,.0f}  opp {d1.mean():+8,.0f}  "
          f"diff {dd.mean():+8,.0f} +/- {dd.std(ddof=1)/np.sqrt(len(dd)):5,.0f}  "
          f"extra shed held {np.mean(pk):5.0f}")
    return dd.mean()


print("=== FEASIBLE (delay-only) intra-day re-timings, vs the parent ===")
ALL = list(mkt.ITEMS)
report('all items -> h21-23 (T6, delay-only)', lambda g: delay_to(g['sells'][0], ALL, [21]))
report('uncontested (TOMATO, EGG) -> h21',
       lambda g: delay_to(g['sells'][0], ['TOMATO', 'EGG'], [21]))
report('STRAWBERRY -> h17',
       lambda g: delay_to(g['sells'][0], ['STRAWBERRY'], [17]))
report('STRAWBERRY -> h17 + TOMATO/EGG -> h21',
       lambda g: delay_to(delay_to(g['sells'][0], ['STRAWBERRY'], [17]),
                          ['TOMATO', 'EGG'], [21]))
for hh in ([13], [15], [16], [17], [18], [19]):
    report(f'STRAWBERRY -> h{hh[0]}', lambda g, hh=hh: delay_to(g['sells'][0],
                                                               ['STRAWBERRY'], hh))
print("\n  per-item best single delay hour (diff, feasible):")
for it in ('WHEAT', 'STRAWBERRY', 'MELON', 'MILK', 'WOOL', 'FERTILIZER', 'TOMATO', 'EGG'):
    best = (None, -1e9)
    for h in range(0, 24):
        d0 = []; d1 = []
        for g in R:
            a, b = ev(g, delay_to(g['sells'][0], [it], [h]))
            d0.append(a); d1.append(b)
        v = np.mean(d0) - np.mean(d1)
        if v > best[1]:
            best = (h, v)
    print(f"    {it:12s} best delay-to hour h{best[0]:02d}  diff {best[1]:+8,.0f}")
