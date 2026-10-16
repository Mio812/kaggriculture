"""(2) VALIDATION: predict the T6 experiment with the hourly model BEFORE deriving any new
schedule.  T6 = same goods, same daily totals, but all our sells moved to hours 21-23.
Measured on the same 12 tapes: our money -8.2k +/- 5.6k (n.s.), opponent +17.2k +/- 5.0k,
money-difference -25.4k +/- 3.4k."""
import pickle
import numpy as np
import mkt, hourly_mkt as HM

R = pickle.load(open('/mnt/d/kaggle/kaggriculture/ceiling_lab/hourly.pkl', 'rb'))

print("=== T6 prediction: move all our sells to h21-23, opponent unchanged ===")
print(f"{'tape':22s} {'d(our rev)':>11s} {'d(opp rev)':>11s} {'d(diff)':>10s}")
d0, d1 = [], []
for g in R:
    b0, b1, _ = HM.simulate(g['sells'][0], g['sells'][1], g['shops'],
                            buys=g['buys'][0], opp_buys=g['buys'][1])
    night = HM.retime(g['sells'][0], [21, 22, 23])
    n0, n1, _ = HM.simulate(night, g['sells'][1], g['shops'],
                            buys=g['buys'][0], opp_buys=g['buys'][1])
    d0.append(n0 - b0); d1.append(n1 - b1)
    print(f"{g['tape'][:20]:22s} {n0-b0:11,.0f} {n1-b1:11,.0f} {(n0-b0)-(n1-b1):10,.0f}")
d0 = np.array(d0); d1 = np.array(d1)
se0 = d0.std(ddof=1) / np.sqrt(len(d0)); se1 = d1.std(ddof=1) / np.sqrt(len(d1))
dd = d0 - d1; sed = dd.std(ddof=1) / np.sqrt(len(dd))
print(f"\n  PREDICTED  our money {d0.mean():+,.0f} +/- {se0:,.0f}   "
      f"opponent {d1.mean():+,.0f} +/- {se1:,.0f}   difference {dd.mean():+,.0f} +/- {sed:,.0f}")
print(f"  MEASURED   our money   -8,200 +/- 5,600      "
      f"opponent  +17,200 +/- 5,000     difference -25,400 +/- 3,400")

print("\n=== where the opponent's gain comes from (per item, mean over 12 tapes) ===")
per = {it: [0.0, 0.0] for it in mkt.ITEMS}
for g in R:
    for it in mkt.ITEMS:
        if sum(g['sells'][0][it]) < 1 and sum(g['sells'][1][it]) < 1:
            continue
        one = {it: g['sells'][0][it]}
        opp = {it: g['sells'][1][it]}
        b0, b1, _ = HM.simulate(one, opp, g['shops'], items=[it])
        night = HM.retime(one, [21, 22, 23])
        n0, n1, _ = HM.simulate(night, opp, g['shops'], items=[it])
        per[it][0] += (n0 - b0) / len(R); per[it][1] += (n1 - b1) / len(R)
print(f"{'item':12s} {'our sells':>9s} {'opp sells':>9s} {'d(our rev)':>11s} {'d(opp rev)':>11s}")
for it in mkt.ITEMS:
    a = np.mean([sum(g['sells'][0][it]) for g in R])
    b = np.mean([sum(g['sells'][1][it]) for g in R])
    if a < 1 and b < 1:
        continue
    print(f"{it:12s} {a:9.0f} {b:9.0f} {per[it][0]:11,.0f} {per[it][1]:11,.0f}")

print("\n=== the opponent's hour-of-day clock (median over 12 tapes, share of its sells) ===")
prof = {}
for it in mkt.ITEMS:
    hrs = np.zeros(24)
    for g in R:
        row = np.array(g['sells'][1][it], float).reshape(30, 24).sum(axis=0)
        if row.sum() > 0:
            hrs += row / row.sum()
    if hrs.sum() > 0:
        prof[it] = hrs / len(R)
print(f"{'item':12s} " + ' '.join(f"h{h:02d}" for h in range(24)))
for it, v in prof.items():
    print(f"{it:12s} " + ' '.join(f"{100*x:3.0f}" for x in v))
pickle.dump(prof, open('/mnt/d/kaggle/kaggriculture/ceiling_lab/opp_hour_profile.pkl', 'wb'))
