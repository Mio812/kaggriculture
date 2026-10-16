"""Evaluate the two real streams against every LP constraint, and value them with the
LP's own objective/market model."""
import sys, pickle, math
from collections import Counter
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/ceiling_lab')
import mkt, absorb, lines as LN, ceiling as C

runs = pickle.load(open('/mnt/d/kaggle/kaggriculture/ceiling_lab/audit_runs.pkl', 'rb'))
WORK = {'WATER', 'PLANT', 'HARVEST', 'FERTILIZE', 'FEED', 'CARE', 'COLLECT_FERTILIZER',
        'DIG', 'BUILD_COOP', 'BUILD_PASTURE'}
LOGI_OPS = {'PICKUP', 'DROP', 'PLACE'}
CROPS = ['WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON']
ANIMALS = ['GOOSE', 'COW', 'SHEEP']
PROD_OF = {'GOOSE': 'EGG', 'COW': 'MILK', 'SHEEP': 'WOOL'}


def lp_charge(R):
    """What would the LP charge (hours, tile-days, seeds) for exactly this output?"""
    te = R['te']
    plants = Counter()
    for c in R['plants']:
        plants.update(c)
    animals = Counter()
    for t in R['tiles']:
        if t:
            for k, v in t.items():
                if k.startswith('A_'):
                    animals[k[2:]] = max(animals[k[2:]], v)
    fert_used = sum(c['FERTILIZE'] for c in R['ops'])
    # crop lines: pick the fertilised variant iff the stream fertilised that crop enough
    rows = []
    hours = tds = seedc = 0.0
    for crop in CROPS:
        n = plants[crop]
        if n == 0:
            continue
        made = te['produced_by_item'][crop]
        per = made / n
        # choose the LP line whose yield is closest to what was actually achieved
        cands = [(nm, d) for nm, d in LN.LINES.items() if crop in d['out']]
        nm, d = min(cands, key=lambda z: abs(list(z[1]['out'].values())[0] - per))
        L = C.build_lines()[nm]
        # LP charges for the number of CYCLES the LP would need to make this much
        ncyc_lp = made / list(d['out'].values())[0]
        hours += ncyc_lp * L['h']; tds += ncyc_lp * d['td']; seedc += ncyc_lp * d['cash']
        rows.append((crop, n, made, per, nm, ncyc_lp, ncyc_lp * L['h'], n * L['h']))
    for a in ANIMALS:
        n = animals[a]
        if not n:
            continue
        L = C.build_lines()[f'{a}_care']
        prod = te['produced_by_item'][PROD_OF[a]]
        per_lp = L['out'][PROD_OF[a]]
        ncyc_lp = prod / per_lp if per_lp else 0
        hours += ncyc_lp * L['h']; tds += ncyc_lp * L['td']; seedc += ncyc_lp * L['cash']
        rows.append((a, n, prod, prod / max(n, 1), f'{a}_care', ncyc_lp,
                     ncyc_lp * L['h'], n * L['h']))
    return rows, hours, tds, seedc, plants, animals, fert_used


def actual_tile_days(R):
    td = Counter()
    for t in R['tiles']:
        if not t:
            continue
        for k, v in t.items():
            if k.startswith('C_') or k.startswith('A_') or k.startswith('STRUCT_'):
                td[k] += v
            elif k == 'WEED':
                td['WEED'] += v
            elif k == 'EMPTY':
                td['IDLE'] += v
    return td


def value_stream(R, timing='actual'):
    """Value the stream's actual SALES with the LP's market model."""
    te = R['te']
    if timing == 'actual':
        rev = 0.0
        for it in mkt.ITEMS:
            pass
        return te['sell_revenue']
    tot = 0.0
    per = {}
    for it in mkt.ITEMS:
        q = te['sold_by_item'].get(it, 0)
        if q <= 0:
            continue
        r, _, _ = absorb.simulate(it, q, hold=0.0)
        per[it] = r; tot += r
    return tot, per


