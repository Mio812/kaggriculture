"""Case (c) and (b) re-solved on the SCORING objective: max (our money - their money).

Their costs do not depend on our actions, so
    argmax (our money - their money) = argmax [ our revenue - our costs + their revenue LOSS ]
For each item the payoff curve becomes
    D_i(q) = R_me,i(q) - R_opp,i(q) + R_opp,i(0)          (D_i(0) = 0)
which is concave in q (our revenue is concave; their damage saturates), so the same
segment-LP applies with D in place of R.
"""
import numpy as np
import mkt, absorb, lines as LN, ceiling as C

R5 = {"WHEAT": 578, "STRAWBERRY": 262, "MELON": 72, "MILK": 261, "WOOL": 195,
      "FERTILIZER": 355}
R5_EXPENSES = 30000.0        # measured (RUNS L1049): land+livestock+seed+wages
KS = (10, 11, 12, 13, 14, 15, 16, 17)


def daily(it, q):
    w = absorb.profile(it)
    return [q * w[d] for d in range(30)]


def sim_pair(item, my_total, opp_daily=None, hold=0.0, buy_first=0, buy_last=26):
    """Day-by-day market with BOTH sellers. my_total<0 = we are a net buyer.
    Returns (our revenue (negative when buying), their revenue)."""
    opp = opp_daily or [0.0] * 30
    if my_total >= 0:
        w = absorb.profile(item)
        mine = [my_total * (1 - hold) * w[d] for d in range(30)]
        mine[29] += my_total * hold
    else:
        nd = buy_last - buy_first + 1
        mine = [(my_total / nd if buy_first <= d <= buy_last else 0.0) for d in range(30)]
    inv = float(mkt.I0)
    myrev = oprev = 0.0
    cm = co = 0.0
    for d in range(30):
        inv -= mkt.DRAIN_BY_DAY[d][item]
        cm += mine[d]; co += opp[d]
        nm = int(abs(cm)) * (1 if cm >= 0 else -1)
        cm -= nm
        no = int(co); co -= no
        i = j = 0
        n_me = abs(nm); buying = nm < 0
        while i < n_me or j < no:
            if i < n_me:
                if buying:
                    p = mkt.price(item, inv - 1); myrev -= p; inv -= 1
                else:
                    p = mkt.price(item, inv); myrev += p
                    if p > mkt.FLOOR: inv += 1
                i += 1
            if j < no:
                p = mkt.price(item, inv); oprev += p
                if p > mkt.FLOOR: inv += 1
                j += 1
    return myrev, oprev


def build_curves(opp_totals, objective="diff", qmax=2400, step=20):
    """objective 'diff' -> D_i(q); 'own' -> R_me,i(q).  Returns (curves, raw) where raw
    holds the un-enveloped (q -> (myrev, opprev)) samples for reporting."""
    curves, raw = {}, {}
    for it in mkt.ITEMS:
        od = daily(it, opp_totals.get(it, 0.0)) if opp_totals.get(it, 0) else None
        base_opp = sim_pair(it, 0, od)[1]
        pts, sam = [], {}
        rng = list(range(-2400, 0, step)) if it in ("WHEAT", "FERTILIZER") else []
        for q in rng + list(range(0, qmax + 1, step)):
            mr, orv = sim_pair(it, q, od)
            sam[q] = (mr, orv)
            pts.append((q, mr - orv + base_opp if objective == "diff" else mr))
        curves[it] = C.concave_envelope(pts)
        raw[it] = (sam, base_opp)
    return curves, raw


def evaluate(sol, raw, k, land=7000):
    """Decompose a solution into our revenue, their revenue and the diff."""
    myrev = oprev = 0.0
    per = {}
    for it in mkt.ITEMS:
        q = sol['sold'].get(it, 0.0)
        sam, base_opp = raw[it]
        qs = sorted(sam)
        mr = np.interp(q, qs, [sam[x][0] for x in qs])
        orv = np.interp(q, qs, [sam[x][1] for x in qs])
        myrev += mr; oprev += orv
        per[it] = (q, mr, orv, base_opp - orv)
    costs = sum(sol['L'][n]['cash'] * v for n, v in zip(sol['names'], sol['x']))
    our_money = myrev - costs - LN.wage_total(k) - land + 3000
    their_money = oprev - R5_EXPENSES
    return dict(per=per, our_rev=myrev, their_rev=oprev, our_money=our_money,
                their_money=their_money, diff=our_money - their_money, costs=costs)


