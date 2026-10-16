"""Final summary: the three cases x {optimistic, conservative} x {flow, storage-mix}."""
import mkt, absorb, lines as LN, ceiling as C

R5 = {"WHEAT": 578, "STRAWBERRY": 262, "MELON": 72, "MILK": 261, "WOOL": 195,
      "FERTILIZER": 355}
KS = (10, 11, 12, 13, 14, 15)
CONS = dict(logi=6, mm=1.5, p=6, td_cap=2400)


def daily(it, q):
    w = absorb.profile(it); return [q * w[d] for d in range(30)]


def best_k(curves, tiles=100, land=7000, **kw):
    best = None
    for k in KS:
        s = C.solve(curves, k, tiles, land, kw.get('p', C.P_PLACE),
                    kw.get('logi', C.LOGI), kw.get('mm', 1.0), kw.get('td_cap'))
        if best is None or s['money'] > best['money']: best = s
    return best


def storage_gain(sol, opp_daily=None):
    """Extra revenue from end-loading whatever the field + a 100-unit shed can hold."""
    ln = dict(zip(sol['names'], sol['x']))
    store = {
        "STRAWBERRY": 4 * (ln.get("STRAW_f", 0) + ln.get("STRAW", 0)),
        "TOMATO": 4 * (ln.get("TOMATO_f", 0) + ln.get("TOMATO", 0)),
        "MELON": 6 * (ln.get("MELON", 0) + ln.get("MELON_f", 0)) / 2,
        "WHEAT": 6 * (ln.get("WHEAT_f", 0) + ln.get("WHEAT", 0)) / 7,
        "MILK": 6 * ln.get("COW_care", 0), "WOOL": 6 * ln.get("SHEEP_care", 0),
        "EGG": 4 * ln.get("GOOSE_care", 0), "CARROT": 0, "FERTILIZER": 0}
    extra = 100
    gain = 0.0
    for it in sorted(mkt.ITEMS, key=lambda i: -mkt.MP[i]["base"]):
        q = max(sol['sold'].get(it, 0), 0)
        if q < 1: continue
        cap = min(store.get(it, 0), q)
        take = min(extra, q - cap); cap += take; extra -= take
        od = opp_daily.get(it) if opp_daily else None
        rf, _, _ = absorb.simulate(it, q, od, 0.0)
        rm, _, _ = absorb.simulate(it, q, od, cap / q)
        gain += max(0.0, rm - rf)      # you only withhold where withholding pays
    return gain


print("building curves ...")
CF = C.build_revenue("FLOW")
CH = C.build_revenue("HOLD")
R5D = {it: daily(it, q) for it, q in R5.items()}
CR = C.build_revenue("FLOW", opp_daily=R5D)

rows = []
# (a) solo
a_opt = best_k(CF); a_con = best_k(CF, **CONS)
a_hold = best_k(CH)
rows.append(("(a) solo, opponent PASSes", a_opt, storage_gain(a_opt), a_con,
             storage_gain(a_con), a_hold['money']))

# (b) Cournot duopoly
opp = {it: daily(it, 200) for it in mkt.ITEMS}
for _ in range(6):
    cur = C.build_revenue("FLOW", opp_daily=opp)
    b = best_k(cur)
    newopp = {it: daily(it, max(b['sold'].get(it, 0), 0)) for it in mkt.ITEMS}
    d = sum(abs(sum(newopp[i]) - sum(opp[i])) for i in mkt.ITEMS)
    opp = newopp
    if d < 30: break
b_opt = b
b_con = best_k(C.build_revenue("FLOW", opp_daily=opp), **CONS)
b_hold = best_k(C.build_revenue("HOLD", opp_daily=opp))
rows.append(("(b) two symmetric farms (Cournot)", b_opt, storage_gain(b_opt, opp),
             b_con, storage_gain(b_con, opp), b_hold['money']))

# (c) vs r5
c_opt = best_k(CR); c_con = best_k(CR, **CONS)
c_hold = best_k(C.build_revenue("HOLD", opp_daily=R5D))
rows.append(("(c) best reply to an r5 economy", c_opt, storage_gain(c_opt, R5D),
             c_con, storage_gain(c_con, R5D), c_hold['money']))

print("\n" + "=" * 100)
print(f"{'case':34s} {'k*':>3s} {'FLOW money':>11s} {'+storage mix':>12s} "
      f"{'CONSERV':>9s} {'+mix':>9s} {'HOLD bound':>11s}")
print("=" * 100)
for name, o, g, c, gc, h in rows:
    print(f"{name:34s} {o['k']:3d} {o['money']:11,.0f} {o['money']+g:12,.0f} "
          f"{c['money']:9,.0f} {c['money']+gc:9,.0f} {h:11,.0f}")

print("\nmeasured anchors (money at the end of the game):")
print("  best solo run we ever produced (vN10a, seed 300001)          $149,900")
print("  ladder top:  keiz $88,194 | Crop Dusta $80,902 | r5 $84,452")
print("  r5s4 on 12 real tapes: revenue $111.0k - expenses $30.0k  ~= $84k")
print("  vN18c on the same tapes: revenue $110.9k - expenses $28.5k ~= $82k")

for tag, sol, opp_d in (("(b) Cournot", b_opt, opp), ("(c) vs r5", c_opt, R5D)):
    print(f"\n--- {tag}: allocation ---")
    C.report(sol, tag)
