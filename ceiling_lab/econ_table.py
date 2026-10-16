"""Per-line unit economics + the storage-feasible middle case between FLOW and HOLD."""
import mkt, absorb, lines as LN, ceiling as C

# price an item fetches at three reference points
def ref_prices():
    out = {}
    for it in mkt.ITEMS:
        base = mkt.MP[it]["base"]
        # flow-optimal quantity (argmax of the FLOW revenue curve) and its avg price
        best = (0, 0.0)
        for q in range(20, 1600, 20):
            r, _, _ = absorb.simulate(it, q)
            if r > best[1]: best = (q, r)
        q1, r1 = best
        # same, but with an equal opponent
        best2 = (0, 0.0)
        for q in range(20, 1600, 20):
            w = absorb.profile(it)
            od = [q * w[d] for d in range(30)]
            r, _, _ = absorb.simulate(it, q, od)
            if r > best2[1]: best2 = (q, r)
        q2, r2 = best2
        out[it] = dict(base=base, q_solo=q1, p_solo=r1 / max(q1, 1), r_solo=r1,
                       q_duo=q2, p_duo=r2 / max(q2, 1), r_duo=r2)
    return out


REF = ref_prices()

print("=== market absorption: revenue-maximising quantity for ONE seller ===")
print(f"{'item':12s} {'base':>5s} {'drain':>6s} | {'solo Q*':>7s} {'rev':>9s} {'$/u':>6s} "
      f"| {'duo Q* (each)':>13s} {'rev each':>9s} {'$/u':>6s}")
for it in mkt.ITEMS:
    r = REF[it]
    print(f"{it:12s} {r['base']:5d} {mkt.CUM_DRAIN[it]:6.0f} | {r['q_solo']:7d} "
          f"{r['r_solo']:9,.0f} {r['p_solo']:6.0f} | {r['q_duo']:13d} {r['r_duo']:9,.0f} "
          f"{r['p_duo']:6.0f}")

print("\n=== line economics (unit-hours = actions + 1 move per tile-visit) ===")
print(f"{'line':12s} {'cyc-d':>5s} {'act':>4s} {'mov':>4s} {'u-h':>5s} {'tile-d':>6s} "
      f"{'output':>16s} {'h/unit':>6s} | {'$/u-h base':>10s} {'$/u-h solo':>10s} "
      f"{'$/u-h duo':>9s} {'$/tile-d duo':>12s}")
rows = []
L = C.build_lines()
for name, d in LN.LINES.items():
    Ln = L[name]
    n = sum(d["out"].values())
    it = list(d["out"])[0]
    fert = sum(d["inp"].values())
    for tag, pk in (("base", "base"), ("solo", "p_solo"), ("duo", "p_duo")):
        pass
    vals = {}
    for tag, key in (("base", "base"), ("solo", "p_solo"), ("duo", "p_duo")):
        p = REF[it][key]
        pf = REF["FERTILIZER"][key]
        vals[tag] = (n * p - fert * pf - d["cash"]) / Ln["h"]
    duo_td = (n * REF[it]["p_duo"] - fert * REF["FERTILIZER"]["p_duo"] - d["cash"]) / d["td"]
    rows.append((name, d["cyc"], d["act"], d["vis"], Ln["h"], d["td"],
                 f"{it} {n}", Ln["h"] / n, vals["base"], vals["solo"], vals["duo"], duo_td))
for kind in ("GOOSE", "COW", "SHEEP"):
    for care in (True, False):
        nm = f"{kind}{'_care' if care else '_plain'}"
        Ln = L[nm]
        prod = [k for k in Ln["out"] if k != "FERTILIZER"][0]
        n = Ln["out"][prod]; nf = Ln["out"]["FERTILIZER"]; nw = Ln["inp"]["WHEAT"]
        vals = {}
        for tag, key in (("base", "base"), ("solo", "p_solo"), ("duo", "p_duo")):
            vals[tag] = (n * REF[prod][key] + nf * REF["FERTILIZER"][key]
                         - nw * REF["WHEAT"][key] - Ln["cash"]) / Ln["h"]
        duo_td = (n * REF[prod]["p_duo"] + nf * REF["FERTILIZER"]["p_duo"]
                  - nw * REF["WHEAT"]["p_duo"] - Ln["cash"]) / Ln["td"]
        rows.append((nm, 30 - C.P_PLACE, "-", "-", Ln["h"], Ln["td"],
                     f"{prod} {n:.0f}+F{nf}", Ln["h"] / n, vals["base"], vals["solo"],
                     vals["duo"], duo_td))
