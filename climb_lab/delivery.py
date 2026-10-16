# -*- coding: utf-8 -*-
"""Authority = does a plan perturbation actually reach the output?

delivered increment = (achieved under perturbed plan) - (achieved under P0), on the same
town+seat+day, restricted to the perturbed days.  Requested increment is known.
Crop achievement is measured on the STOCK basis (tiles + unplanted seeds) because that
is the basis the plan targets; the tiles-only row is printed too since it is what the
old fidelity table showed.

usage: delivery.py <cand_tag> <base_tag> <pert_name>
"""
import json, os, statistics as st, sys
sys.path.insert(0, '/mnt/d/kaggle/kaggriculture/climb_lab')
import lib
from mkpert import PERTS

RES = os.path.join(lib.LAB, 'res')


def rows_by_day(res):
    out = {}
    for k, r in res.items():
        for d in (r.get('dev') or []):
            if 'plant_got' in d:
                out[(k, d['day'])] = d
    return out


def main():
    cand_tag, base_tag, pname = sys.argv[1], sys.argv[2], sys.argv[3]
    label, spec, (field, d0, d1, want) = PERTS[pname]
    C = rows_by_day(json.load(open(os.path.join(RES, cand_tag + '.json'))))
    B = rows_by_day(json.load(open(os.path.join(RES, base_tag + '.json'))))
    ks = [k for k in C if k in B and d0 <= k[1] <= d1]
    print('%-16s %s   (%s, days %d-%d, requested %+d)' % (pname, label, field, d0, d1, want))
    print('   n=%d game-days   cand=%s  base=%s' % (len(ks), cand_tag, base_tag))
    if field in ('STRAWBERRY', 'MELON', 'WHEAT', 'TOMATO'):
        for lbl, get in (('stock (tiles+seeds)', lambda r: r['plant_got'].get(field, 0) + r['seeds'].get(field, 0)),
                         ('tiles only        ', lambda r: r['plant_got'].get(field, 0))):
            d = [get(C[k]) - get(B[k]) for k in ks]
            tgt = [C[k].get('plant_plan', {}).get(field, 0) - B[k].get('plant_plan', {}).get(field, 0) for k in ks]
            print('   %s  requested %+.2f  delivered %+.2f  (%.0f%% of ask)  |  base %.2f -> cand %.2f'
                  % (lbl, st.mean(tgt), st.mean(d), 100.0 * st.mean(d) / max(1e-9, st.mean(tgt)),
                     st.mean(get(B[k]) for k in ks), st.mean(get(C[k]) for k in ks)))
    elif field in ('COW', 'SHEEP', 'GOOSE'):
        d = [C[k]['herd_got'].get(field, 0) - B[k]['herd_got'].get(field, 0) for k in ks]
        tgt = [C[k]['herd_plan'].get(field, 0) - B[k]['herd_plan'].get(field, 0) for k in ks]
        print('   herd                 requested %+.2f  delivered %+.2f  (%.0f%% of ask)  |  base %.2f -> cand %.2f'
              % (st.mean(tgt), st.mean(d), 100.0 * st.mean(d) / max(1e-9, st.mean(tgt)),
                 st.mean(B[k]['herd_got'].get(field, 0) for k in ks), st.mean(C[k]['herd_got'].get(field, 0) for k in ks)))
    elif field == 'hands':
        Cr = {}; Br = {}
        for tag, dst in ((cand_tag, Cr), (base_tag, Br)):
            for k, r in json.load(open(os.path.join(RES, tag + '.json'))).items():
                for x in (r.get('dev') or []):
                    if x.get('hands_plan') is not None:
                        dst[(k, x['day'])] = x
        ks2 = [k for k in Cr if k in Br and d0 <= k[1] <= d1]
        d = [Cr[k]['hands_got'] - Br[k]['hands_got'] for k in ks2]
        tgt = [Cr[k]['hands_plan'] - Br[k]['hands_plan'] for k in ks2]
        print('   hands  n=%d          requested %+.2f  delivered %+.2f  (%.0f%% of ask)  |  base %.2f -> cand %.2f'
              % (len(ks2), st.mean(tgt), st.mean(d), 100.0 * st.mean(d) / max(1e-9, st.mean(tgt)),
                 st.mean(Br[k]['hands_got'] for k in ks2), st.mean(Cr[k]['hands_got'] for k in ks2)))
    else:
        print('   (no scalar delivery check for this perturbation)')


if __name__ == '__main__':
    main()
