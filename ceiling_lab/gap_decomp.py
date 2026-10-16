"""Where does the residual 1.47x live?  Decompose the LP optimum against r5's stream on
three axes: units produced, price realised, and work density per unit-day."""
import pickle
import numpy as np
import mkt, absorb, daily_lp as DL

runs = pickle.load(open('/mnt/d/kaggle/kaggriculture/ceiling_lab/audit_runs.pkl', 'rb'))
R5 = [r for r in runs if r['label'] == 'r5 solo'][0]
hands = [round(R5['days'][d]['unit_hours_avail'] / 24.0) - 1 for d in range(30)]
te = R5['te']

S = DL.solve_daily(objective='own', move_alpha=0.0, move_fixed=10.9, eff=0.93,
                   hands_cap=hands)
x, idx, days, ND = S['x'], S['idx'], S['days'], S['ND']
CL, ANI = S['CL'], S['ANI']

# ---- 1. units and price ---------------------------------------------------- #
lp_units = sum(sum(v) for v in S['sells'].values())
r5_units = te['sold_units']
print("=== axis 1: volume and price ===")
print(f"  r5   sold {r5_units:5d} units for ${te['sell_revenue']:9,.0f}  = ${te['sell_revenue']/r5_units:6.1f}/unit"
      f"   ({te['sell_dead_units']} at the $1 floor)")
print(f"  LP   sold {lp_units:5.0f} units for ${S['true_rev']:9,.0f}  = ${S['true_rev']/lp_units:6.1f}/unit")
r5_basket = {k: v for k, v in te['sold_by_item'].items() if v}
tim, _, _ = DL.true_value({it: [r5_basket.get(it, 0) * absorb.profile(it)[d]
                               for d in range(30)] for it in mkt.ITEMS})
print(f"  r5's OWN basket, sold on the LP's timing:      ${tim:9,.0f} "
      f"(+${tim-te['sell_revenue']:,.0f} = pure timing)")
print(f"  LP basket - r5 basket at the same timing:      "
      f"+${S['true_rev']-tim:,.0f} = composition")
print(f"  {'item':12s} {'r5 sold':>8s} {'LP sold':>8s}")
for it in mkt.ITEMS:
    a = r5_basket.get(it, 0); b = sum(S['sells'][it])
    if a > 1 or b > 1:
        print(f"  {it:12s} {a:8d} {b:8.0f}")

# ---- 2. work density -------------------------------------------------------- #
print("\n=== axis 2: work density the plan demands of each unit ===")
vis = [0.0] * 30
acts = [0.0] * 30
for L in CL:
    a = idx[('n', L)]
    for di, d in enumerate(days):
        n = x[a + di]
        if n < 1e-9:
            continue
        for tau, m in CL[L]['movs'].items():
            if d + tau < 30:
                vis[d + tau] += n * m
        for tau, m in CL[L]['acts'].items():
            if d + tau < 30:
                acts[d + tau] += n * m
for A in ANI:
    a = idx[('m', A)]
    for di, d in enumerate(days):
        n = x[a + di]
        if n < 1e-9:
            continue
        pr = DL.animal_profile(A, d, True, 0.0)
        for t in range(d, 30):
            vis[t] += n
        for t, h in pr['hours'].items():
            acts[t] += n * h
units = [x[idx['k'] + di] + 1 for di in range(ND)]
r5_vis = None
import pickle as pk
SP = pk.load(open('/mnt/d/kaggle/kaggriculture/ceiling_lab/spatial.pkl', 'rb'))
r5rows = [r for r in SP if r['label'] == 'r5'][0]['rows']
print(f"{'day':>3s} {'LP units':>8s} {'LP visits':>9s} {'LP vis/unit':>11s} {'LP acts/unit':>12s}"
      f" | {'r5 units':>8s} {'r5 visits':>9s} {'r5 vis/unit':>11s} {'r5 acts/unit':>12s}")
for d in range(0, 30, 3):
    rr = r5rows[d]
    print(f"{d:3d} {units[d]:8.1f} {vis[d]:9.1f} {vis[d]/max(units[d],1e-9):11.2f} "
          f"{acts[d]/max(units[d],1e-9):12.2f} | {rr['units']:8d} {rr['visits']:9d} "
          f"{rr['visits']/max(rr['units'],1):11.2f} {rr['work']/max(rr['units'],1):12.2f}")
tot_u = sum(units); tot_v = sum(vis); tot_a = sum(acts)
r5u = sum(r['units'] for r in r5rows); r5v = sum(r['visits'] for r in r5rows)
r5a = sum(r['work'] for r in r5rows)
print(f"  season: LP {tot_v:.0f} visits / {tot_u:.0f} unit-days = {tot_v/tot_u:.2f} visits/unit-day,"
      f" {tot_a/tot_u:.2f} actions/unit-day")
print(f"          r5 {r5v} visits / {r5u} unit-days = {r5v/r5u:.2f} visits/unit-day,"
      f" {r5a/r5u:.2f} actions/unit-day")
print(f"  implied moves for the LP plan at r5's measured 2.03 moves/visit: "
      f"{2.03*tot_v:.0f}  (a unit-day only has 23 h and the plan already uses "
      f"{tot_a/tot_u:.1f} for actions)")
print(f"  => hours needed per unit-day = {tot_a/tot_u:.1f} actions + "
      f"{2.03*tot_v/tot_u:.1f} moves = {tot_a/tot_u + 2.03*tot_v/tot_u:.1f} of 23")