def sweep(curves, tiles=100, land=7000, **kw):
    best = None
    for k in KS:
        s = C.solve(curves, k, tiles, land, kw.get('p', C.P_PLACE), kw.get('logi', C.LOGI),
                    kw.get('mm', 1.0), kw.get('td_cap'))
        s['_k'] = k
        if best is None or s['gross'] - LN.wage_total(k) > best['gross'] - LN.wage_total(best['_k']):
            best = s
    return best


if __name__ == "__main__":
    print("building curves (own-money and diff) vs the fixed open-loop r5 basket ...")
    C_own, RAW = build_curves(R5, "own")
    C_dif, _ = build_curves(R5, "diff")

    print("\n### k sweep on the DIFF objective (vs r5) ###")
    for k in KS:
        s = C.solve(C_dif, k, 100, 7000)
        ev = evaluate(s, RAW, k)
        print(f"  k={k:2d} H={s['labour_cap']:6.0f} wage={s['wage']:7,} "
              f"our=${ev['our_money']:8,.0f} their=${ev['their_money']:8,.0f} "
              f"DIFF=${ev['diff']:8,.0f} labour {100*s['labour_used']/s['labour_cap']:3.0f}% "
              f"lam=${s['lam']:5.1f}/h (marg wage ${LN.marginal_wage(k)/689:.1f}/h)")

    s_own = sweep(C_own); s_dif = sweep(C_dif)
    e_own = evaluate(s_own, RAW, s_own['_k']); e_dif = evaluate(s_dif, RAW, s_dif['_k'])

    print("\n### composition: own-money optimum vs diff optimum (vs r5) ###")
    print(f"{'item':12s} {'r5 sells':>8s} | {'OWN q':>7s} {'our $':>9s} {'their $':>9s} "
          f"| {'DIFF q':>7s} {'our $':>9s} {'their $':>9s} {'their loss':>10s}")
    for it in mkt.ITEMS:
        qo, mo, oo, lo = e_own['per'][it]
        qd, md, od_, ld = e_dif['per'][it]
        if max(qo, qd, R5.get(it, 0)) < 1: continue
        print(f"{it:12s} {R5.get(it,0):8d} | {qo:7.0f} {mo:9,.0f} {oo:9,.0f} "
              f"| {qd:7.0f} {md:9,.0f} {od_:9,.0f} {ld:10,.0f}")
    for tag, s, e in (("OWN-money optimum", s_own, e_own), ("DIFF optimum", s_dif, e_dif)):
        print(f"\n-- {tag}: k={s['_k']}, wages ${s['wage']:,}, seeds/stock ${e['costs']:,.0f}")
        print(f"   our revenue ${e['our_rev']:,.0f}  our money ${e['our_money']:,.0f}   "
              f"their revenue ${e['their_rev']:,.0f}  their money ${e['their_money']:,.0f}   "
              f"DIFF ${e['diff']:,.0f}")
        print("   lines: " + ", ".join(f"{n} {v:.1f}" for n, v in
                                       sorted(zip(s['names'], s['x']), key=lambda t: -t[1])
                                       if v >= 0.5))
        print(f"   labour {s['labour_used']:.0f}/{s['labour_cap']:.0f} "
              f"({100*s['labour_used']/s['labour_cap']:.0f}%)  tile-days "
              f"{s['td_used']:.0f}/{s['td_cap']:.0f}  animals {s['an_used']:.0f}")

    # ---- per-item marginal table: our MR, their marginal loss, diff, $/unit-hour ---- #
    print("\n### marginal value of ONE more unit, and per unit-hour of OUR labour ###")
    print("(evaluated at our quantity = the diff optimum; h/unit is the cheapest line)")
    CHEAP = {"WHEAT": ("WHEAT_f", 11.25 / 6), "CARROT": ("CARROT_f", 9.25 / 4),
             "TOMATO": ("TOMATO_f", 22.5 / 8), "STRAWBERRY": ("STRAW_f", 25.5 / 8),
             "MELON": ("MELON_f", 16.25 / 6), "EGG": ("GOOSE_care", 123 / 48),
             "MILK": ("COW_care", 117 / 33), "WOOL": ("SHEEP_care", 116 / 30),
             "FERTILIZER": ("byproduct", 1.0)}
    rows = []
    for it in mkt.ITEMS:
        q = e_dif['per'][it][0]
        od = daily(it, R5.get(it, 0)) if R5.get(it, 0) else None
        m1, o1 = sim_pair(it, max(q, 0), od)
        m2, o2 = sim_pair(it, max(q, 0) + 20, od)
        mr = (m2 - m1) / 20.0
        ml = (o1 - o2) / 20.0
        line, hpu = CHEAP[it]
        rows.append((it, q, mr, ml, mr + ml, hpu, mr / hpu, (mr + ml) / hpu, line))
    print(f"{'item':12s} {'our q':>6s} {'our MR':>7s} {'their loss':>10s} {'diff/u':>7s} "
          f"{'h/unit':>6s} {'own $/u-h':>9s} {'diff $/u-h':>10s}  line")
    for r in sorted(rows, key=lambda z: -z[7]):
        print(f"{r[0]:12s} {r[1]:6.0f} {r[2]:7.1f} {r[3]:10.1f} {r[4]:7.1f} {r[5]:6.2f} "
              f"{r[6]:9.1f} {r[7]:10.1f}  {r[8]}")

    # ---- symmetric Cournot on the diff objective ---------------------------------- #
    print("\n### symmetric reactive opponent: Cournot fixed point on the DIFF objective ###")
    opp = {it: 200.0 for it in mkt.ITEMS}
    hist = []
    for rnd in range(7):
        cd, rawd = build_curves(opp, "diff")
        s = sweep(cd)
        ev = evaluate(s, rawd, s['_k'])
        new = {it: max(s['sold'].get(it, 0), 0) for it in mkt.ITEMS}
        d = sum(abs(new[i] - opp[i]) for i in mkt.ITEMS)
        hist.append((rnd, s['_k'], ev['our_money'], dict(new)))
        print(f"  round {rnd}: k*={s['_k']} our money ${ev['our_money']:9,.0f}  "
              + " ".join(f"{i[:4]}{v:.0f}" for i, v in new.items() if v > 1))
        opp = new
        if d < 30: break
    cd, rawd = build_curves(opp, "diff")
    s = sweep(cd); ev = evaluate(s, rawd, s['_k'])
    print(f"\n-- symmetric diff-Nash: k={s['_k']}, both farms end at "
          f"${ev['our_money']:,.0f} (diff 0 by symmetry)")
    print("   lines: " + ", ".join(f"{n} {v:.1f}" for n, v in
                                   sorted(zip(s['names'], s['x']), key=lambda t: -t[1])
                                   if v >= 0.5))
    print(f"   units: " + ", ".join(f"{i} {v:.0f}" for i, v in s['sold'].items() if v > 1))
    # compare with the own-money Cournot from summary.py
    opp2 = {it: 200.0 for it in mkt.ITEMS}
    for rnd in range(7):
        co, rawo = build_curves(opp2, "own")
        s2 = sweep(co)
        new = {it: max(s2['sold'].get(it, 0), 0) for it in mkt.ITEMS}
        if sum(abs(new[i] - opp2[i]) for i in mkt.ITEMS) < 30:
            opp2 = new; break
        opp2 = new
    co, rawo = build_curves(opp2, "own")
    s2 = sweep(co); ev2 = evaluate(s2, rawo, s2['_k'])
    print(f"-- own-money Cournot for comparison: k={s2['_k']}, both at ${ev2['our_money']:,.0f}")
    print(f"   units: " + ", ".join(f"{i} {v:.0f}" for i, v in s2['sold'].items() if v > 1))
