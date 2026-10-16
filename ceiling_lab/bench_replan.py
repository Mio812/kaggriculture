"""Replan latency from a real mid-game state, with the matrix cache warm."""
import time, pickle, sys
import numpy as np
import daily_lp as DL, plan_from_lp as PF, mkt

opp = PF.default_opp()

print("=== cold start: prebuild all 30 start_day matrices ===")
t = time.time()
n = DL.prebuild_matrices(objective='diff', opp_daily=opp)
print(f"  prebuilt {n} matrices in {time.time()-t:.2f}s (once per game)")

# a realistic mid-game state: day 12, 9 hands, 6 cows / 4 sheep / 2 geese placed on d0-8,
# 20 strawberry + 10 melon + 12 wheat in the ground, 40 units in the shed, $16k, all land
STATE = dict(
    day=12, money=16000.0, tiles=100, land_bought=3,
    animals=[('COW', 0), ('COW', 0), ('COW', 3), ('COW', 3), ('COW', 5), ('COW', 7),
             ('SHEEP', 0), ('SHEEP', 2), ('SHEEP', 5), ('SHEEP', 8),
             ('GOOSE', 6), ('GOOSE', 8)],
    plants=[('STRAW_f', 4)] * 12 + [('STRAW_f', 9)] * 8 + [('MELON', 5)] * 10 +
           [('WHEAT_f', 10)] * 12,
    shed={'WHEAT': 20, 'FERTILIZER': 12, 'STRAWBERRY': 4, 'MILK': 4})

kw = dict(opp_daily=opp, objective='diff', start_day=STATE['day'],
          cash0=STATE['money'], tiles0=STATE['tiles'],
          start_stock=STATE['shed'],
          start_state=dict(animals=STATE['animals'], plants=STATE['plants'],
                           tiles=STATE['tiles'], land_bought=STATE['land_bought']))

print("\n=== mid-game replan (day 12, 12 animals, 42 plants standing) ===")
t = time.time(); S = DL.solve_daily(**kw); first = time.time() - t
print(f"  first call  {first:.3f}s   ok={S['ok']}  money ${S.get('money',0):,.0f}")
ts = []
for i in range(8):
    t = time.time(); S = DL.solve_daily(**kw); ts.append(time.time() - t)
ts = np.array(ts)
print(f"  warm calls  mean {ts.mean():.3f}s  median {np.median(ts):.3f}s  "
      f"min {ts.min():.3f}s  max {ts.max():.3f}s")

print("\n=== latency by replan day (cache warm, same state shape) ===")
for d in (0, 4, 8, 12, 16, 20, 24, 28):
    k2 = dict(kw); k2['start_day'] = d
    k2['start_state'] = dict(kw['start_state'])
    k2['start_state']['plants'] = [p for p in STATE['plants'] if p[1] <= d]
    k2['start_state']['animals'] = [a for a in STATE['animals'] if a[1] <= d]
    DL.solve_daily(**k2)
    t = time.time(); S = DL.solve_daily(**k2); el = time.time() - t
    print(f"  day {d:2d}: {el:.3f}s   money ${S.get('money',0):9,.0f}")
