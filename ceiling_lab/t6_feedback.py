"""Why is the measured T6 effect 6x my pure-timing prediction?
Hypothesis: night-only selling is NOT quantity-neutral -- the goods sit in the shed all
day, so (a) the 100-unit shed overflows at midnight and units are destroyed, and (b) cash
arrives a day late, which throttles the agent's own purchases.  Test (a) directly."""
import pickle, sys, os, glob, json
from collections import Counter
sys.path.insert(0, '/home/mio/kaggriculture/kaggriculture-cppsim')
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/tools')
import kagsim, grand_arena as GA
import numpy as np
import mkt, hourly_mkt as HM

DEV = '/home/mio/kaggriculture/dev'
TAPES = sorted(glob.glob('/mnt/d/kaggle/data/analysis/ladder_opp_tapes/*.json'))
R = pickle.load(open('/mnt/d/kaggle/kaggriculture/ceiling_lab/hourly.pkl', 'rb'))


def shed_trace(tape):
    """Our shed total at every step of the real game."""
    os.environ['TAPE_FILE'] = tape
    seed = json.load(open(tape))['seed']
    A = GA.load_agent(f'{DEV}/vN22a.py', 'c')
    B = GA.load_agent(f'{DEV}/tape_agent.py', 'o')
    g = kagsim.Game(seed)
    tot = []
    per = []
    for t in range(719):
        o0 = g.observe(0)
        sh = o0['private']['shed']
        tot.append(sum(sh.values()))
        per.append(dict(sh))
        g.step(A.agent(o0) or {}, B.agent(g.observe(1)) or {})
    return tot, per


print("=== if we hold each day's sales until h21, how full does the shed get? ===")
print(f"{'tape':22s} {'actual peak':>11s} {'night peak':>10s} {'days>100':>8s} "
      f"{'units lost':>10s}")
lost_all = []
for g in R[:6]:
    tape = [t for t in TAPES if os.path.basename(t) == g['tape']][0]
    tot, per = shed_trace(tape)
    sells = g['sells'][0]
    night_peak = 0; over_days = 0; lost = 0
    for d in range(30):
        held = 0
        peak_d = 0
        for h in range(24):
            t = d * 24 + h
            if t >= 719:
                break
            if h < 21:
                held += sum(sells[it][t] for it in mkt.ITEMS)
            cur = tot[t] + held
            peak_d = max(peak_d, cur)
        night_peak = max(night_peak, peak_d)
        if peak_d > 100:
            over_days += 1
            lost += peak_d - 100
    lost_all.append(lost)
    print(f"{g['tape'][:20]:22s} {max(tot):11d} {night_peak:10.0f} {over_days:8d} "
          f"{lost:10.0f}")
print(f"  mean units that would not fit: {np.mean(lost_all):.0f} of ~1,130 sold "
      f"({100*np.mean(lost_all)/1130:.0f}% of our volume)")

print("\n=== how much revenue would those lost units have been worth? ===")
mean_price = np.mean([g['te'][0]['sell_revenue'] / g['te'][0]['sold_units'] for g in R])
print(f"  our mean realised price ${mean_price:.0f}/unit "
      f"-> {np.mean(lost_all):.0f} units = ${np.mean(lost_all)*mean_price:,.0f} of our revenue")
print(f"  and those units never enter the market, so the opponent's prices stay high:")
for g in R[:3]:
    b0, b1, _ = HM.simulate(g['sells'][0], g['sells'][1], g['shops'],
                            buys=g['buys'][0], opp_buys=g['buys'][1])
    frac = 1.0 - np.mean(lost_all) / max(sum(sum(v) for v in g['sells'][0].values()), 1)
    cut = {it: [int(round(x * frac)) for x in g['sells'][0][it]] for it in mkt.ITEMS}
    night = HM.retime(cut, [21, 22, 23])
    n0, n1, _ = HM.simulate(night, g['sells'][1], g['shops'],
                            buys=g['buys'][0], opp_buys=g['buys'][1])
    print(f"    {g['tape'][:20]}: night+overflow -> ours {n0-b0:+,.0f}  opp {n1-b1:+,.0f}"
          f"  diff {(n0-b0)-(n1-b1):+,.0f}")