for r in sorted(rows, key=lambda z: -z[10]):
    print(f"{r[0]:12s} {r[1]:5} {str(r[2]):>4s} {str(r[3]):>4s} {r[4]:5.1f} {r[5]:6.0f} "
          f"{r[6]:>16s} {r[7]:6.2f} | {r[8]:10.1f} {r[9]:10.1f} {r[10]:9.1f} {r[11]:12.1f}")

print("\n=== how much of the withholding premium is reachable? ===")
print("overnight storage = shed 100 + what the FIELD holds (ongoing crops 4/tile,")
print("melon 6/tile, wheat 6/tile if planted d25, animals max_held 4/6/6).")
sol = C.solve(C.build_revenue("FLOW"), 13, 100, 7000)
basket = {it: max(sol['sold'].get(it, 0), 0) for it in mkt.ITEMS}
lines_n = dict(zip(sol['names'], sol['x']))
field = {
    "STRAWBERRY": lines_n.get("STRAW_f", 0) / 1 * 4 * 0,   # filled below
}
# tiles devoted to each crop at the end of the season -> what can be standing on d29
tiles_straw = lines_n.get("STRAW_f", 0) + lines_n.get("STRAW", 0)
tiles_tom = lines_n.get("TOMATO_f", 0) + lines_n.get("TOMATO", 0)
mel_cyc = lines_n.get("MELON", 0) + lines_n.get("MELON_f", 0)
wheat_cyc = lines_n.get("WHEAT_f", 0) + lines_n.get("WHEAT", 0)
cows = lines_n.get("COW_care", 0); sheep = lines_n.get("SHEEP_care", 0)
geese = lines_n.get("GOOSE_care", 0)
store = {
    "STRAWBERRY": 4 * tiles_straw,           # every berry tile can hold 4 on d29
    "TOMATO": 4 * tiles_tom,
    "MELON": 6 * min(mel_cyc / 2, 100),      # last melon wave standing on d29
    "WHEAT": 6 * min(wheat_cyc / 7, 100),    # last wheat wave standing on d29
    "MILK": 6 * cows, "WOOL": 6 * sheep, "EGG": 4 * geese,
    "CARROT": 0, "FERTILIZER": 0,
}
shed = 100
print(f"{'item':12s} {'sold':>6s} {'field hold':>10s} {'FLOW rev':>10s} "
      f"{'MIX rev':>10s} {'gain':>8s} {'HOLD-all':>9s}")
tot_f = tot_m = tot_h = 0
order = sorted(mkt.ITEMS, key=lambda it: -(REF[it]['base']))
extra = shed
for it in order:
    q = basket.get(it, 0)
    if q < 1: continue
    cap = store.get(it, 0)
    take = min(extra, max(0, q - cap)) if extra > 0 else 0
    cap += take; extra -= take
    cap = min(cap, q)
    rf, _, _ = absorb.simulate(it, q, hold=0.0)
    rm, _, _ = absorb.simulate(it, q, hold=cap / q if q else 0)
    rh, _, _ = absorb.simulate(it, q, hold=1.0)
    tot_f += rf; tot_m += rm; tot_h += rh
    print(f"{it:12s} {q:6.0f} {cap:10.0f} {rf:10,.0f} {rm:10,.0f} {rm-rf:8,.0f} {rh:9,.0f}")
print(f"{'TOTAL':12s} {'':6s} {'':10s} {tot_f:10,.0f} {tot_m:10,.0f} {tot_m-tot_f:8,.0f} "
      f"{tot_h:9,.0f}")
