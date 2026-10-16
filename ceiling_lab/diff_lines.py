"""Per-LINE diff-value ranking (joint products handled properly), evaluated both at the
model optimum and at our ACTUAL measured operating point (vN18c on the 12 real tapes)."""
import numpy as np
import mkt, absorb, lines as LN, ceiling as C, diff as D

R5 = D.R5
# vN18c measured basket on the same 12 tapes (RUNS L1049/L1056)
VN = {"WHEAT": 351, "STRAWBERRY": 196, "MELON": 60, "MILK": 129, "WOOL": 120,
      "FERTILIZER": 221, "EGG": 129, "TOMATO": 40, "CARROT": 0}


def margins(our_basket, opp_basket, step=10):
    """Per item: our marginal revenue and the opponent's marginal loss for +1 unit of ours."""
    out = {}
    for it in mkt.ITEMS:
        od = D.daily(it, opp_basket.get(it, 0)) if opp_basket.get(it, 0) else None
        q = our_basket.get(it, 0)
        m1, o1 = D.sim_pair(it, q, od)
        m2, o2 = D.sim_pair(it, q + step, od)
        out[it] = ((m2 - m1) / step, (o1 - o2) / step)
    return out


def line_table(mg, title):
    L = C.build_lines()
    rows = []
    for name, Ln in L.items():
        h = Ln["h"]
        own = -Ln["cash"]; dif = -Ln["cash"]
        for it, v in Ln["out"].items():
            own += v * mg[it][0]; dif += v * (mg[it][0] + mg[it][1])
        for it, v in Ln["inp"].items():
            own -= v * mg[it][0]; dif -= v * (mg[it][0] + mg[it][1])
        rows.append((name, h, Ln["td"], own / h, dif / h, own / Ln["td"], dif / Ln["td"]))
    print(f"\n### {title} ###")
    print(f"{'line':13s} {'u-h':>6s} {'tile-d':>6s} | {'own $/u-h':>9s} {'DIFF $/u-h':>10s} "
          f"{'rank shift':>10s} | {'own $/t-d':>9s} {'DIFF $/t-d':>10s}")
    own_rank = {r[0]: i for i, r in enumerate(sorted(rows, key=lambda z: -z[3]))}
    dif_rank = {r[0]: i for i, r in enumerate(sorted(rows, key=lambda z: -z[4]))}
    for r in sorted(rows, key=lambda z: -z[4]):
        shift = own_rank[r[0]] - dif_rank[r[0]]
        print(f"{r[0]:13s} {r[1]:6.1f} {r[2]:6.0f} | {r[3]:9.1f} {r[4]:10.1f} "
              f"{shift:+10d} | {r[5]:9.1f} {r[6]:10.1f}")
    return rows


print("=" * 96)
print("A. marginals at OUR CURRENT operating point (vN18c basket) against the r5 basket")
print("=" * 96)
mg_now = margins(VN, R5)
print(f"{'item':12s} {'our q now':>9s} {'r5 q':>6s} {'our MR':>8s} {'their loss':>10s} "
      f"{'diff/unit':>9s}")
for it in mkt.ITEMS:
    print(f"{it:12s} {VN.get(it,0):9d} {R5.get(it,0):6d} {mg_now[it][0]:8.1f} "
          f"{mg_now[it][1]:10.1f} {mg_now[it][0]+mg_now[it][1]:9.1f}")
line_table(mg_now, "line ranking AT OUR CURRENT OPERATING POINT (what to grow next)")

print("\n" + "=" * 96)
print("B. marginals at the DIFF OPTIMUM (equilibrium check)")
print("=" * 96)
DIFF_OPT = {"WHEAT": 140, "CARROT": 160, "TOMATO": 220, "STRAWBERRY": 262, "MELON": 220,
            "EGG": 634, "MILK": 240, "WOOL": 200, "FERTILIZER": 440}
mg_opt = margins(DIFF_OPT, R5)
line_table(mg_opt, "line ranking AT THE DIFF OPTIMUM (all lines should be near-equal)")

print("\n" + "=" * 96)
print("C. the goose probe you measured: +100 eggs vs +100 milk-equivalent from here")
print("=" * 96)
for it, extra in (("EGG", 100), ("MILK", 100), ("WOOL", 100), ("STRAWBERRY", 100),
                  ("MELON", 100), ("FERTILIZER", 100)):
    b = dict(VN); b[it] = b.get(it, 0) + extra
    od = D.daily(it, R5.get(it, 0)) if R5.get(it, 0) else None
    m0, o0 = D.sim_pair(it, VN.get(it, 0), od)
    m1, o1 = D.sim_pair(it, b[it], od)
    L = {"EGG": "GOOSE_care", "MILK": "COW_care", "WOOL": "SHEEP_care",
         "STRAWBERRY": "STRAW_f", "MELON": "MELON_f", "FERTILIZER": "byproduct"}[it]
    Ln = C.build_lines().get(L)
    if Ln:
        per = [v for k, v in Ln["out"].items() if k == it]
        hours = extra / per[0] * Ln["h"] if per else 0
    else:
        hours = extra
    print(f"  +{extra} {it:11s} via {L:11s}: our revenue {m1-m0:+8,.0f}  their revenue "
          f"{o1-o0:+8,.0f}  DIFF {(m1-m0)-(o1-o0):+8,.0f}   costs ~{hours:5.0f} unit-h "
          f"=> {((m1-m0)-(o1-o0))/max(hours,1):6.1f} diff-$/u-h")
