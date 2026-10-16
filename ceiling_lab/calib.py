"""Calibration: how much of the model's revenue advantage is TIMING?

Measured anchor (RUNS.md L1049, 12 real ladder tapes, official engine):
   r5s4  gross revenue 111.0k, 1,513 units @ $73/u, expenses 30.0k -> money ~84k
   vN18c gross revenue 110.9k, 1,125 units @ $99/u, expenses 28.5k
   opponents in those games averaged 85.6k (vs r5s4) / 102.5k (vs vN18c)
   ladder tops: keiz $88.2k (1,507u @ $81), Crop Dusta $80.9k (3,099u @ $53.6),
                r5 $84.5k (1,760u @ $67)
"""
import mkt, absorb

R5 = {"WHEAT": 578, "STRAWBERRY": 262, "MELON": 72, "MILK": 261, "WOOL": 195,
      "FERTILIZER": 355}
VN = {"WHEAT": 351, "STRAWBERRY": 196, "MELON": 60, "MILK": 129, "WOOL": 120,
      "FERTILIZER": 221, "EGG": 129, "TOMATO": 40}


def prof_uniform(first=8, last=29):
    w = [0.0] * 30
    for d in range(first, last + 1): w[d] = 1.0
    s = sum(w); return [x / s for x in w]


def prof_prod(item):
    """Rough 'sell it the day the field gives it to you' profile:
    melon lands in one wave on d10-12, milk/wool from d8, berries from d10,
    wheat every 4 days from d4, fertiliser daily from d4."""
    w = [0.0] * 30
    if item == "MELON":
        for d in (10, 11, 12): w[d] = 1.0
        for d in range(20, 24): w[d] = 0.5
    elif item in ("MILK", "WOOL"):
        for d in range(8, 30): w[d] = 1.0
    elif item == "STRAWBERRY":
        for d in range(10, 30): w[d] = 1.0
    elif item == "WHEAT":
        for d in range(4, 30): w[d] = 1.0
    else:
        for d in range(4, 30): w[d] = 1.0
    s = sum(w); return [x / s for x in w]


def basket_rev(basket, prof, opp_basket=None, opp_prof=None):
    tot = 0.0
    per = {}
    for it, q in basket.items():
        od = None
        if opp_basket and it in opp_basket:
            pw = (opp_prof or prof)(it) if callable(opp_prof or prof) else (opp_prof or prof)
            od = [opp_basket[it] * pw[d] for d in range(30)]
        w = prof(it) if callable(prof) else prof
        mine = [q * w[d] for d in range(30)]
        inv = float(mkt.I0); rev = 0.0
        cm = co = 0.0
        for d in range(30):
            inv -= mkt.DRAIN_BY_DAY[d][it]
            cm += mine[d]; co += (od[d] if od else 0.0)
            nm = int(cm); cm -= nm
            no = int(co); co -= no
            i = j = 0
            while i < nm or j < no:
                if i < nm:
                    p = mkt.price(it, inv); rev += p
                    if p > 1: inv += 1
                    i += 1
                if j < no:
                    p = mkt.price(it, inv)
                    if p > 1: inv += 1
                    j += 1
        per[it] = rev; tot += rev
    return tot, per


POLS = {
    "drain-proportional (model FLOW)": lambda it: absorb.profile(it),
    "uniform d8-29":                   lambda it: prof_uniform(8, 29),
    "uniform d4-29":                   lambda it: prof_uniform(4, 29),
    "production-driven (realistic)":   prof_prod,
}

for label, basket in (("r5s4 measured basket", R5), ("vN18c measured basket", VN)):
    n = sum(basket.values())
    print(f"\n### {label}  ({n} units)")
    print(f"{'policy':34s} {'alone':>10s} {'$/u':>6s} | {'vs a mirror of itself':>22s} {'$/u':>6s}")
    for pol, f in POLS.items():
        a, _ = basket_rev(basket, f)
        b, _ = basket_rev(basket, f, opp_basket=basket, opp_prof=f)
        print(f"{pol:34s} {a:10,.0f} {a/n:6.1f} | {b:22,.0f} {b/n:6.1f}")

print("\n### per-item, r5 basket, production-driven timing, vs a mirror")
a, per_a = basket_rev(R5, prof_prod)
b, per_b = basket_rev(R5, prof_prod, opp_basket=R5, opp_prof=prof_prod)
c, per_c = basket_rev(R5, lambda it: absorb.profile(it), opp_basket=R5,
                      opp_prof=lambda it: absorb.profile(it))
print(f"{'item':12s} {'qty':>5s} {'alone/prod':>11s} {'mirror/prod':>12s} "
      f"{'mirror/drain':>13s} {'timing gain':>12s}")
for it, q in R5.items():
    print(f"{it:12s} {q:5d} {per_a[it]:11,.0f} {per_b[it]:12,.0f} {per_c[it]:13,.0f} "
          f"{per_c[it]-per_b[it]:12,.0f}")
print(f"{'TOTAL':12s} {sum(R5.values()):5d} {a:11,.0f} {b:12,.0f} {c:13,.0f} {c-b:12,.0f}")
print(f"\nmeasured r5s4 gross revenue on real tapes: 111,000 (1,513 units @ $73)")
