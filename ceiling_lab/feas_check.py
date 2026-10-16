"""Is a REAL executed stream feasible inside the tightened daily LP?
Charge the LP's own per-day hour/tile profiles to the agent's ACTUAL planting and
placement days and compare, day by day, with what the agent actually had available."""
import sys, pickle
from collections import Counter
import numpy as np
import mkt, daily_lp as DL

runs = pickle.load(open('/mnt/d/kaggle/kaggriculture/ceiling_lab/audit_runs.pkl', 'rb'))
CL = DL.crop_lines()
# which LP line each agent's crop most closely corresponds to (by realised yield)
PICK = {'r5': {'WHEAT': 'WHEAT', 'CARROT': 'CARROT', 'STRAWBERRY': 'STRAW_f',
               'MELON': 'MELON'},
        'vN22a': {'WHEAT': 'WHEAT', 'TOMATO': 'TOMATO_f', 'STRAWBERRY': 'STRAW_f',
                  'MELON': 'MELON'}}

for R in runs:
    if 'solo' not in R['label']:
        continue
    who = R['label'].split()[0]
    pick = PICK[who]
    plants = R['plants']            # [day] -> Counter(crop -> n planted that day)
    places = R['places']            # [day] -> Counter(animal -> n placed that day)
    ops = R['ops']
    avail = [R['days'][d]['unit_hours_avail'] for d in range(30)]
    used = [sum(ops[d].values()) - ops[d]['PASS'] for d in range(30)]
    # LP-charged hours per day for exactly these cycles
    lp_h = [0.0] * 30
    lp_tiles = [0.0] * 30
    for d in range(30):
        for crop, n in plants[d].items():
            L = CL[pick.get(crop, 'WHEAT')]
            for tau, h in L['hours'].items():
                if d + tau < 30:
                    lp_h[d + tau] += n * h
            for tau in L['occ']:
                if d + tau < 30:
                    lp_tiles[d + tau] += n
        for a, n in places[d].items():
            pr = DL._APROF[(a, d)]
            for t, h in pr['hours'].items():
                lp_h[t] += n * h
            for t in range(d, 30):
                lp_tiles[t] += n
    logi = [DL.LOGI * (avail[d] / 24.0) for d in range(30)]   # per unit-day
    print(f"\n{'='*104}\n{R['label']}: LP per-day charge vs what the stream actually had")
    print(f"{'day':>3s} {'units':>5s} {'avail h':>7s} {'actual used':>11s} "
          f"{'LP work h':>9s} {'+logi':>6s} {'LP total':>8s} {'slack':>7s} "
          f"{'tiles':>6s} {'shed':>5s} {'cash':>8s}")
    viol_h = viol_t = 0
    for d in range(30):
        tot = lp_h[d] + logi[d]
        slack = avail[d] - tot
        if slack < 0:
            viol_h += 1
        mark = ' <-- INFEASIBLE' if slack < 0 else ''
        if d % 2 == 0 or slack < 0:
            print(f"{d:3d} {avail[d]/24:5.1f} {avail[d]:7.0f} {used[d]:11d} "
                  f"{lp_h[d]:9.0f} {logi[d]:6.0f} {tot:8.0f} {slack:7.0f} "
                  f"{lp_tiles[d]:6.0f} {'':5s} {R['cash_day0'][d]:8.0f}{mark}")
    print(f"  days where the LP's own charge exceeds the stream's available hours: {viol_h}/30")
    print(f"  season: available {sum(avail):.0f}  actual non-PASS {sum(used):.0f}  "
          f"LP charge {sum(lp_h)+sum(logi):.0f}  "
          f"=> LP explains {100*(sum(lp_h)+sum(logi))/sum(used):.0f}% of the hours actually spent")
    print(f"  peak tiles charged {max(lp_tiles):.0f}")
