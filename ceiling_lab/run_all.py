"""Run the three ceiling cases + sensitivity (exact LP)."""
import numpy as np
import mkt, absorb, lines as LN, ceiling as C

R5 = {"WHEAT": 578, "STRAWBERRY": 262, "MELON": 72, "MILK": 261, "WOOL": 195,
      "FERTILIZER": 355}
KS = (8, 10, 11, 12, 13, 14, 15, 16, 17)


def daily(item, total):
    w = absorb.profile(item)
    return [total * w[d] for d in range(30)]


def sweep(curves, tag, tiles=100, land=7000, p=C.P_PLACE, logi=C.LOGI, mm=1.0,
          td_cap=None, quiet=False):
    best = None
    if not quiet:
        print(f"\n-- k sweep [{tag}] tiles={tiles} p={p} logi={logi} mm={mm} "
              f"td_cap={td_cap} --")
    for k in KS:
        s = C.solve(curves, k, tiles, land, p, logi, mm, td_cap)
        if not quiet:
            print(f"  k={k:2d} H={s['labour_cap']:6.0f} wage={s['wage']:7,} "
                  f"money=${s['money']:9,.0f} labour {100*s['labour_used']/s['labour_cap']:3.0f}% "
                  f"tile-d {100*s['td_used']/s['td_cap']:3.0f}% animals {s['an_used']:3.0f} "
                  f"lam=${s['lam']:5.1f}/h  mu=${s['mu']:5.2f}/tile-d "
                  f"(marg wage ${LN.marginal_wage(k)/689:.1f}/h)")
        if best is None or s['money'] > best['money']:
            best = s
    return best


print("building revenue curves ...")
CF = C.build_revenue("FLOW")
CH = C.build_revenue("HOLD")
CSYM = C.build_revenue("FLOW", sym=True)

print("\n" + "#" * 78)
print("# (a) SINGLE FARM, opponent PASSes")
print("#" * 78)
ba = sweep(CF, "solo FLOW")
C.report(ba, f"(a) solo, flow selling, k={ba['k']}")
C.report(C.solve(CH, ba['k'], 100, 7000),
         f"(a') solo, PERFECT-TIMING (dump-at-end) upper bound, k={ba['k']}")

print("\n-- (a) sensitivity (k re-optimised inside each row) --")
for tag, kw in (("baseline", {}),
                ("logi=2 (tight clusters)", dict(logi=2)),
                ("logi=6", dict(logi=6)),
                ("logi=8 (sloppy walking)", dict(logi=8)),
                ("move_mult=1.5", dict(mm=1.5)),
                ("move_mult=2.0 (1 move per action)", dict(mm=2.0)),
                ("animals placed d6", dict(p=6)),
                ("animals placed d9", dict(p=9)),
                ("land ramp: 2550 tile-days", dict(td_cap=2550)),
                ("NW only (25 tiles, no land)", dict(tiles=25, land=0, td_cap=750)),
                ("50 tiles", dict(tiles=50, land=1000, td_cap=1450)),
                ("75 tiles", dict(tiles=75, land=3000, td_cap=2050)),
                ("CONSERVATIVE stack", dict(logi=6, mm=1.5, p=6, td_cap=2400))):
    s = sweep(CF, tag, quiet=True, **kw)
    print(f"  {tag:36s} k*={s['k']:2d}  money=${s['money']:9,.0f}")

print("\n" + "#" * 78)
print("# (b) TWO SYMMETRIC FARMS sharing the market")
print("#" * 78)
bsym = sweep(CSYM, "symmetric (both mirror)")
C.report(bsym, f"(b) symmetric mirror solution, k={bsym['k']}")

print("\n-- (b') Cournot fixed point: iterate best replies --")
opp = {it: daily(it, max(bsym['sold'].get(it, 0), 0)) for it in mkt.ITEMS}
for it_round in range(6):
    cur = C.build_revenue("FLOW", opp_daily=opp)
    br = sweep(cur, "best reply", quiet=True)
    newopp = {it: daily(it, max(br['sold'].get(it, 0), 0)) for it in mkt.ITEMS}
    tot = {it: br['sold'].get(it, 0) for it in mkt.ITEMS if br['sold'].get(it, 0) > 1}
    print(f"   round {it_round}: k*={br['k']} money=${br['money']:9,.0f}  "
          + " ".join(f"{it[:4]}{v:.0f}" for it, v in tot.items()))
    delta = sum(abs(sum(newopp[it]) - sum(opp[it])) for it in mkt.ITEMS)
    opp = newopp
    if delta < 20:
        break
C.report(br, f"(b') Cournot equilibrium (both farms identical), k={br['k']}")

print("\n" + "#" * 78)
print("# (c) VS AN r5-TYPE ECONOMY")
print("#" * 78)
R5_DAILY = {it: daily(it, q) for it, q in R5.items()}
CR = C.build_revenue("FLOW", opp_daily=R5_DAILY)
bc = sweep(CR, "best reply to r5")
C.report(bc, f"(c) best reply to r5 supply, k={bc['k']}")

print("\n-- what r5 earns alone vs against our best reply --")
mine = {it: daily(it, v) for it, v in bc['sold'].items() if v > 0}
print(f"{'item':12s} {'r5 qty':>7s} {'our qty':>8s} {'r5 alone':>10s} {'r5 vs us':>10s} "
      f"{'delta':>9s} {'elasticity':>11s}")
ta = tb = 0
for it in mkt.ITEMS:
    q = R5.get(it, 0)
    ours = max(bc['sold'].get(it, 0), 0)
    if q == 0 and ours < 1: continue
    ra, _, _ = absorb.simulate(it, q) if q else (0, 0, 0)
    rb, _, _ = absorb.simulate(it, q, opp_daily=mine.get(it)) if q else (0, 0, 0)
    ta += ra; tb += rb
    el = (rb - ra) / ours if ours > 0 else 0
    print(f"{it:12s} {q:7d} {ours:8.0f} {ra:10,.0f} {rb:10,.0f} {rb-ra:9,.0f} "
          f"{el:11.1f}")
print(f"{'TOTAL':12s} {'':7s} {'':8s} {ta:10,.0f} {tb:10,.0f} {tb-ta:9,.0f}")
print(f"\nr5 revenue alone ${ta:,.0f} -> ${tb:,.0f} against us ({100*(tb-ta)/ta:+.0f}%)")
print(f"our money in that game: ${bc['money']:,.0f}")