print('#' * 100)
print('# CONSTRAINT AUDIT: do the real streams fit inside the LP feasible set?')
print('#' * 100)
for R in runs:
    te = R['te']
    tot = Counter()
    for c in R['ops']:
        tot.update(c)
    avail = sum(d['unit_hours_avail'] for d in R['days'])
    rows, lp_h, lp_td, lp_seed, plants, animals, fert_used = lp_charge(R)
    atd = actual_tile_days(R)
    used_td = sum(v for k, v in atd.items() if k != 'IDLE')
    hands_avg = (avail - 719) / 689.0
    H_model = LN.labour_hours(round(hands_avg), 4.0)
    print(f"\n{'='*100}\n{R['label']}   money ${R['money']:,.0f}")
    print(f"  [1] LABOUR   available {avail:.0f} unit-h (~{hands_avg:.1f} hands)   "
          f"LP budget H(k={round(hands_avg)}) = {H_model:.0f}")
    print(f"      actual spent on work+moves+logistics = {avail - tot['PASS']:.0f} "
          f"(PASS {tot['PASS']}, {100*tot['PASS']/avail:.0f}%)")
    print(f"      LP would charge for this exact output: {lp_h:.0f} unit-h  "
          f"=> LP slack {H_model - lp_h:+.0f} h ({100*lp_h/H_model:.0f}% of budget used)")
    print(f"      MOVE {tot['MOVE']} = {100*tot['MOVE']/avail:.0f}% of hours; "
          f"LP charges 1 move/visit + logi 4/unit-day "
          f"= {sum(r[5]*C.build_lines()[r[4]].get('vis', 0) if 'vis' in C.build_lines()[r[4]] else 0 for r in rows):.0f}"
          f" + {4*(1+round(hands_avg))*30:.0f}")
    print(f"  [2] TILE-DAYS actual occupied {used_td} (idle-empty {atd['IDLE']}, "
          f"weeds {atd['WEED']})   LP charge for this output {lp_td:.0f}   "
          f"LP cap 3000 (100 tiles)")
    print(f"  [3] REPLANT  plants by crop: " + ' '.join(f'{k}={v}' for k, v in plants.items())
          + f"   animals {dict(animals)}")
    print(f"  [4] MATERIAL produced {sum(te['produced_by_item'].values())} "
          f"sold {te['sold_units']} discarded {te['shed_discarded_units']} "
          f"fertilize actions {fert_used} (fert produced {te['produced_by_item']['FERTILIZER']}, "
          f"sold {te['sold_by_item']['FERTILIZER']})")
    print(f"  [5] SHED     peak {R['shed_peak']}/100, overnight discard "
          f"{te['shed_discarded_units']} units")
    print(f"  [6] CASH     minimum ${R['min_money']:,.0f}; cash at day 0/3/6/10/13: " +
          ' '.join(f"d{d}=${R['cash_day0'][d]:,.0f}" for d in (0, 3, 6, 10, 13)))
    print(f"  [7] ORDERS   max market orders in a turn {R['max_orders']}/10")
    print(f"  --- per-line achieved yield vs the LP's assumed yield ---")
    print(f"      {'line':11s} {'planted/head':>12s} {'made':>6s} {'per unit':>9s} "
          f"{'LP line':12s} {'LP yield':>8s} {'LP cycles':>9s} {'LP hours':>9s}")
    for crop, n, made, per, nm, ncyc, h_lp, h_if_all in rows:
        d = LN.LINES.get(nm)
        lpy = list(d['out'].values())[0] if d else C.build_lines()[nm]['out']
        lpy = lpy if isinstance(lpy, (int, float)) else 0
        if not d:
            lpy = C.build_lines()[nm]['out'][PROD_OF[crop]]
        print(f"      {crop:11s} {n:12d} {made:6.0f} {per:9.2f} {nm:12s} {lpy:8.2f} "
              f"{ncyc:9.1f} {h_lp:9.0f}")

print('\n' + '#' * 100)
print('# VALUATION: what does the LP objective assign to these exact sales?')
print('#' * 100)
print(f"{'stream':16s} {'units':>6s} {'measured rev':>12s} {'LP drain-prop':>13s} "
      f"{'ratio':>6s} | {'measured money':>14s} {'LP money(same costs)':>20s}")
for R in runs:
    te = R['te']
    lp_rev, per = value_stream(R, 'flow')
    lp_money = lp_rev - te['total_spend'] + 3000
    print(f"{R['label']:16s} {te['sold_units']:6d} {te['sell_revenue']:12,.0f} "
          f"{lp_rev:13,.0f} {lp_rev/te['sell_revenue']:6.2f} | {R['money']:14,.0f} "
          f"{lp_money:20,.0f}")
