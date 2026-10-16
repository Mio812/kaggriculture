"""Calibration: value r5's / vN22a's real plan inside the tightened daily LP."""
import pickle, sys
import daily_lp as DL

runs = pickle.load(open('/mnt/d/kaggle/kaggriculture/ceiling_lab/audit_runs.pkl', 'rb'))
PICK = {'r5': {'WHEAT': 'WHEAT', 'CARROT': 'CARROT', 'STRAWBERRY': 'STRAW_f',
               'MELON': 'MELON'},
        'vN22a': {'WHEAT': 'WHEAT', 'TOMATO': 'TOMATO_f', 'STRAWBERRY': 'STRAW_f',
                  'MELON': 'MELON'}}
MEAS = {'r5 solo': (151645, 180027, 31382), 'vN22a solo': (135539, 162679, 30140)}

for R in runs:
    if 'solo' not in R['label']:
        continue
    who = R['label'].split()[0]
    pick = PICK[who]
    fx = {'n': {}, 'm': {}}
    for d in range(30):
        for crop, n in R['plants'][d].items():
            k = (pick[crop], d); fx['n'][k] = fx['n'].get(k, 0) + n
        for a, n in R['places'][d].items():
            k = (a, d); fx['m'][k] = fx['m'].get(k, 0) + n
    hands = [round(R['days'][d]['unit_hours_avail'] / 24.0) - 1 for d in range(30)]
    m, rev, cost = MEAS[R['label']]
    print(f"\n{'='*96}\n{R['label']}: measured money ${m:,} (revenue ${rev:,}, costs ${cost:,})")
    E = DL.solve_daily(objective='own', eff=1.0, fix_plan=fx, hands_cap=hands, elastic=True)
    if E.get('viol'):
        print("  constraint violations when the LP is forced to run this exact plan:")
        for k2, v in sorted(E['viol'].items(), key=lambda z: -z[1])[:12]:
            print(f"     {k2:16s} {v:10.1f}")
    else:
        print("  the real plan satisfies every LP constraint (no slack needed)")
    for tag, kw in (('r5 plan, r5 hands', dict(fix_plan=fx, hands_cap=hands)),
                    ('r5 plan, free hands', dict(fix_plan=fx)),
                    ('free plan, r5 hands', dict(hands_cap=hands)),
                    ('free plan, free hands', dict())):
        S = DL.solve_daily(objective='own', eff=1.0, **kw)
        if S['ok']:
            print(f"  {tag:22s} -> money ${S['money']:9,.0f}  revenue ${S['true_rev']:9,.0f}"
                  f"  costs ${S['costs']:8,.0f}  ({S['secs']:.1f}s)"
                  f"   ratio to measured {S['money']/m:.2f}")
        else:
            print(f"  {tag:22s} -> INFEASIBLE")
