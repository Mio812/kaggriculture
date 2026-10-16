"""(3) Re-derive the diff-optimal intra-day sell timing with the validated hourly model.

Feasible moves are DELAYS only: a unit can be sold at or after the hour the parent sold it
(you cannot sell goods before they reach the shed).  We evaluate per-item delays, because
the T6 decomposition showed the sign of a delay depends entirely on whether the OPPONENT
also sells that item."""
import pickle
import numpy as np
import mkt, hourly_mkt as HM

R = pickle.load(open('/mnt/d/kaggle/kaggriculture/ceiling_lab/hourly.pkl', 'rb'))
CONTESTED = None  # decided per tape from the opponent's own sales


def eval_profile(g, mine):
    b0, b1, _ = HM.simulate(g['sells'][0], g['sells'][1], g['shops'],
                            buys=g['buys'][0], opp_buys=g['buys'][1])
    n0, n1, _ = HM.simulate(mine, g['sells'][1], g['shops'],
                            buys=g['buys'][0], opp_buys=g['buys'][1])
    return n0 - b0, n1 - b1


def delay_items(g, items, hours):
    out = {it: list(g['sells'][0][it]) for it in mkt.ITEMS}
    sub = HM.retime({it: g['sells'][0][it] for it in items}, hours)
    for it in items:
        out[it] = sub[it]
    return out


print("=== per-item delay to h21-23 (everything else left as the parent does) ===")
print(f"{'item':12s} {'our sells':>9s} {'opp sells':>9s} {'d(ours)':>9s} {'d(opp)':>9s} "
      f"{'d(diff)':>9s} {'verdict':>10s}")
rows = {}
for it in mkt.ITEMS:
    ours = np.mean([sum(g['sells'][0][it]) for g in R])
    theirs = np.mean([sum(g['sells'][1][it]) for g in R])
    if ours < 5:
        continue
    d0 = []; d1 = []
    for g in R:
        a, b = eval_profile(g, delay_items(g, [it], [21, 22, 23]))
        d0.append(a); d1.append(b)
    m0, m1 = np.mean(d0), np.mean(d1)
    rows[it] = (m0, m1, m0 - m1)
    v = 'DELAY' if m0 - m1 > 0 else 'stay live'
    print(f"{it:12s} {ours:9.0f} {theirs:9.0f} {m0:9,.0f} {m1:9,.0f} {m0-m1:9,.0f} "
          f"{v:>10s}")

good = [it for it, v in rows.items() if v[2] > 0]
bad = [it for it, v in rows.items() if v[2] <= 0]
print(f"\n  delay-positive items: {good}")
print(f"  keep-continuous items: {bad}")

print("\n=== combined rule: delay only the uncontested items, keep the rest continuous ===")
d0 = []; d1 = []
for g in R:
    a, b = eval_profile(g, delay_items(g, good, [21, 22, 23]))
    d0.append(a); d1.append(b)
d0 = np.array(d0); d1 = np.array(d1); dd = d0 - d1
print(f"  our money {d0.mean():+,.0f} +/- {d0.std(ddof=1)/np.sqrt(len(d0)):,.0f}   "
      f"opponent {d1.mean():+,.0f} +/- {d1.std(ddof=1)/np.sqrt(len(d1)):,.0f}   "
      f"DIFFERENCE {dd.mean():+,.0f} +/- {dd.std(ddof=1)/np.sqrt(len(dd)):,.0f}")

print("\n=== alternative intra-day profiles for ALL items (vs the parent) ===")
CANDS = {
    'all -> h21-23 (T6)': list(range(21, 24)),
    'all -> h12-23': list(range(12, 24)),
    'all -> h16-19 (before their evening dump)': [16, 17, 18, 19],
    'all -> every 4th hour h0,4,8,12,16,20': [0, 4, 8, 12, 16, 20],
    'all -> uniform h0-23': list(range(24)),
}
for name, hrs in CANDS.items():
    d0 = []; d1 = []
    for g in R:
        a, b = eval_profile(g, HM.retime(g['sells'][0], hrs))
        d0.append(a); d1.append(b)
    d0 = np.array(d0); d1 = np.array(d1); dd = d0 - d1
    print(f"  {name:44s} ours {d0.mean():+8,.0f}  opp {d1.mean():+8,.0f}  "
          f"diff {dd.mean():+8,.0f} +/- {dd.std(ddof=1)/np.sqrt(len(dd)):,.0f}")

print("\n=== strawberry: sell just before the opponent's evening dump? ===")
for hrs in ([16], [17], [18], [16, 17], [14, 15, 16], [21, 22, 23]):
    d0 = []; d1 = []
    for g in R:
        a, b = eval_profile(g, delay_items(g, ['STRAWBERRY'], hrs))
        d0.append(a); d1.append(b)
    print(f"  STRAWBERRY -> h{hrs}: ours {np.mean(d0):+7,.0f}  opp {np.mean(d1):+7,.0f}  "
          f"diff {np.mean(d0)-np.mean(d1):+7,.0f}")
