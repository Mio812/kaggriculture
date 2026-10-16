"""Final numbers with the calibrated spatial term."""
import pickle
import daily_lp as DL, plan_from_lp as PF, mkt, absorb

opp = PF.default_opp()
runs = pickle.load(open('/mnt/d/kaggle/kaggriculture/ceiling_lab/audit_runs.pkl', 'rb'))
R5 = [r for r in runs if r['label'] == 'r5 solo'][0]
hands = [round(R5['days'][d]['unit_hours_avail'] / 24.0) - 1 for d in range(30)]
CAL = dict(move_alpha=0.0, move_fixed=10.9, eff=0.93)      # fitted, R2 0.86 on r5


def opp_alone():
    tot = 0.0
    for it in mkt.ITEMS:
        od = opp.get(it)
        if not od:
            continue
        inv = float(mkt.I0); co = 0.0
        for d in range(30):
            inv -= mkt.DRAIN_BY_DAY[d][it]
            co += od[d]; n = int(co); co -= n
            for _ in range(n):
                p = mkt.price(it, inv); tot += p
                if p > 1:
                    inv += 1
    return tot


OA = opp_alone()
print(f"r5 alone: revenue ${OA:,.0f}  money ${OA-30000:,.0f}\n")
print(f"{'case':34s} {'ours':>10s} {'theirs':>10s} {'DIFF':>10s} {'units':>6s} {'$/u':>6s}")
rows = []
for tag, kw in (
    ('(a) solo, own', dict(objective='own')),
    ('(a) solo, own, r5 hand curve', dict(objective='own', hands_cap=hands)),
    ('(c) vs r5, own', dict(opp_daily=opp, objective='own')),
    ('(c) vs r5, DIFF', dict(opp_daily=opp, objective='diff')),
):
    S = DL.solve_daily(**dict(CAL, **kw))
    u = sum(sum(v) for v in S['sells'].values())
    their = (OA - S['true_damage'] - 30000) if kw.get('opp_daily') else 0
    d = (S['money'] - their) if kw.get('opp_daily') else 0
    print(f"{tag:34s} {S['money']:10,.0f} {their:10,.0f} {d:10,.0f} {u:6.0f} "
          f"{S['true_rev']/max(u,1):6.1f}")
    rows.append((tag, S))

print(f"\nratio of the solo optimum to r5's measured $151,645: "
      f"{rows[1][1]['money']/151645:.2f}x  (uncalibrated model was 1.49x)")

print("\n--- composition, (c) own vs (c) DIFF, calibrated spatial ---")
own, dif = rows[2][1], rows[3][1]
print(f"{'item':12s} {'r5':>6s} {'our OWN':>8s} {'our DIFF':>9s}")
R5B = {'WHEAT': 578, 'STRAWBERRY': 262, 'MELON': 72, 'MILK': 261, 'WOOL': 195,
       'FERTILIZER': 355}
for it in mkt.ITEMS:
    a, b = sum(own['sells'][it]), sum(dif['sells'][it])
    if a > 1 or b > 1 or R5B.get(it):
        print(f"{it:12s} {R5B.get(it,0):6d} {a:8.0f} {b:9.0f}")
for tag, S in (('OWN', own), ('DIFF', dif)):
    herd = {A: round(sum(S['x'][S['idx'][('m', A)]:S['idx'][('m', A)] + S['ND']]))
            for A in S['ANI']}
    print(f"  {tag:5s} herd {herd}  peak hands "
          f"{max(round(S['x'][S['idx']['k'] + i]) for i in range(S['ND']))}")
